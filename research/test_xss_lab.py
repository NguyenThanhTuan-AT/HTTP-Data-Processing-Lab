import json
from django.test import TestCase, Client

from .models import Item, XssItem, XssPayload


class StoredXssV2Tests(TestCase):
    base = '/api/research/xss/'

    def setUp(self):
        self.client = Client(HTTP_X_LAB_REQUEST='research')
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
        source = '<script>lab.demo("PATCH", {"id":1,"quantity":1});</script>'
        pk = self.save(source).json()['id']
        vuln_off = self.client.get(f'{self.base}render/{pk}/?mode=vulnerable&run=1234567890123456&viewer=victim_demo&httponly=0')
        self.assertEqual(vuln_off.status_code, 200)
        self.assertIn("style-src 'nonce-", vuln_off['Content-Security-Policy'])
        self.assertIn(b'sessionid=victim_demo_7f9a2c4e', vuln_off.content)
        vuln_on = self.client.get(f'{self.base}render/{pk}/?mode=vulnerable&run=1234567890123456&viewer=lab_admin&httponly=1')
        self.assertEqual(vuln_on.status_code, 200)
        self.assertNotIn(b'sessionid=lab_admin_9b1e4d08', vuln_on.content)
        self.assertIn(b'HttpOnly: B', vuln_on.content)
        guest = self.client.get(f'{self.base}render/{pk}/?mode=escaped&run=1234567890123456&viewer=guest&httponly=0')
        self.assertEqual(guest.status_code, 200)
        self.assertIn(b'&lt;script&gt;', guest.content)
        for bad_query in ('viewer=root&httponly=0', 'viewer=victim_demo&httponly=2'):
            bad = self.client.get(f'{self.base}render/{pk}/?mode=vulnerable&run=1234567890123456&{bad_query}')
            self.assertEqual(bad.status_code, 400)
