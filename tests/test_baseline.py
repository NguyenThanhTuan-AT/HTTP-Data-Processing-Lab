from datetime import timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken
from monitoring.models import HttpLog

User = get_user_model()


class BaselineTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user('student', 'student@example.com', 'Lab-Example-9274!')
        self.admin = User.objects.create_superuser('admin', 'admin@example.com', 'Lab-Admin-9274!')

    def login_as(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(user)}')

    def test_registration_validation_and_password_storage(self):
        body = {'username': 'newuser', 'email': 'new@example.com', 'fullname': 'Sinh viên',
                'password': 'Lab-New-9274!', 'is_staff': True}
        response = self.client.post('/api/user/', body, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertNotIn('password', response.data)
        user = User.objects.get(username='newuser')
        self.assertTrue(user.check_password(body['password']))
        self.assertFalse(user.is_staff)
        body['username'] = 'other'
        self.assertEqual(self.client.post('/api/user/', body, format='json').status_code, 400)
        body.update(email='invalid', username='bad')
        self.assertEqual(self.client.post('/api/user/', body, format='json').status_code, 400)

    def test_malformed_json(self):
        response = self.client.post('/api/user/', '{broken', content_type='application/json')
        self.assertEqual(response.status_code, 400)

    def test_login_refresh_and_invalid_credentials(self):
        response = self.client.post('/api/login/', {'username': 'student', 'password': 'Lab-Example-9274!'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        refresh = self.client.post('/api/token/refresh/', {'refresh': response.data['refresh']}, format='json')
        self.assertEqual(refresh.status_code, 200)
        self.assertEqual(self.client.post('/api/login/', {'username': 'student', 'password': 'wrong'}, format='json').status_code, 401)
        self.assertEqual(self.client.post('/api/token/refresh/', {'refresh': 'invalid'}, format='json').status_code, 401)

    def test_missing_invalid_and_expired_token(self):
        self.assertEqual(self.client.get('/api/update-profile/').status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer invalid')
        self.assertEqual(self.client.get('/api/update-profile/').status_code, 401)
        expired = AccessToken.for_user(self.user)
        expired.set_exp(lifetime=timedelta(seconds=-60))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {expired}')
        self.assertEqual(self.client.get('/api/update-profile/').status_code, 401)

    def test_profile_and_privilege_escalation(self):
        self.login_as(self.user)
        self.assertEqual(self.client.get('/api/update-profile/').status_code, 200)
        response = self.client.patch('/api/update-profile/', {'fullname': 'Updated', 'is_staff': True}, format='json')
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.fullname, 'Updated')
        self.assertFalse(self.user.is_staff)
        self.assertEqual(self.client.put('/api/update-profile/', {'email': 'changed@example.com'}, format='json').status_code, 200)

    def test_admin_permissions(self):
        for endpoint in ['/api/user/', '/api/monitoring/logs/', '/api/monitoring/stats/', '/lab/']:
            with self.subTest(endpoint=endpoint):
                self.assertEqual(self.client.get(endpoint).status_code, 401)
                self.login_as(self.user)
                self.assertEqual(self.client.get(endpoint).status_code, 403)
                self.client.credentials()
        self.login_as(self.user)
        self.assertEqual(self.client.delete(f'/api/user/{self.admin.id}/').status_code, 403)

    def test_admin_list_delete_and_protect_admin(self):
        self.login_as(self.admin)
        response = self.client.get('/api/user/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 2)
        self.assertNotIn('password', response.data['results'][0])
        self.assertEqual(self.client.delete(f'/api/user/{self.admin.id}/').status_code, 403)
        self.assertEqual(self.client.delete(f'/api/user/{self.user.id}/').status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertEqual(self.client.delete('/api/user/99999/').status_code, 404)

    def test_unsupported_method(self):
        self.login_as(self.admin)
        self.assertEqual(self.client.post('/api/update-profile/', {}, format='json').status_code, 405)

    def test_monitoring_metadata_and_stats(self):
        self.login_as(self.user)
        self.client.patch('/api/update-profile/?secret=do-not-log', {'fullname': 'private-body-value'}, format='json', HTTP_X_SECRET='private-header-value')
        log = HttpLog.objects.get()
        self.assertEqual(log.method, 'PATCH')
        self.assertEqual(log.status_code, 200)
        self.assertEqual(log.route, 'api/update-profile/')
        self.assertGreaterEqual(log.duration_ms, 0)
        stored = str(HttpLog.objects.values().get())
        for value in ['do-not-log', 'private-body-value', 'private-header-value', 'Bearer']:
            self.assertNotIn(value, stored)
        self.login_as(self.admin)
        response = self.client.get('/api/monitoring/logs/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)
        stats = self.client.get('/api/monitoring/stats/')
        self.assertEqual(stats.status_code, 200)
        self.assertEqual(stats.data['count'], 1)
        self.assertEqual(stats.data['by_status'], [{'status_code': 200, 'count': 1}])
        self.assertEqual(HttpLog.objects.count(), 1)

    def test_home_and_lab_status(self):
        self.assertContains(self.client.get('/'), 'HTTP Data Processing Lab')
        self.login_as(self.admin)
        self.assertEqual(self.client.get('/lab/').status_code, 501)
