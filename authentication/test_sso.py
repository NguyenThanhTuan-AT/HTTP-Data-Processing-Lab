"""SSO regression cases. Django creates/destroys an isolated test database."""
from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch
from django.contrib.sessions.models import Session
from django.test import Client, TestCase
from rest_framework_simplejwt.tokens import RefreshToken
from accounts.models import User
from .browser import COOKIE, safe_next, valid_user
from .models import BrowserIdentity
from .test_browser import link_browser


class SSOTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser('sso_owner', 'sso_owner@example.test', 'test-only-password')
        cls.user = User.objects.create_user('sso_user', 'sso_user@example.test', 'test-only-password')
        cls.staff = User.objects.create_user('sso_staff', 'sso_staff@example.test', 'test-only-password', is_staff=True)

    def link(self, user, client=None):
        client = client or self.client
        token, response = link_browser(client, user)
        self.assertEqual(response.status_code, 200, response.content)
        return token, response.json()['version']

    def delete(self, version, client=None):
        client = client or self.client
        return client.delete('/api/browser-session/', {'version': version},
                             content_type='application/json',
                             HTTP_X_CSRFTOKEN=client.cookies['csrftoken'].value)

    def test_role_matrix_and_no_independent_login(self):
        self.assertEqual(self.client.get('/admin/').url, '/login/?next=%2Fadmin%2F')
        for user in (self.user, self.staff, self.owner):
            self.link(user)
            self.assertEqual(self.client.get('/admin/').status_code, 200 if user == self.owner else 403)
            result = self.client.post('/admin/login/', {'username': self.owner.username, 'password': 'test-only-password'})
            self.assertEqual(result.status_code, 405 if user == self.owner else 403)
            self.assertEqual(self.client.get('/api/browser-session/').json()['user']['id'], user.pk)
        self.assertEqual(self.client.get('/admin/login/?next=https://evil.test').url, '/admin/')

    def test_switch_both_directions_and_stale_requests(self):
        token, version = self.link(self.owner)
        old_key = self.client.session.session_key
        old_cookies = deepcopy(self.client.cookies)
        _, new_version = self.link(self.user)
        self.assertFalse(Session.objects.filter(session_key=old_key).exists())
        self.assertEqual(self.client.get('/admin/').status_code, 403)
        stale = Client()
        stale.cookies = old_cookies
        # A captured pre-switch credential is invalid; real tabs share the new cookie.
        self.assertEqual(stale.get('/admin/').status_code, 302)
        self.assertEqual(self.delete(version, stale).status_code, 409)
        result = stale.post('/api/browser-session/', {'version': version, 'refresh': str(token)},
                            content_type='application/json', HTTP_AUTHORIZATION='Bearer '+str(token.access_token))
        self.assertEqual(result.status_code, 401)
        self.assertEqual(self.client.get('/api/browser-session/').json()['user']['id'], self.user.pk)
        self.link(self.owner)
        self.assertNotEqual(old_key, self.client.session.session_key)
        self.assertEqual(self.client.get('/admin/').status_code, 200)
        self.assertEqual(self.delete(new_version).status_code, 409)

    def test_logout_both_directions_shared_tabs_and_no_resurrection(self):
        for endpoint in ('app', 'admin'):
            token, version = self.link(self.owner)
            stale = Client()
            stale.cookies = deepcopy(self.client.cookies)
            old_key = self.client.session.session_key
            result = self.delete(version) if endpoint == 'app' else self.client.post('/admin/logout/')
            self.assertIn(result.status_code, (200, 302))
            self.assertFalse(Session.objects.filter(session_key=old_key).exists())
            self.assertIsNone(stale.get('/api/browser-session/').json()['user'])
            self.assertEqual(stale.get('/admin/').status_code, 302)
            state = stale.get('/api/browser-session/').json()
            result = stale.post('/api/browser-session/', {'refresh': str(token), 'version': state['version']},
                                content_type='application/json', HTTP_AUTHORIZATION='Bearer '+str(token.access_token))
            self.assertEqual(result.status_code, 401)
            self.assertEqual(stale.post('/api/token/refresh/', {'refresh': str(token)}, content_type='application/json').status_code, 200)

    def test_expiry_revocation_inactive_privilege_and_password_change(self):
        for change in ('expired', 'inactive', 'staff', 'superuser', 'password'):
            self.owner.is_staff = self.owner.is_superuser = self.owner.is_active = True
            self.owner.set_password('test-only-password')
            self.owner.save()
            token, _ = self.link(self.owner)
            key = self.client.session.session_key
            if change == 'expired':
                token.set_exp(lifetime=timedelta(seconds=-1))
                BrowserIdentity.objects.filter(pk=self.client.cookies[COOKIE].value.split('.')[0]).update(expires_at=__import__('django.utils.timezone', fromlist=['now']).now() - timedelta(seconds=1))
            elif change == 'revoked':
                token.blacklist()
            elif change == 'password':
                self.owner.set_password('another-test-password')
                self.owner.save()
            else:
                setattr(self.owner, {'inactive': 'is_active', 'staff': 'is_staff', 'superuser': 'is_superuser'}[change], False)
                self.owner.save()
            self.assertEqual(self.client.get('/admin/accounts/user/').status_code, 302, change)
            self.assertIsNone(self.client.get('/api/browser-session/').json()['user'], change)
            self.assertFalse(Session.objects.filter(session_key=key).exists(), change)

    def test_csrf_session_fixation_https_and_subject_confusion(self):
        strict = Client(enforce_csrf_checks=True)
        before = strict.session
        before['untrusted'] = 'fixation'
        before.save()
        strict.cookies['sessionid'] = before.session_key
        strict.get('/api/browser-session/')
        fixed_cookie = strict.cookies[COOKIE].value
        _, response = link_browser(strict, self.owner)
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(before.session_key, strict.session.session_key)
        self.assertNotIn('untrusted', strict.session)
        self.assertNotEqual(strict.cookies[COOKIE].value, fixed_cookie)
        fixed = Client()
        fixed.cookies[COOKIE] = fixed_cookie
        self.assertEqual(fixed.get('/profile/').status_code, 302)
        for path in ('/admin/logout/', '/admin/accounts/user/add/'):
            self.assertEqual(strict.post(path, {}).status_code, 403)
        self.assertEqual(strict.get('/admin/logout/').status_code, 405)
        self.assertEqual(strict.get('/admin/').status_code, 200)
        other = RefreshToken.for_user(self.user)
        self.assertEqual(strict.get('/admin/', HTTP_AUTHORIZATION='Bearer '+str(other.access_token)).status_code, 403)
        version = strict.get('/api/browser-session/').json()['version']
        bad = strict.post('/api/browser-session/', {'version': version, 'refresh': str(other)},
                          content_type='application/json', HTTP_X_CSRFTOKEN=strict.cookies['csrftoken'].value,
                          HTTP_AUTHORIZATION='Bearer '+str(RefreshToken.for_user(self.owner).access_token))
        self.assertEqual(bad.status_code, 401)
        self.assertEqual(strict.get('/admin/').status_code, 200)
        # A Django session copied alongside a different browser authority cannot authenticate.
        other_client = Client()
        self.link(self.user, other_client)
        other_client.cookies['sessionid'] = strict.cookies['sessionid'].value
        self.assertEqual(other_client.get('/admin/').status_code, 403)
        secure = Client(enforce_csrf_checks=True)
        state = secure.get('/api/browser-session/', secure=True).json()
        pair = RefreshToken.for_user(self.owner)
        response = secure.post('/api/browser-session/', {'username': self.owner.username, 'password': 'test-only-password', 'version': state['version']},
                               content_type='application/json', secure=True,
                               HTTP_ORIGIN='https://testserver',
                               HTTP_X_CSRFTOKEN=secure.cookies['csrftoken'].value)
        self.assertEqual(response.status_code, 200)
        for name in (COOKIE, 'sessionid', 'csrftoken'):
            self.assertTrue(response.cookies[name]['secure'], name)
            self.assertEqual(response.cookies[name]['samesite'], 'Strict')
        self.assertTrue(response.cookies['sessionid']['httponly'])
        self.assertEqual(secure.post('/admin/logout/', secure=True,
                         HTTP_ORIGIN='https://testserver',
                         HTTP_X_CSRFTOKEN=secure.cookies['csrftoken'].value).status_code, 302)

    def test_safe_redirects(self):
        for value in ('https://evil.test', '//evil.test', '/\\evil.test', '/admin/../login/',
                      '/admin/%2f%2fevil', '/admin/logout/', '/admin/login/', '/admin/\r\nLocation:evil'):
            self.assertEqual(safe_next(value), '/profile/')
        self.assertEqual(safe_next('/admin/accounts/user/'), '/admin/accounts/user/')
        token = RefreshToken.for_user(self.owner)
        state = self.client.get('/api/browser-session/').json()
        response = self.client.post('/api/browser-session/', {'username': self.owner.username, 'password': 'test-only-password', 'version': state['version'], 'next': '//evil.test'},
                                    content_type='application/json')
        self.assertEqual(response.json()['next'], '/profile/')

    def test_bearer_api_contract_stays_independent(self):
        self.link(self.owner)
        token = RefreshToken.for_user(self.user)
        headers = {'HTTP_AUTHORIZATION': 'Bearer '+str(token.access_token)}
        self.assertEqual(self.client.get('/api/update-profile/', **headers).json()['id'], self.user.pk)
        self.assertEqual(self.client.get('/api/user/', **headers).status_code, 403)
        self.assertEqual(self.client.get('/admin/').status_code, 200)

    def test_stale_validation_cannot_revoke_new_login(self):
        self.link(self.owner)
        old = BrowserIdentity.objects.get(pk=self.client.cookies[COOKIE].value.split('.')[0])
        self.link(self.user)
        self.assertIsNone(valid_user(old))
        self.assertEqual(self.client.get('/api/browser-session/').json()['user']['id'], self.user.pk)

    def test_old_admin_form_csrf_cannot_logout_new_session(self):
        strict = Client(enforce_csrf_checks=True)
        self.link(self.owner, strict)
        old_csrf = strict.cookies['csrftoken'].value
        self.link(self.owner, strict)
        self.assertNotEqual(old_csrf, strict.cookies['csrftoken'].value)
        self.assertEqual(strict.post('/admin/logout/', HTTP_X_CSRFTOKEN=old_csrf).status_code, 403)
        self.assertEqual(strict.get('/admin/').status_code, 200)

    def test_api_logout_leaves_browser_and_admin_session_unchanged(self):
        token, _ = self.link(self.owner)
        key = self.client.session.session_key
        response = self.client.post('/api/logout/', {'refresh': str(token)}, content_type='application/json',
                                    HTTP_AUTHORIZATION='Bearer '+str(token.access_token))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Session.objects.filter(session_key=key).exists())
        self.assertEqual(self.client.get('/api/browser-session/').json()['user']['id'], self.owner.pk)

    def test_pending_migration_fails_closed_without_500(self):
        self.client.force_login(self.owner)
        with patch('authentication.browser.sso_available', return_value=False):
            self.assertEqual(self.client.get('/api/browser-session/').status_code, 503)
            self.assertEqual(self.client.get('/profile/').status_code, 302)
        with patch('authentication.admin_access.sso_available', return_value=False):
            self.assertEqual(self.client.get('/admin/').status_code, 503)
