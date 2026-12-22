import json
import shutil
import subprocess
from unittest import skipUnless
from django.test import TestCase, Client

from .models import Item, XssItem, XssPayload


class StoredXssV2Tests(TestCase):
    base = '/api/research/xss/'

    def setUp(self):
        self.client = Client(HTTP_X_LAB_REQUEST='research', HTTP_AUTHORIZATION='Bearer xss-admin-demo')
        self.main = Item.objects.create(name='Main data', quantity=55)
        self.client.post(self.base + 'data/reset/', {'confirm': True}, content_type='application/json')

    def save(self, source):
        return self.client.post(self.base + 'payloads/', {'source': source}, content_type='application/json')

    def test_save_and_render_do_not_mutate_data(self):
        source = '<script>lab.demo("PATCH", {"id":1,"quantity":1});</script>'
        response = self.save(source)
        self.assertEqual(response.status_code, 201)
        pk = response.json()['id']
        self.assertEqual(XssPayload.objects.get(pk=pk).source, source)
        self.assertEqual(XssItem.objects.get(pk=1).quantity, 10)
        for mode in ('vulnerable', 'escaped'):
            response = self.client.get(f'{self.base}render/{pk}/?mode={mode}&run=1234567890123456')
            self.assertEqual(response.status_code, 200)
            self.assertIn("connect-src 'none'", response['Content-Security-Policy'])
            self.assertNotIn('allow-same-origin', response['Content-Security-Policy'])
            if mode == 'escaped':
                self.assertIn(b'&lt;script&gt;', response.content)
            else:
                self.assertIn(b'lab.demo("PATCH"', response.content)
        self.assertEqual(XssItem.objects.get(pk=1).quantity, 10)
        self.assertEqual(self.client.get(self.base + 'payloads/').json()['payloads'][0]['source'], source)

    def test_cumulative_crud_and_delete(self):
        path = self.base + 'data/'
        for n in range(3):
            self.assertEqual(self.client.post(path, {'name': 'USB', 'quantity': n}, content_type='application/json').status_code, 201)
        self.assertEqual(XssItem.objects.count(), 6)
        self.assertEqual(self.client.patch(path, {'id': 1, 'quantity': 1}, content_type='application/json').status_code, 200)
        self.assertEqual(XssItem.objects.get(pk=1).quantity, 1)
        self.assertEqual(self.client.put(path, {'id': 1, 'name': 'New', 'quantity': 9}, content_type='application/json').status_code, 200)
        self.assertEqual(self.client.delete(path + '?ids=1,3').json()['deleted'], 2)
        self.assertEqual(self.client.delete(path + '?all=true').json()['deleted'], 4)
        self.assertEqual(self.client.get(path).json()['items'], [])
        created = self.client.post(path, {'name': 'New', 'quantity': 1}, content_type='application/json').json()
        self.assertGreater(created['id'], 6)
        self.assertEqual(Item.objects.get(pk=self.main.pk).quantity, 55)
        self.assertEqual(Item.objects.count(), 1)

    def test_custom_validation_and_reset_preserves_payload(self):
        ops = [{'method': 'GET', 'params': {}}, {'method': 'POST', 'params': {'name': 'USB', 'quantity': 4}}]
        source = '<script>lab.sequence(' + json.dumps(ops) + ');</script>'
        self.assertEqual(self.save(source).status_code, 201)
        for bad in ('<script>alert(1)</script>',
                    '<script>lab.demo("POST", {"name":"test","quantity":true});</script>',
                    '<script>lab.demo("GET", {});alert(1);</script>',
                    '<script>lab.demo("DELETE", {"all":"true"});</script>'):
            self.assertEqual(self.save(bad).status_code, 400)
        self.assertEqual(self.client.delete(self.base + 'data/?all=true').status_code, 200)
        self.assertEqual(self.client.post(self.base + 'data/reset/', {'confirm': False}, content_type='application/json').status_code, 400)
        self.assertEqual(XssItem.objects.count(), 0)
        self.assertEqual(self.client.post(self.base + 'data/reset/', {'confirm': True}, content_type='application/json').status_code, 200)
        self.assertEqual(XssItem.objects.count(), 3)
        self.assertEqual(XssPayload.objects.count(), 1)

    def test_canonical_script_cannot_break_out_of_script_tag(self):
        payload = '<script>lab.demo("POST", ' + json.dumps({'name': '</script><script>test</script>', 'quantity': 1}) + ');</script>'
        response = self.save(payload)
        self.assertEqual(response.status_code, 201)
        pk = response.json()['id']
        response = self.client.get(f'{self.base}render/{pk}/?mode=vulnerable&run=1234567890123456')
        self.assertNotIn(b'</script><script>test</script>', response.content)
        self.assertIn(b'\\u003c/script', response.content)

    def test_visual_viewer_and_httponly_modes(self):
        source = '<script>lab.demo("COOKIE", {});</script>'
        pk = self.save(source).json()['id']
        vuln_off = self.client.get(f'{self.base}render/{pk}/?mode=vulnerable&run=1234567890123456&viewer=victim_demo&httponly=0')
        self.assertEqual(vuln_off.status_code, 200)
        self.assertEqual(self.client.get(self.base + 'payloads/').json()['payloads'][0]['ops'], [{'action': 'COOKIE', 'params': {}}])
        self.assertIn("style-src 'nonce-", vuln_off['Content-Security-Policy'])
        self.assertIn("script-src 'unsafe-inline'", vuln_off['Content-Security-Policy'])
        self.assertIn(b'<script>lab.demo("COOKIE"', vuln_off.content)
        self.assertFalse(vuln_off.cookies['lab_xss_session']['httponly'])
        self.assertIn(b'sessionid=victim_demo_7f9a2c4e', vuln_off.content)
        vuln_on = self.client.get(f'{self.base}render/{pk}/?mode=vulnerable&run=1234567890123456&viewer=lab_admin&httponly=1')
        self.assertEqual(vuln_on.status_code, 200)
        self.assertTrue(vuln_on.cookies['lab_xss_session']['httponly'])
        self.assertNotIn(b'sessionid=lab_admin_9b1e4d08', vuln_on.content)
        self.assertIn(b'HttpOnly: B', vuln_on.content)
        guest_vuln = self.client.get(f'{self.base}render/{pk}/?mode=vulnerable&run=1234567890123456&viewer=guest&httponly=0')
        self.assertIn(b'"hasSession": false', guest_vuln.content)
        self.assertNotIn(b'sessionid=', guest_vuln.content)
        admin_off = self.client.get(f'{self.base}render/{pk}/?mode=vulnerable&run=1234567890123456&viewer=lab_admin&httponly=0')
        self.assertIn(b'sessionid=lab_admin_9b1e4d08', admin_off.content)
        guest = self.client.get(f'{self.base}render/{pk}/?mode=escaped&run=1234567890123456&viewer=guest&httponly=0')
        self.assertEqual(guest.status_code, 200)
        self.assertIn(b'&lt;script&gt;', guest.content)
        escaped_user = self.client.get(f'{self.base}render/{pk}/?mode=escaped&run=1234567890123456&viewer=victim_demo&httponly=0')
        self.assertIn("script-src 'nonce-", escaped_user['Content-Security-Policy'])
        self.assertNotIn(b'sessionid=victim_demo_7f9a2c4e', escaped_user.content)
        self.assertEqual(XssItem.objects.count(), 3)
        for bad_query in ('viewer=root&httponly=0', 'viewer=victim_demo&httponly=2'):
            bad = self.client.get(f'{self.base}render/{pk}/?mode=vulnerable&run=1234567890123456&{bad_query}')
            self.assertEqual(bad.status_code, 400)

    def test_local_dom_and_http_never_receive_cookie_fixture(self):
        before = list(XssItem.objects.order_by('id').values())
        cases = [
            ('DOM', {'text': '<img src=x>'}, {'action': 'DOM', 'params': {'text': '<img src=x>'}}),
            ('GET', {}, {'method': 'GET', 'params': {}}),
            ('POST', {'name': 'USB', 'quantity': 1}, {'method': 'POST', 'params': {'name': 'USB', 'quantity': 1}}),
            ('PUT', {'id': 1, 'name': 'USB', 'quantity': 1}, {'method': 'PUT', 'params': {'id': 1, 'name': 'USB', 'quantity': 1}}),
            ('PATCH', {'id': 1, 'quantity': 1}, {'method': 'PATCH', 'params': {'id': 1, 'quantity': 1}}),
            ('DELETE', {'id': 1}, {'method': 'DELETE', 'params': {'id': 1}}),
        ]
        for method, params, op in cases:
            with self.subTest(method=method):
                response = self.save(f'<script>lab.demo("{method}", {json.dumps(params)});</script>')
                self.assertEqual(response.status_code, 201)
                self.assertEqual(response.json()['ops'], [op])
                pk = response.json()['id']
                for mode in ('vulnerable', 'escaped'):
                    html = self.client.get(f'{self.base}render/{pk}/?mode={mode}&run=1234567890123456&viewer=lab_admin')
                    self.assertEqual(html.status_code, 200)
                    self.assertIn(b'const cookieContext=null;', html.content)
                    self.assertNotIn(b'sessionid=', html.content)
                    self.assertIn(b'id="dom-target"', html.content)
                    self.assertNotIn(b'<img src=x>', html.content)
                    self.assertIn("connect-src 'none'", html['Content-Security-Policy'])
                    self.assertNotIn('allow-same-origin', html['Content-Security-Policy'])
        self.assertEqual(list(XssItem.objects.order_by('id').values()), before)

    def test_custom_local_actions_and_strict_validation(self):
        ops = [{'action': 'DOM', 'params': {'text': 'Demo'}},
               {'action': 'COOKIE', 'params': {}},
               {'method': 'PATCH', 'params': {'id': 1, 'quantity': 2}}]
        def save_ops(value):
            return self.save('<script>lab.sequence(' + json.dumps(value) + ');</script>')
        before = list(XssItem.objects.order_by('id').values())
        good = save_ops(ops)
        self.assertEqual(good.status_code, 201)
        self.assertEqual(good.json()['ops'], ops)
        pk = good.json()['id']
        for mode in ('vulnerable', 'escaped'):
            html = self.client.get(f'{self.base}render/{pk}/?mode={mode}&run=1234567890123456')
            self.assertEqual(html.status_code, 200)
            self.assertEqual(b'sessionid=victim_demo_7f9a2c4e' in html.content, mode == 'vulnerable')
        invalid = [
            [{'method': 'DOM', 'params': {'text': 'Demo'}}],
            [{'action': 'GET', 'params': {}}],
            [{'action': 'COOKIE', 'params': {'url': '/any'}}],
            [{'action': 'DOM', 'params': {'text': 'x'*201}}],
            [{'action': 'DOM', 'params': {'text': 1}}],
            [{'action': 'DOM', 'params': {'text': 'Demo', 'selector': 'body'}}],
            [{'action': 'COOKIE', 'method': 'GET', 'params': {}}],
            [], [{'action': 'COOKIE', 'params': {}}]*21,
        ]
        for bad in invalid:
            self.assertEqual(save_ops(bad).status_code, 400)
        self.assertEqual(self.save('<script>lab.demo("DOM", {"text":"a","text":"b"});</script>').status_code, 400)
        self.assertEqual(XssPayload.objects.count(), 1)
        self.assertEqual(list(XssItem.objects.order_by('id').values()), before)
        self.assertEqual(Item.objects.count(), 1)

    @skipUnless(shutil.which('node'), 'Node.js required for rendered-script execution check')
    def test_rendered_scripts_execute_only_requested_actions(self):
        # Execute the actual scripts served by Django in a minimal DOM, not real browser CSP.
        fixtures = []
        original = 'Nội dung bình luận gốc'
        ops_cases = [
            [{'action':'DOM','params':{'text':'<b>Demo</b>'}}],
            [{'action':'COOKIE','params':{}}],
            [{'method':'PATCH','params':{'id':1,'quantity':2}}],
            [{'action':'DOM','params':{'text':'Demo'}},{'method':'GET','params':{}},
             {'action':'COOKIE','params':{}},{'action':'DOM','params':{'text':'Demo'}}],
        ]
        before = list(XssItem.objects.order_by('id').values())
        for ops in ops_cases:
            source = '<script>lab.sequence(' + json.dumps(ops) + ');</script>'
            pk = self.save(source).json()['id']
            for viewer in ('guest', 'victim_demo', 'lab_admin'):
                for httponly in (0, 1):
                    for mode in ('vulnerable', 'escaped'):
                        html = self.client.get(f'{self.base}render/{pk}/?mode={mode}&run=1234567890123456&viewer={viewer}&httponly={httponly}').content.decode()
                        target, evidence = original, []
                        if mode == 'vulnerable':
                            for index, op in enumerate(ops):
                                if op.get('action') == 'DOM':
                                    next_text = op['params']['text']
                                    evidence.append({'index':index,'action':'DOM','result':'changed' if target != next_text else 'unchanged','text':next_text})
                                    target = next_text
                                elif op.get('action') == 'COOKIE':
                                    evidence.append({'index':index,'action':'COOKIE','result':'absent' if viewer == 'guest' else 'blocked' if httponly else 'readable'})
                        fixtures.append({'html':html,'target':target,'local':evidence,'ops':ops if mode == 'vulnerable' else None,
                                         'viewer':viewer,'httponly':bool(httponly)})
        script = r'''
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
for(const f of JSON.parse(fs.readFileSync(0,"utf8"))){
  const create=()=>({textContent:"",children:[],classList:{add(){}},appendChild(e){this.children.push(e)}});
  const target=create(), box=create(), initial=f.html.match(/id="dom-target"[^>]*>([^<]*)<\/div>/);
  assert(initial);target.textContent=initial[1];
  let message;
  const document={getElementById:id=>id==="dom-target"?target:box,createElement:create,
    get cookie(){throw Error("Real cookie read is forbidden")}};
  const context=vm.createContext({document,parent:{postMessage(data){message=JSON.parse(JSON.stringify(data))}},
    fetch(){throw Error("Network from iframe forbidden")}});
  for(const match of f.html.matchAll(/<script(?:\s+nonce="[^"]+")?>([\s\S]*?)<\/script>/g))vm.runInContext(match[1],context);
  assert(message);assert.equal(target.textContent,f.target);assert.deepEqual(message.local,f.local);
  assert.deepEqual(message.ops,f.ops);assert.equal(message.executed,f.ops!==null);
  assert.equal(message.viewer,f.viewer);assert.equal(message.httponly,f.httponly);
  assert(!JSON.stringify(message).includes("sessionid="));
}
'''
        result = subprocess.run([shutil.which('node'), '-e', script], input=json.dumps(fixtures),
                                capture_output=True, text=True, encoding='utf-8', timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(XssItem.objects.order_by('id').values()), before)

    def test_role_matrix_and_denied_writes_do_not_mutate(self):
        path = self.base + 'data/'
        cases = [
            ('GET', path, None, (200, 200, 200)),
            ('POST', path, {'name': 'USB', 'quantity': 2}, (401, 201, 201)),
            ('PUT', path, {'id': 1, 'name': 'USB', 'quantity': 2}, (401, 200, 200)),
            ('PATCH', path, {'id': 1, 'quantity': 2}, (401, 200, 200)),
            ('DELETE', path + '?id=1', None, (401, 403, 200)),
        ]
        for method, url, body, statuses in cases:
            for token, expected in zip(('', 'Bearer xss-user-demo', 'Bearer xss-admin-demo'), statuses):
                with self.subTest(method=method, token=token):
                    self.client.post(self.base + 'data/reset/', {'confirm': True}, content_type='application/json')
                    before = list(XssItem.objects.order_by('id').values())
                    client = Client(HTTP_X_LAB_REQUEST='research', HTTP_AUTHORIZATION=token)
                    kwargs = {'data': body, 'content_type': 'application/json'} if body is not None else {}
                    response = getattr(client, method.lower())(url, **kwargs)
                    self.assertEqual(response.status_code, expected)
                    after = list(XssItem.objects.order_by('id').values())
                    if expected >= 400 or method == 'GET':
                        self.assertEqual(after, before)
                    else:
                        self.assertNotEqual(after, before)
                    if expected == 401:
                        self.assertIn('Bearer', response['WWW-Authenticate'])
        self.assertEqual(Item.objects.get(pk=self.main.pk).quantity, 55)

    def test_invalid_identity_and_reset_permission(self):
        path = self.base + 'data/'
        before = list(XssItem.objects.order_by('id').values())
        for token in ('Bearer invalid', 'Bearer lab-writer', 'Basic bGFiLXdyaXRlcjpkZW1v'):
            self.assertEqual(self.client.get(path, HTTP_AUTHORIZATION=token).status_code, 401)
        self.assertEqual(self.client.get(path + '?viewer=lab_admin', HTTP_AUTHORIZATION='').status_code, 400)
        self.assertEqual(self.client.delete(path + '?all=true', HTTP_AUTHORIZATION='').status_code, 401)
        for token, status in (('', 401), ('Bearer xss-user-demo', 403)):
            self.assertEqual(self.client.post(path + 'reset/', {'confirm': True}, content_type='application/json', HTTP_AUTHORIZATION=token).status_code, status)
        self.assertEqual(list(XssItem.objects.order_by('id').values()), before)
