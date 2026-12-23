from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from io import StringIO
from django.test import Client, TestCase, override_settings

from .models import CommunityComment, IntegrityComment, Item, XssItem, XssPayload
from .community_xss import FIXTURE_SOURCE, FIXTURE_SCRIPT, COOKIE_SAMPLE_SOURCE, script_hash
from html import escape


class CommunityTests(TestCase):
    base = '/api/research/xss/community/'
    password = 'Local_Test_Phrase_2026!'

    @classmethod
    def setUpTestData(cls):
        for name in ('attacker_demo', 'victim_demo', 'admin_demo'):
            get_user_model().objects.create_user(name, password=cls.password)
        Item.objects.create(name='Independent item', quantity=4)
        XssItem.objects.create(name='Independent XSS item', quantity=3)
        XssPayload.objects.create(method='TEXT', source='Archived fixture')

    def browser(self):
        browser = Client(enforce_csrf_checks=True, HTTP_X_LAB_REQUEST='research')
        self.assertEqual(browser.get(self.base + 'session/').status_code, 200)
        return browser

    @override_settings(LAB_SHOW_COMMUNITY_XSS=False)
    def test_community_navigation_hidden_without_disabling_api(self):
        response = self.client.get('/')
        self.assertNotContains(response, 'data-page="community-lab"')
        self.assertContains(response, 'data-page="xss-lab"', count=2)
        self.assertContains(response, 'id="community-lab" class="page" hidden')
        self.assertContains(response, 'id="xss-comparison-hint"')
        self.assertContains(response, 'id="journal-status"')
        self.assertEqual(self.client.get(self.base + 'session/').status_code, 200)

    @override_settings(LAB_SHOW_COMMUNITY_XSS=True)
    def test_community_navigation_opt_in(self):
        self.assertContains(self.client.get('/'), 'data-page="community-lab"', count=2)

    def test_four_subtabs_one_inspector(self):
        response = self.client.get('/')
        for name in ('comments', 'experiment', 'session', 'defense'):
            self.assertContains(response, f'data-community-tab="{name}"', count=1)
            self.assertContains(response, f'data-community-panel="{name}"', count=1)
        self.assertContains(response, 'id="http-inspector"', count=1)
        html=response.content.decode()
        community_html=html.split('<section id="community-lab"',1)[1].split('<section id="xss-lab"',1)[0]
        positions=[html.index(f'data-community-tab="{key}"') for key in ('session','comments','experiment','defense')]
        self.assertEqual(positions,sorted(positions))
        for identifier in ('community-comment-id','community-whoami','community-cookie-set','community-cookie-get','community-cookie-delete','legacy-xss-experiment','xss-form','xss-frame-safe','xss-frame-unsafe','obs-dom-run'):
            self.assertNotIn(f'id="{identifier}"', community_html)
        self.assertContains(response,'id="community-unselect"',count=1)

    def send(self, browser, method, url, data=None):
        return getattr(browser, method)(self.base + url, data=data or {}, content_type='application/json',
                                        HTTP_X_CSRFTOKEN=browser.cookies[settings.CSRF_COOKIE_NAME].value)

    def sign_in(self, browser, name):
        response = self.send(browser, 'post', 'session/', {'username': name, 'password': self.password})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['username'], name)
        return response

    def test_sessions_independent_and_protected(self):
        a, b = self.browser(), self.browser()
        response = self.sign_in(a, 'attacker_demo')
        cookie = response.cookies[settings.SESSION_COOKIE_NAME]
        self.assertTrue(cookie['httponly'])
        self.assertTrue(cookie['secure'])
        self.assertEqual(cookie['path'], self.base)
        self.assertEqual(cookie['samesite'], 'Strict')
        self.assertTrue(response.cookies[settings.CSRF_COOKIE_NAME]['httponly'])
        self.assertEqual(response.cookies[settings.CSRF_COOKIE_NAME]['path'], self.base)
        self.assertNotIn(self.password, response.content.decode())
        self.assertEqual(b.get(self.base + 'session/').json()['username'], 'Guest')
        self.sign_in(b, 'victim_demo')
        self.assertEqual(a.get(self.base + 'session/').json()['username'], 'attacker_demo')
        self.assertEqual(self.send(a, 'post', 'logout/').json()['username'], 'Guest')
        self.assertEqual(b.get(self.base + 'session/').json()['username'], 'victim_demo')
        self.assertFalse(get_user_model().objects.get(username='attacker_demo').password == self.password)

    def test_cookie_observation_only_boolean_and_author_scope(self):
        a, b, c, guest = [self.browser() for _ in range(4)]
        for browser, username in [(a, 'attacker_demo'), (b, 'victim_demo'), (c, 'admin_demo')]:
            self.sign_in(browser, username)
        sample = self.send(a, 'post', 'comments/', {'source': COOKIE_SAMPLE_SOURCE}).json()['id']
        ordinary = self.send(a, 'post', 'comments/', {'source': 'ordinary'}).json()['id']
        report = {'sample_id': sample, 'http_visible': True, 'http_httponly': True,
                  'js_visible': True, 'js_httponly': False}
        self.assertEqual(self.send(guest, 'post', 'cookie-events/', report).status_code, 401)
        self.assertEqual(self.send(a, 'post', 'cookie-events/', report).status_code, 403)
        self.assertEqual(self.send(b, 'post', 'cookie-events/', {**report, 'sample_id': ordinary}).status_code, 403)
        self.assertEqual(self.send(b, 'post', 'cookie-events/', {**report, 'cookie': 'not accepted'}).status_code, 400)
        self.assertEqual(self.send(b, 'post', 'cookie-events/', {**report, 'js_visible': 'true'}).status_code, 400)
        self.assertEqual(self.send(b, 'post', 'cookie-events/', report).status_code, 201)
        self.assertEqual(self.send(b, 'post', 'cookie-events/', report).status_code, 200)
        events = a.get(self.base + 'cookie-events/').json()['events']
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]['sample_id'], sample)
        self.assertEqual(events[0]['js_visible'], True)
        self.assertEqual(events[0]['js_httponly'], False)
        self.assertEqual(events[0]['evidence'], 'reader-reported')
        self.assertNotIn('cookie', events[0])
        for browser in [b, c]:
            self.assertEqual(browser.get(self.base + 'cookie-events/').json()['events'], [])
        self.assertEqual(guest.get(self.base + 'cookie-events/').status_code, 401)
        self.assertEqual(self.send(a, 'delete', f'comments/{sample}/').status_code, 200)
        self.assertEqual(a.get(self.base + 'cookie-events/').json()['events'], [])

    def test_owner_crud_and_scope(self):
        before = [list(model.objects.order_by('pk').values()) for model in (Item, XssItem, XssPayload)]
        a, b, admin = self.browser(), self.browser(), self.browser()
        self.assertEqual(self.send(a, 'post', 'comments/', {'source': 'hello'}).status_code, 401)
        self.sign_in(a, 'attacker_demo')
        self.sign_in(b, 'victim_demo')
        self.sign_in(admin, 'admin_demo')
        self.assertEqual(self.send(a, 'post', 'comments/', {'source': 'hello', 'author': 'admin_demo'}).status_code, 400)
        source = '<b>Văn bản & nội dung</b>'
        result = self.send(a, 'post', 'comments/', {'source': source})
        self.assertEqual(result.status_code, 201)
        pk = result.json()['id']
        path = f'comments/{pk}/'
        self.assertEqual(CommunityComment.objects.get(pk=pk).source, source)
        self.assertEqual(b.get(self.base + path).json()['author'], 'attacker_demo')
        self.assertEqual(self.send(b, 'patch', path, {'source': 'other'}).status_code, 403)
        self.assertEqual(self.send(b, 'delete', path).status_code, 403)
        self.assertEqual(self.send(admin, 'put', path, {'source': 'other'}).status_code, 403)
        self.assertEqual(self.send(a, 'put', path, {'source': 'updated'}).status_code, 200)
        self.assertEqual(self.send(a, 'patch', path, {'source': 'patched'}).status_code, 200)
        self.assertEqual(b.get(self.base + path).json()['source'], 'patched')
        self.assertEqual(self.send(admin, 'delete', path).status_code, 200)
        self.assertEqual(b.get(self.base + path).status_code, 404)
        self.assertEqual([list(model.objects.order_by('pk').values()) for model in (Item, XssItem, XssPayload)], before)

    def test_csrf_and_invalid_input(self):
        a = self.browser()
        self.assertEqual(a.post(self.base + 'session/', {'username': 'attacker_demo', 'password': self.password}, content_type='application/json').status_code, 403)
        self.assertEqual(self.send(a, 'post', 'session/', {'username': 'attacker_demo', 'password': 'incorrect'}).status_code, 401)
        self.sign_in(a, 'attacker_demo')
        for source in ('', ' ', 'x'*8001):
            self.assertEqual(self.send(a, 'post', 'comments/', {'source': source}).status_code, 400)
        self.assertEqual(CommunityComment.objects.count(), 0)

    def test_permission_probe_is_csrf_protected_and_never_mutates(self):
        a, b, guest = self.browser(), self.browser(), self.browser()
        self.sign_in(a, 'attacker_demo')
        self.sign_in(b, 'victim_demo')
        created = self.send(a, 'post', 'comments/', {'source': 'immutable test'}).json()
        path = f'comments/{created["id"]}/permissions/'
        before = list(CommunityComment.objects.values())
        for method in ('PUT', 'PATCH', 'DELETE'):
            self.assertEqual(self.send(a, 'post', path, {'method': method}).status_code, 200)
            self.assertEqual(self.send(b, 'post', path, {'method': method}).status_code, 403)
            self.assertEqual(self.send(guest, 'post', path, {'method': method}).status_code, 401)
        self.assertEqual(a.post(self.base+path, {'method':'PUT'}, content_type='application/json').status_code, 403)
        self.assertEqual(list(CommunityComment.objects.values()), before)

    def test_cookie_attributes_and_no_values_in_json(self):
        a = self.browser()
        response = self.send(a, 'post', 'cookies/')
        self.assertEqual(response.status_code, 200)
        visible, hidden = (response.cookies[name] for name in ('lab_test_visible', 'lab_test_httponly'))
        self.assertFalse(visible['httponly'])
        self.assertTrue(hidden['httponly'])
        for cookie in (visible, hidden):
            self.assertTrue(cookie['secure'])
            self.assertEqual(cookie['path'], self.base+'cookies/')
            self.assertEqual(cookie['max-age'], 300)
            self.assertEqual(cookie['samesite'], 'Strict')
        self.assertNotIn('test-only', response.content.decode())
        self.assertTrue(all(a.get(self.base+'cookies/').json()['received'].values()))
        self.assertEqual(self.send(a, 'delete', 'cookies/').status_code, 200)

    def test_xss_reset_clears_comments_and_preserves_accounts(self):
        user = get_user_model().objects.get(username='attacker_demo')
        CommunityComment.objects.create(id=99, author=user, source='Clear on reset')
        browser = self.browser()
        self.sign_in(browser, 'attacker_demo')
        main = list(Item.objects.order_by('pk').values())
        legacy = list(XssPayload.objects.values())
        call_command('lab', 'community', 'reset', yes=True, stdout=StringIO())
        self.assertEqual(list(XssPayload.objects.values()), legacy)
        self.assertFalse(CommunityComment.objects.exists())
        self.assertEqual(CommunityComment.objects.create(author=user, source='New').pk, 1)
        self.assertEqual(browser.get(self.base + 'session/').json()['username'], 'attacker_demo')
        self.assertTrue(get_user_model().objects.filter(pk=user.pk).exists())
        self.assertEqual(list(Item.objects.order_by('pk').values()), main)

    def test_community_render_isolated_and_exact_fixture_only(self):
        a = self.browser()
        self.sign_in(a, 'attacker_demo')
        before = list(XssPayload.objects.values())
        fixture = a.get(self.base + 'comments/').json()['fixture']
        self.assertEqual(fixture, FIXTURE_SOURCE)
        saved = self.send(a, 'post', 'comments/', {'source': fixture}).json()
        self.assertTrue(saved['observation_fixture'])
        path = f'/api/research/xss/render/community/{saved["id"]}/'
        for mode in ('vulnerable', 'escaped'):
            response = Client().get(path, {'mode': mode, 'run': 'verification_12345678'})
            self.assertEqual(response.status_code, 200)
            csp = response['Content-Security-Policy']
            self.assertIn("sandbox allow-scripts", csp)
            self.assertIn("connect-src 'none'", csp)
            self.assertNotIn('allow-same-origin', csp)
            self.assertNotIn('unsafe-inline', csp)
            self.assertEqual(script_hash(FIXTURE_SCRIPT) in csp, mode == 'vulnerable')
            self.assertContains(response, fixture if mode == 'vulnerable' else escape(fixture))
            self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(CommunityComment.objects.get(pk=saved['id']).source, fixture)
        self.assertEqual(list(XssPayload.objects.values()), before)
        edited = fixture + ' changed'
        self.assertFalse(self.send(a, 'patch', f'comments/{saved["id"]}/', {'source': edited}).json()['observation_fixture'])
        response = Client().get(path, {'mode': 'vulnerable', 'run': 'verification_12345678'})
        self.assertContains(response, escape(edited))
        self.assertNotIn(script_hash(FIXTURE_SCRIPT), response['Content-Security-Policy'])
        self.assertEqual(Client().get(path, {'mode': 'invalid', 'run': 'verification_12345678'}).status_code, 400)
        self.assertEqual(Client(HTTP_X_LAB_REQUEST='research').post(path).status_code, 405)
        self.send(a, 'delete', f'comments/{saved["id"]}/')
        self.assertEqual(Client().get(path, {'mode': 'escaped', 'run': 'verification_12345678'}).status_code, 404)


    def test_four_samples_and_distinct_rendering_policy(self):
        from .community_xss import SAMPLE_CATALOG, DOM_SAMPLE_SCRIPT, INTEGRITY_SAMPLE_SCRIPT
        a=self.browser()
        self.sign_in(a,'attacker_demo')
        catalog=a.get(self.base+'comments/').json()['samples']
        self.assertEqual(set(catalog), {'fixture','cookie','integrity','session'})
        for key, sample in catalog.items():
            with self.subTest(key=key):
                saved=self.send(a,'post','comments/',{'source':sample['source']}).json()
                self.assertEqual(saved['sample_kind'],key)
                self.assertEqual(CommunityComment.objects.get(pk=saved['id']).source,sample['source'])
                path=f'/api/research/xss/render/community/{saved["id"]}/'
                response=Client().get(path,{'mode':'vulnerable','run':'verification_12345678'})
                self.assertEqual(response.status_code,200)
                self.assertContains(response,'id="preview-title"')
                self.assertContains(response,'id="preview-action"')
                self.assertIn("connect-src 'none'",response['Content-Security-Policy'])
                if key in ('fixture','integrity'):
                    code=DOM_SAMPLE_SCRIPT if key=='fixture' else INTEGRITY_SAMPLE_SCRIPT
                    self.assertIn(script_hash('\n'+code+'\n'),response['Content-Security-Policy'])
                    self.assertContains(response,sample['source'])
                    markers = ('id="preview-methods"', 'id="method-put"', 'id="method-patch"', 'Bản sao giao diện HTTP') if key == 'fixture' else ('id="dom-target">Nội dung trước thực thi', 'Bản sao bình luận kiểm thử')
                    for marker in markers:
                        self.assertContains(response,marker)
                    control=Client().get(path,{'mode':'escaped','run':'verification_12345678'})
                    self.assertContains(control,escape(sample['source']))
                    self.assertNotIn(script_hash('\n'+code+'\n'),control['Content-Security-Policy'])
                else:
                    self.assertContains(response,escape(sample['source']))
                    self.assertNotIn(script_hash('\n'+DOM_SAMPLE_SCRIPT+'\n'),response['Content-Security-Policy'])
                    self.assertNotIn(script_hash('\n'+INTEGRITY_SAMPLE_SCRIPT+'\n'),response['Content-Security-Policy'])
                changed=sample['source']+' '
                result=self.send(a,'patch',f'comments/{saved["id"]}/',{'source':changed}).json()
                self.assertIsNone(result['sample_kind'])
                response=Client().get(path,{'mode':'vulnerable','run':'verification_12345678'})
                self.assertContains(response,escape(changed))

    def test_previous_rich_samples_are_not_invalidated(self):
        from .community_xss import PREVIOUS_DOM_SOURCES
        actor=self.browser();self.sign_in(actor,'attacker_demo')
        for source,kind in PREVIOUS_DOM_SOURCES.items():
            saved=self.send(actor,'post','comments/',{'source':source}).json()
            self.assertEqual(saved['sample_kind'],kind)
            self.assertTrue(saved['observation_fixture'])
            path=f'/api/research/xss/render/community/{saved["id"]}/'
            response=Client().get(path,{'mode':'vulnerable','run':'verification_12345678'})
            self.assertContains(response,source)
            self.assertIn(script_hash(source[len('<script>'):-len('</script>')]),response['Content-Security-Policy'])
            self.assertEqual(CommunityComment.objects.get(pk=saved['id']).source,source)

    def test_integrity_copy_from_ordinary_comment_and_custom_text(self):
        from .community_xss import INTEGRITY_SAMPLE_SOURCE, integrity_text, integrity_script
        a,b,guest,admin=self.browser(),self.browser(),self.browser(),self.browser()
        self.sign_in(a,'attacker_demo');self.sign_in(b,'victim_demo');self.sign_in(admin,'admin_demo')
        normal=self.send(b,'post','comments/',{'source':'Bàn phím tốt'}).json()
        self.send(b,'post','comments/',{'source':'Bình luận gần nhất'})
        newest=CommunityComment.objects.filter(author__username='victim_demo').latest('pk')
        sample_source=INTEGRITY_SAMPLE_SOURCE.replace('"Xấu quá"','"Không hài lòng"')
        sample=self.send(a,'post','comments/',{'source':sample_source}).json()
        self.assertEqual(sample['sample_kind'],'integrity');self.assertEqual(sample['integrity_text'],'Không hài lòng')
        self.assertEqual(self.send(guest,'post','integrity/',{'sample_id':sample['id']}).status_code,401)
        self.assertEqual(self.send(a,'post','integrity/',{'sample_id':sample['id']}).status_code,403)
        self.assertEqual(self.send(admin,'post','integrity/',{'sample_id':sample['id']}).status_code,409)
        self.assertEqual(self.send(b,'post','integrity/',{'sample_id':sample['id'],'id':normal['id']}).status_code,400)
        prepared=self.send(b,'post','integrity/',{'sample_id':sample['id']})
        self.assertEqual(prepared.status_code,201)
        target=prepared.json()['target']
        self.assertEqual(target['source'],'Bình luận gần nhất');self.assertEqual(target['source_comment_id'],newest.pk)
        self.assertTrue(target['armed']);self.assertIsNone(a.get(self.base+'integrity/').json()['target'])
        payload={'confirm':True,'run':target['run']}
        self.assertEqual(self.send(a,'patch','integrity/',payload).status_code,409)
        self.assertEqual(self.send(b,'patch','integrity/',{**payload,'source':'Bất kỳ'}).status_code,400)
        self.assertEqual(b.patch(self.base+'integrity/',data=payload,content_type='application/json').status_code,403)
        self.assertEqual(b.get(self.base+'integrity/').json()['target'],target)
        self.assertEqual(self.send(b,'patch','integrity/',payload).status_code,200)
        actual=b.get(self.base+'integrity/').json()['target']
        self.assertEqual(actual['id'],target['id']);self.assertEqual(actual['source_comment_id'],newest.pk)
        self.assertEqual(actual['source'],'Không hài lòng');self.assertFalse(actual['armed'])
        self.assertEqual(IntegrityComment.objects.get(pk=target['id']).source,'Không hài lòng')
        self.assertEqual(self.send(b,'patch','integrity/',payload).status_code,409)
        newest.refresh_from_db();self.assertEqual(newest.source,'Bình luận gần nhất')
        self.assertEqual(CommunityComment.objects.get(pk=normal['id']).source,'Bàn phím tốt')
        second=self.send(b,'post','integrity/',{'sample_id':sample['id']}).json()['target']
        self.assertNotEqual(second['run'],target['run']);self.assertEqual(self.send(b,'patch','integrity/',payload).status_code,409)
        newest.source='Sửa chủ động';newest.save()
        self.assertEqual(self.send(b,'patch','integrity/',{'confirm':True,'run':second['run']}).status_code,409)
        self.assertEqual(integrity_text(sample_source),'Không hài lòng')
        self.assertIsNone(integrity_text(sample_source+' '))
        self.assertIsNone(integrity_text(INTEGRITY_SAMPLE_SOURCE.replace('"Xấu quá"','"<tag>"')))
        self.assertIsNone(integrity_text(INTEGRITY_SAMPLE_SOURCE.replace('comment.dataset.executed','other.dataset.executed')))
        response=Client().get(f'/api/research/xss/render/community/{sample["id"]}/',{'mode':'vulnerable','run':'verification_12345678'})
        self.assertContains(response,sample_source)
        self.assertIn(script_hash('\n'+integrity_script('Không hài lòng')+'\n'),response['Content-Security-Policy'])
        self.assertIn("connect-src 'none'",response['Content-Security-Policy'])
