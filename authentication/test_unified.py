from copy import deepcopy
from datetime import timedelta
from django.test import TestCase, Client
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken
from accounts.models import User
from authentication.models import BrowserIdentity
from authentication.test_browser import link_browser


class UnifiedAuthenticationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser('unified', 'unified@test.local', 'test-only-password')

    def test_cookie_works_on_all_apis_at_new_port_and_csrf(self):
        c = Client(enforce_csrf_checks=True)
        link_browser(c, self.user)
        for endpoint in ('/api/update-profile/', '/api/user/', '/api/monitoring/stats/', '/lab/entries/', '/admin/'):
            self.assertEqual(c.get(endpoint, HTTP_HOST='127.0.0.1:8001').status_code, 200, endpoint)
        self.assertEqual(c.patch('/api/update-profile/', {'fullname':'unsafe'}, content_type='application/json').status_code, 403)
        headers = {'HTTP_X_CSRFTOKEN':c.cookies['csrftoken'].value, 'HTTP_HOST':'127.0.0.1:8001'}
        self.assertEqual(c.patch('/api/update-profile/', {'fullname':'valid'}, content_type='application/json', **headers).status_code, 200)
        self.assertEqual(c.patch('/api/update-profile/', {'fullname':'cross origin'}, content_type='application/json', HTTP_ORIGIN='http://127.0.0.1:8000', **headers).status_code, 403)
        self.assertEqual(c.post('/lab/reset/', **headers).status_code, 200)
        self.assertEqual(c.post('/lab/reset/').status_code, 403)

    def test_jwt_invalid_empty_and_unknown_never_fall_back(self):
        link_browser(self.client, self.user)
        for value in ('Bearer invalid', 'Bearer', 'Basic invalid', ''):
            self.assertEqual(self.client.get('/api/update-profile/', HTTP_AUTHORIZATION=value).status_code, 401)
        anonymous = Client()
        self.assertEqual(anonymous.get('/api/update-profile/').status_code, 401)
        token = RefreshToken.for_user(self.user)
        self.assertEqual(anonymous.get('/api/update-profile/', HTTP_AUTHORIZATION='Bearer '+str(token.access_token)).status_code, 200)
        self.assertEqual(self.client.get('/api/browser-session/').json()['user']['id'], self.user.pk)

    def test_jwt_blacklist_refresh_and_logout_independent(self):
        link_browser(self.client, self.user)
        token = RefreshToken.for_user(self.user)
        key = self.client.cookies['http_lab_browser'].value
        result = self.client.post('/api/logout/', {'refresh':str(token)}, content_type='application/json', HTTP_AUTHORIZATION='Bearer '+str(token.access_token))
        self.assertEqual(result.status_code, 200)
        self.assertEqual(self.client.post('/api/token/refresh/', {'refresh':str(token)}, content_type='application/json').status_code, 401)
        self.assertEqual(self.client.cookies['http_lab_browser'].value, key)
        self.assertEqual(self.client.get('/admin/').status_code, 200)

    def test_expiry_inactive_password_and_rank_revoke_browser(self):
        for mode in ('expiry', 'inactive', 'password', 'rank'):
            self.user.is_active = self.user.is_staff = True
            self.user.set_password('test-only-password'); self.user.save()
            link_browser(self.client, self.user)
            if mode == 'expiry':
                BrowserIdentity.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
            elif mode == 'password':
                self.user.set_password('changed-password'); self.user.save()
            else:
                setattr(self.user, 'is_active' if mode == 'inactive' else 'is_staff', False); self.user.save()
            self.assertEqual(self.client.get('/api/update-profile/').status_code, 401, mode)
            self.assertIsNone(self.client.get('/api/browser-session/').json()['user'])

    def test_old_tab_cannot_logout_new_account_or_return_secrets(self):
        _, first = link_browser(self.client, self.user)
        old = Client(); old.cookies = deepcopy(self.client.cookies)
        _, second = link_browser(self.client, self.user)
        for c in (old, self.client):
            response = c.delete('/api/browser-session/', {'version':first.json()['version']}, content_type='application/json')
            self.assertEqual(response.status_code, 409)
        response = self.client.get('/api/browser-session/')
        self.assertEqual(response.json()['user']['id'], self.user.pk)
        self.assertEqual(set(response.json()), {'user', 'version'})
        self.assertNotIn('refresh', second.json())
        self.assertEqual(self.client.get('/admin/').status_code, 200)

    def test_browser_login_throttle_and_no_jwt_exchange(self):
        from django.core.cache import cache
        cache.clear()
        from unittest.mock import patch
        from rest_framework.throttling import ScopedRateThrottle
        with patch.dict(ScopedRateThrottle.THROTTLE_RATES, {'login':'2/min'}):
            # DRF settings are reloaded on setting_changed.
            state = self.client.get('/api/browser-session/').json()
            for expected in (401, 401, 429):
                result = self.client.post('/api/browser-session/', {'username':self.user.username, 'password':'wrong', 'version':state['version']}, content_type='application/json')
                self.assertEqual(result.status_code, expected)
        cache.clear()
        self.assertEqual(self.client.post('/api/browser-session/', {}, content_type='application/json', HTTP_AUTHORIZATION='Bearer invalid').status_code, 401)

    def test_malformed_login_and_nonloopback_transport_fail_closed(self):
        state = self.client.get('/api/browser-session/').json()
        for username, password in (([], 'x'), ('unified', {}), (None, None)):
            self.assertEqual(self.client.post('/api/browser-session/', {'username':username, 'password':password, 'version':state['version']}, content_type='application/json').status_code, 401)
        link_browser(self.client, self.user)
        self.assertEqual(self.client.get('/api/browser-session/', REMOTE_ADDR='192.0.2.10').status_code, 403)
        self.assertEqual(self.client.get('/api/update-profile/', REMOTE_ADDR='192.0.2.10').status_code, 401)
        self.assertEqual(self.client.get('/api/update-profile/', REMOTE_ADDR='192.0.2.10', secure=True).status_code, 200)
        self.assertEqual(self.client.get('/lab/render/', HTTP_AUTHORIZATION='').status_code, 403)
