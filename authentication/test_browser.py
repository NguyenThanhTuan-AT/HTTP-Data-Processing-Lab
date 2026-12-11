from datetime import timedelta
from django.test import TestCase, Client
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from accounts.models import User
from authentication.models import BrowserIdentity


def link_browser(client, user, token=None):
    state = client.get('/api/browser-session/').json()
    token = token or RefreshToken.for_user(user)
    if not user.has_usable_password():
        user.set_password('test-only-password')
        user.save()
    password = 'test-password' if user.check_password('test-password') else 'test-only-password'
    response = client.post('/api/browser-session/', {
        'username': user.username, 'password': password, 'version': state['version']
    }, content_type='application/json', HTTP_X_CSRFTOKEN=client.cookies['csrftoken'].value)
    return token, response

class BrowserSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('browser_user', email='user@example.test', password='test-password')
        self.staff = User.objects.create_user('browser_staff', email='staff@example.test', is_staff=True, password='test-password')
        self.superuser = User.objects.create_superuser('browser_owner', email='owner@example.test', password='test-password')

    def bridge(self, user, client=None):
        client = client or self.client
        token, response = link_browser(client, user)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cookies['http_lab_browser']['httponly'])
        self.assertIn('_auth_user_id', client.session)
        return token

    def test_roles_direct_routes_and_role_changes(self):
        for path in ['/profile/', '/inspector/', '/users/', '/dashboard/', '/security-lab/']:
            self.assertEqual(self.client.get(path).status_code, 302)
        for user in [self.user, self.staff, self.superuser]:
            token = self.bridge(user)
            for path in ['/profile/', '/inspector/']:
                self.assertEqual(self.client.get(path).status_code, 200)
            for path in ['/users/', '/dashboard/', '/security-lab/']:
                self.assertEqual(self.client.get(path).status_code, 200 if user.is_staff else 403)
            self.assertEqual(self.client.get('/login/').status_code, 302)
            self.assertEqual(self.client.get('/register/').status_code, 302)
            self.assertEqual(self.client.get('/admin/').status_code, 200 if user.is_superuser else 403)
            self.assertEqual(self.client.get('/lab/render/').status_code, 200 if user.is_staff else 403)
            user.is_active = False
            user.save()
            self.assertEqual(self.client.get('/profile/').status_code, 302)
            self.assertEqual(self.client.post('/api/token/refresh/', {'refresh': str(token)}, content_type='application/json').status_code, 401)
            user.is_active = True
            user.save()
        self.bridge(self.staff)
        self.staff.is_staff = False
        self.staff.save()
        self.assertEqual(self.client.get('/dashboard/').status_code, 302)

    def test_bridge_csrf_ownership_and_revocation(self):
        strict = Client(enforce_csrf_checks=True)
        token = RefreshToken.for_user(self.user)
        self.assertEqual(strict.post('/api/browser-session/', {}, content_type='application/json').status_code, 403)
        version = strict.get('/api/browser-session/').json()['version']
        csrf = strict.cookies['csrftoken'].value
        linked = strict.post('/api/browser-session/', {'username': self.user.username, 'password': 'test-password', 'version': version}, content_type='application/json', HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(linked.status_code, 200)
        self.assertEqual(strict.delete('/api/browser-session/').status_code, 403)
        self.assertEqual(strict.delete('/api/browser-session/', {'version': linked.json()['version']}, content_type='application/json', HTTP_X_CSRFTOKEN=strict.cookies['csrftoken'].value).status_code, 200)
        self.assertEqual(self.client.post('/api/token/refresh/', {'refresh': str(token)}, content_type='application/json').status_code, 200)
        other = RefreshToken.for_user(self.staff)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION='Bearer '+str(RefreshToken.for_user(self.user).access_token))
        self.assertEqual(client.post('/api/logout/', {'refresh': str(other)}, format='json').status_code, 403)
        self.assertEqual(client.get('/api/browser-session/').status_code, 401)
        state = {'version': 0}
        self.assertEqual(client.post('/api/browser-session/', {'refresh': str(other), 'version': state['version']}, format='json').status_code, 401)
        self.assertEqual(self.client.post('/api/token/refresh/', {'refresh': str(other)}, content_type='application/json').status_code, 200)

    def test_expired_forged_and_blacklisted_cookie(self):
        token = self.bridge(self.user)
        token.blacklist()
        self.assertEqual(self.client.get('/profile/').status_code, 200)
        token = RefreshToken.for_user(self.user)
        token.set_exp(lifetime=timedelta(seconds=-1))
        BrowserIdentity.objects.filter(pk=self.client.cookies['http_lab_browser'].value.split('.')[0]).update(expires_at=__import__('django.utils.timezone', fromlist=['now']).now() - timedelta(seconds=1))
        self.assertEqual(self.client.get('/profile/').status_code, 302)
        self.client.cookies['http_lab_browser'] = 'forged'
        self.assertEqual(self.client.get('/dashboard/').status_code, 302)

    def test_admin_session_requires_all_three_flags(self):
        for user in [self.user, self.staff, self.superuser]:
            self.client.force_login(user)
            self.assertEqual(self.client.get('/admin/').status_code, 302)
            self.client.logout()
            response = self.client.post('/admin/login/?next=/admin/', {'username': user.username, 'password': 'test-password', 'next': '/admin/'})
            self.assertEqual(response.status_code, 302)
            self.client.logout()

    def test_unsafe_direct_response_is_sandboxed(self):
        self.bridge(self.staff)
        response = self.client.get('/lab/render/?mode=unsafe&confirm=local', HTTP_HOST='127.0.0.1', REMOTE_ADDR='127.0.0.1')
        self.assertEqual(response.status_code, 200)
        policy = response['Content-Security-Policy']
        self.assertIn('sandbox allow-scripts;', policy)
        self.assertNotIn('allow-same-origin', policy)
        self.assertIn("connect-src 'none'", policy)
        ordinary = RefreshToken.for_user(self.user).access_token
        self.assertEqual(self.client.get('/lab/render/', HTTP_AUTHORIZATION='Bearer '+str(ordinary)).status_code, 403)
        self.assertEqual(self.client.get('/lab/render/', HTTP_AUTHORIZATION='Bearer invalid').status_code, 403)

    def test_claim_spoof_and_profile_privilege_escalation_fail(self):
        token = RefreshToken.for_user(self.user)
        access = token.access_token
        access['is_staff'] = True
        access['is_superuser'] = True
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION='Bearer '+str(access))
        self.assertEqual(client.get('/api/user/').status_code, 403)
        self.assertEqual(client.get('/api/monitoring/stats/').status_code, 403)
        self.assertEqual(client.get('/lab/').status_code, 403)
        self.assertEqual(client.patch('/api/update-profile/', {'is_staff': True, 'is_superuser': True}, format='json').status_code, 200)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.is_superuser)
        self.assertEqual(self.client.post('/api/browser-session/', '[]', content_type='application/json', HTTP_AUTHORIZATION='Bearer '+str(access)).status_code, 401)

    def test_superuser_without_staff_and_inactive_admin_denied(self):
        for fields in [{'is_staff': False}, {'is_active': False}]:
            self.superuser.is_staff = True
            self.superuser.is_active = True
            for key, value in fields.items():
                setattr(self.superuser, key, value)
            self.superuser.save()
            self.client.force_login(self.superuser)
            for path in ['/admin/', '/admin/accounts/user/', '/admin/monitoring/httplog/']:
                self.assertEqual(self.client.get(path).status_code, 302)
            self.client.logout()
            response = self.client.post('/admin/login/', {'username': self.superuser.username, 'password': 'test-password'})
            self.assertEqual(response.status_code, 302)

    def test_playground_login_returns_to_lab_and_rejects_external_redirects(self):
        from authentication.browser import safe_next
        guest = Client()
        self.assertEqual(guest.get('/playground/')['Location'], '/login/?next=%2Fplayground%2F')
        state = guest.get('/api/browser-session/').json()
        response = guest.post('/api/browser-session/', {'username': self.user.username, 'password': 'test-password',
            'version': state['version'], 'next': '/playground/'}, content_type='application/json',
            HTTP_X_CSRFTOKEN=guest.cookies['csrftoken'].value)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['next'], '/playground/')
        for value in ['https://outside.test/', '//outside.test/', '/playground/?next=https://outside.test', '/playground/../admin/']:
            self.assertEqual(safe_next(value), '/profile/')
