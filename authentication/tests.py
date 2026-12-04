from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

User = get_user_model()


class AuthenticationSecurityTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user('sec_user', 'sec_user@example.com', 'Lab-Sec-9274!')
        self.inactive_user = User.objects.create_user(
            'sec_inactive', 'sec_inactive@example.com', 'Lab-Sec-9274!', is_active=False
        )
        self.admin = User.objects.create_superuser('sec_admin', 'sec_admin@example.com', 'Lab-Admin-9274!')

    def test_inactive_user_cannot_login_or_use_token(self):
        res = self.client.post(
            '/api/login/',
            {'username': 'sec_inactive', 'password': 'Lab-Sec-9274!'},
            format='json',
        )
        self.assertEqual(res.status_code, 401)
        token = AccessToken.for_user(self.inactive_user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(self.client.get('/api/update-profile/').status_code, 401)

    def test_refresh_token_flow_and_expired_refresh_rejected(self):
        login_res = self.client.post(
            '/api/login/',
            {'username': 'sec_user', 'password': 'Lab-Sec-9274!'},
            format='json',
        )
        self.assertEqual(login_res.status_code, 200)
        refresh_res = self.client.post(
            '/api/token/refresh/',
            {'refresh': login_res.data['refresh']},
            format='json',
        )
        self.assertEqual(refresh_res.status_code, 200)
        self.assertIn('access', refresh_res.data)

        expired_refresh = RefreshToken.for_user(self.user)
        expired_refresh.set_exp(lifetime=timedelta(seconds=-30))
        bad_refresh = self.client.post('/api/token/refresh/', {'refresh': str(expired_refresh)}, format='json')
        self.assertEqual(bad_refresh.status_code, 401)

    def test_authorization_header_schemes_and_role_isolation(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token not-a-bearer-jwt')
        self.assertEqual(self.client.get('/api/update-profile/').status_code, 401)

        user_token = AccessToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {user_token}')
        self.assertEqual(self.client.get('/api/update-profile/').status_code, 200)
        self.assertEqual(self.client.get('/api/user/').status_code, 403)
        self.assertEqual(self.client.get('/lab/').status_code, 403)
        self.assertEqual(self.client.get('/lab/entries/').status_code, 403)
        self.assertEqual(self.client.post('/lab/reset/', {}, format='json').status_code, 403)

    def test_logout_blacklists_refresh_token(self):
        login_res = self.client.post(
            '/api/login/',
            {'username': 'sec_user', 'password': 'Lab-Sec-9274!'},
            format='json',
        )
        self.assertEqual(login_res.status_code, 200)
        access = login_res.data['access']
        refresh = login_res.data['refresh']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        logout_res = self.client.post('/api/logout/', {'refresh': refresh}, format='json')
        self.assertEqual(logout_res.status_code, 200)

        # Refreshing with a blacklisted refresh token must be rejected with 401.
        self.client.credentials()
        retry_refresh = self.client.post('/api/token/refresh/', {'refresh': refresh}, format='json')
        self.assertEqual(retry_refresh.status_code, 401)

    def test_login_rate_limit_returns_429(self):
        cache.clear()
        original_rates = dict(ScopedRateThrottle.THROTTLE_RATES)
        ScopedRateThrottle.THROTTLE_RATES['login'] = '2/min'
        try:
            self.assertEqual(
                self.client.post('/api/login/', {'username': 'sec_user', 'password': 'wrong'}, format='json').status_code,
                401,
            )
            self.assertEqual(
                self.client.post('/api/login/', {'username': 'sec_user', 'password': 'wrong'}, format='json').status_code,
                401,
            )
            throttled = self.client.post('/api/login/', {'username': 'sec_user', 'password': 'wrong'}, format='json')
            self.assertEqual(throttled.status_code, 429)
            self.assertTrue(throttled.has_header('Retry-After'))
        finally:
            ScopedRateThrottle.THROTTLE_RATES = original_rates
            cache.clear()
