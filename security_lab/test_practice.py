import json
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken
from .practice_models import PracticeData, PracticeEvent


class PracticeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_user('practice_a', 'practice_a@example.com', 'Demo-Only-9274!')
        cls.other = User.objects.create_user('practice_b', 'practice_b@example.com', 'Demo-Only-9274!')
        cls.admin = User.objects.create_user('practice_admin', 'practice_admin@example.com', 'Demo-Only-9274!', is_staff=True)

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.login_as(self.user)

    def login_as(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(user)}')

    def execute(self, method='GET', **extra):
        return self.client.post('/api/practice/execute/',
            dict(target='/api/practice/data/', method=method, **extra), format='json')

    def test_crud_semantics_and_personal_isolation(self):
        self.assertEqual(self.execute().data['body']['item'], None)
        self.assertEqual(self.execute('PUT', body='{"name":"demo","quantity":1}').data['status'], 404)
        self.assertEqual(self.execute('POST', body='{"name":"demo","quantity":1}').data['status'], 201)
        self.assertEqual(self.execute('POST', body='{"name":"demo","quantity":1}').data['status'], 409)
        self.assertEqual(self.execute('PUT', body='{"name":"replacement"}').data['status'], 400)
        self.assertEqual(self.execute('PATCH', body='{"quantity":3}').data['status'], 200)
        self.assertEqual(self.execute('PUT', body='{"name":"replacement","quantity":0}').data['status'], 200)
        self.login_as(self.other)
        self.assertIsNone(self.execute().data['body']['item'])
        self.assertEqual(self.execute('DELETE').data['status'], 404)
        self.assertTrue(PracticeData.objects.filter(owner=self.user).exists())
        self.login_as(self.user)
        self.assertEqual(self.execute('DELETE').data['status'], 204)
        self.assertEqual(self.execute('DELETE').data['status'], 404)

    def test_allowlist_limits_headers_and_query(self):
        for target in ['https://example.com/', '//localhost/', '/api/user/', '/lab/reset/', '/api/practice/data/?secret=abc']:
            response = self.client.post('/api/practice/execute/', {'target': target, 'method': 'GET'}, format='json')
            self.assertEqual(response.status_code, 400)
        self.assertEqual(self.execute(headers={'Authorization': 'secret'}).status_code, 400)
        self.assertEqual(self.execute(headers={'Cookie': 'secret'}).status_code, 400)
        self.assertEqual(self.execute(headers={'X-Lab-Note': 'bad\r\nInjected: yes'}).status_code, 400)
        self.assertEqual(self.execute(body='x' * 4097).status_code, 400)
        result = self.execute(headers={'X-Lab-Note': 'demo'}, query='?format_hint=json').data
        self.assertEqual(result['body']['header'], 'demo')
        self.assertEqual(result['body']['query'], 'json')
        self.assertIn('Content-Type', result['headers'])
        self.assertGreaterEqual(result['time_ms'], 0)

    def test_suites_expected_actual_and_no_data_writes(self):
        PracticeData.objects.create(owner=self.user, name='preserve', quantity=42)
        for kind, count in [('fuzzing', 6), ('security', 4), ('rate', 8)]:
            response = self.client.post('/api/practice/suite/', {'kind': kind}, format='json')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data['count'], count)
            self.assertTrue(response.data['passed'], response.data)
        self.assertEqual(PracticeData.objects.get(owner=self.user).quantity, 42)
        self.assertEqual(self.client.post('/api/practice/suite/', {'kind': 'rate'}, format='json').status_code, 429)
        cache.clear()
        self.login_as(self.admin)
        result = self.client.post('/api/practice/suite/', {'kind': 'security'}, format='json').data
        self.assertTrue(result['passed'])
        self.assertEqual(result['results'][-1]['status'], 200)

    def test_history_omits_secrets_and_is_owner_scoped(self):
        self.execute('POST', body='{"name":"not-for-logs","quantity":1}', headers={'X-Lab-Note': 'never-log-me'})
        self.assertEqual(len(self.client.get('/api/practice/history/').data), 1)
        self.login_as(self.other)
        self.assertEqual(self.client.get('/api/practice/history/').data, [])
        self.assertEqual(self.client.get('/api/practice/monitoring/').status_code, 403)
        self.login_as(self.admin)
        result = self.client.get('/api/practice/monitoring/')
        self.assertEqual(result.status_code, 200)
        text = json.dumps(result.data, default=str)
        for secret in ['not-for-logs', 'never-log-me', 'Authorization', 'Cookie', 'password']:
            self.assertNotIn(secret, text)

    def test_guest_invalid_token_and_direct_endpoint_permissions(self):
        self.client.credentials()
        for path in ['data', 'rate', 'history', 'monitoring', 'xss']:
            self.assertEqual(self.client.get(f'/api/practice/{path}/').status_code, 401)
        self.assertEqual(self.client.post('/api/practice/suite/', {'kind': 'security'}, format='json').status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer invalid.jwt.token')
        self.assertEqual(self.client.get('/api/practice/history/').status_code, 401)

    def test_rate_window_and_no_arbitrary_suite_size(self):
        statuses = [self.client.get('/api/practice/rate/').status_code for _ in range(6)]
        self.assertEqual(statuses, [200] * 5 + [429])
        response = self.client.post('/api/practice/suite/', {'kind': 'rate', 'count': 100000, 'target': 'https://example.com'}, format='json')
        self.assertEqual(response.status_code, 400)
        response = self.client.post('/api/practice/suite/', {'kind': 'rate'}, format='json')
        self.assertEqual(response.data['count'], 8)
        self.assertTrue(response.data['passed'])

    def test_safe_xss_fixed_payload_and_session_owner_marker(self):
        self.assertFalse(self.client.get('/api/practice/xss/').data['stored_marker'])
        result = self.client.post('/api/practice/xss/', {'mode': 'reflected', 'payload': 'secret'}, format='json')
        self.assertIn('&lt;script nonce=', result.data['escaped'])
        self.assertNotIn('secret', result.data['payload'])
        self.assertFalse(self.client.get('/api/practice/xss/').data['stored_marker'])
        self.client.post('/api/practice/xss/', {'mode': 'stored'}, format='json')
        self.assertTrue(self.client.get('/api/practice/xss/').data['stored_marker'])
        self.login_as(self.other)
        self.assertFalse(self.client.get('/api/practice/xss/').data['stored_marker'])

    def test_retention_only_prunes_personal_metadata(self):
        PracticeEvent.objects.bulk_create([PracticeEvent(owner=self.user, kind='playground', method='GET',
            target='/api/practice/data/', status_code=200, duration_ms=0) for _ in range(201)])
        self.execute()
        self.assertEqual(PracticeEvent.objects.filter(owner=self.user).count(), 200)

    def test_browser_cookie_csrf_and_session_revocation(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        state = client.get('/api/browser-session/').json()
        csrf = client.cookies['csrftoken'].value
        response = client.post('/api/browser-session/',
            json.dumps({'username': self.user.username, 'password': 'Demo-Only-9274!', 'version': state['version']}),
            content_type='application/json', HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(client.get('/playground/').status_code, 200)
        payload = json.dumps({'target': '/api/practice/data/', 'method': 'GET'})
        self.assertEqual(client.post('/api/practice/execute/', payload, content_type='application/json').status_code, 403)
        csrf = client.cookies['csrftoken'].value
        self.assertEqual(client.post('/api/practice/execute/', payload, content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf).status_code, 200)
        self.user.is_active = False
        self.user.save()
        self.assertEqual(client.get('/api/practice/history/').status_code, 401)

    def test_xss_documents_are_fixed_isolated_and_defended(self):
        result = self.client.post('/api/practice/xss/', {'mode': 'reflected', 'payload': '<img src=https://outside.test>'}, format='json').data
        self.assertTrue(result['expected']['before_executed'])
        self.assertFalse(result['expected']['after_executed'])
        for field in ['before_document', 'after_document']:
            self.assertIn("default-src &#x27;none&#x27;", result[field])
            self.assertIn('parent.postMessage', result[field])
            self.assertNotIn('outside.test', result[field])
        self.assertIn('<script nonce=', result['before_document'])
        self.assertIn('&lt;script nonce=', result['after_document'])
        page = self.client.get('/').content.decode()
        self.assertIn('Guest có thể đọc hướng dẫn', page)

    def test_real_security_audit_is_separate_from_http_status(self):
        from accounts.models import SecurityAudit
        SecurityAudit.objects.create(action='browser.login_failed')
        self.client.post('/api/practice/suite/', {'kind': 'security'}, format='json')
        self.login_as(self.admin)
        data = self.client.get('/api/practice/monitoring/').data
        self.assertEqual(data['security_events'], [{'action': 'browser.login_failed', 'count': 1}])
        self.assertTrue(any(row['status_code'] == 401 for row in data['by_status']))

    def test_wrong_username_and_password_have_same_generic_message(self):
        from django.test import Client
        message = 'Tên đăng nhập hoặc mật khẩu không chính xác. Vui lòng kiểm tra và thử lại.'
        browser = Client(enforce_csrf_checks=True)
        for username, password in [('missing_fixture', 'wrong'), (self.user.username, 'wrong'),
                                   (self.user.username, 'Demo-Only-9274!')]:
            state = browser.get('/api/browser-session/').json()
            response = browser.post('/api/browser-session/', json.dumps({'username': username, 'password': password,
                'version': state['version']}), content_type='application/json',
                HTTP_X_CSRFTOKEN=browser.cookies['csrftoken'].value)
            if password == 'wrong':
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.json()['detail'], message)
            else:
                self.assertEqual(response.status_code, 200)
