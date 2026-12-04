from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken
from monitoring.models import HttpLog

User = get_user_model()


class FullSystemWorkflowTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser('e2e_admin', 'e2e_admin@example.com', 'Lab-Admin-9274!')

    def test_registration_rejects_duplicate_username_and_weak_password(self):
        valid = {
            'username': 'e2e_student',
            'email': 'e2e_student@example.com',
            'fullname': 'Sinh viên Kiểm thử',
            'password': 'Lab-Strong-9274!',
        }
        self.assertEqual(self.client.post('/api/user/', valid, format='json').status_code, 201)

        dup_username = dict(valid, email='other_email@example.com')
        self.assertEqual(self.client.post('/api/user/', dup_username, format='json').status_code, 400)

        weak_password = {
            'username': 'weak_user',
            'email': 'weak@example.com',
            'password': '123',
        }
        self.assertEqual(self.client.post('/api/user/', weak_password, format='json').status_code, 400)

    def test_pagination_404_and_method_not_allowed_across_endpoints(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(self.admin)}')
        self.assertEqual(self.client.get('/api/user/?page=999').status_code, 404)
        self.assertEqual(self.client.get('/api/monitoring/logs/?page=999').status_code, 404)
        self.assertEqual(self.client.delete('/api/login/').status_code, 405)
        self.assertEqual(self.client.post('/api/monitoring/stats/', {}, format='json').status_code, 405)

    def test_end_to_end_user_lifecycle_monitoring_and_security_lab(self):
        # 1. Register user
        reg_res = self.client.post(
            '/api/user/',
            {
                'username': 'flow_user',
                'email': 'flow_user@example.com',
                'fullname': 'Flow User',
                'password': 'Lab-Flow-9274!',
            },
            format='json',
        )
        self.assertEqual(reg_res.status_code, 201)
        user_id = reg_res.data['id']

        # 2. Login and refresh JWT
        login_res = self.client.post(
            '/api/login/',
            {'username': 'flow_user', 'password': 'Lab-Flow-9274!'},
            format='json',
        )
        self.assertEqual(login_res.status_code, 200)
        refresh_res = self.client.post(
            '/api/token/refresh/',
            {'refresh': login_res.data['refresh']},
            format='json',
        )
        self.assertEqual(refresh_res.status_code, 200)

        # 3. Profile GET / PATCH / PUT using refreshed token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh_res.data['access']}")
        self.assertEqual(self.client.get('/api/update-profile/').status_code, 200)
        patch_res = self.client.patch(
            '/api/update-profile/',
            {'fullname': 'Flow Updated', 'is_staff': True},
            format='json',
        )
        self.assertEqual(patch_res.status_code, 200)
        self.assertFalse(patch_res.data['is_staff'])

        put_res = self.client.put(
            '/api/update-profile/',
            {'email': 'flow_new@example.com', 'fullname': 'Flow Put Updated'},
            format='json',
        )
        self.assertEqual(put_res.status_code, 200)
        self.assertEqual(put_res.data['email'], 'flow_new@example.com')

        # 4. Admin checks monitoring stats/logs and deletes regular user
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(self.admin)}')
        stats_res = self.client.get('/api/monitoring/stats/')
        self.assertEqual(stats_res.status_code, 200)
        self.assertGreaterEqual(stats_res.data['count'], 5)

        logs_res = self.client.get('/api/monitoring/logs/?page=1')
        self.assertEqual(logs_res.status_code, 200)
        self.assertGreaterEqual(logs_res.data['count'], 5)
        all_logged = str(list(HttpLog.objects.values()))
        for secret in ['Lab-Flow-9274!', 'flow_new@example.com', 'Bearer']:
            self.assertNotIn(secret, all_logged)

        # 5. Security Lab workflow under admin
        self.assertEqual(self.client.get('/lab/').status_code, 200)
        self.assertEqual(
            self.client.post(
                '/lab/entries/',
                {'author_alias': 'qa_sim', 'content': '<img src=x onerror=alert(1)>'},
                format='json',
            ).status_code,
            201,
        )
        safe_html = self.client.get('/lab/render/', HTTP_HOST='127.0.0.1:8000', REMOTE_ADDR='127.0.0.1').content.decode('utf-8')
        self.assertIn('&lt;img src=x onerror=alert(1)&gt;', safe_html)
        self.assertEqual(self.client.post('/lab/reset/', {}, format='json').status_code, 200)

        # 6. Admin deletes regular user
        self.assertEqual(self.client.delete(f'/api/user/{user_id}/').status_code, 204)
        self.assertFalse(User.objects.filter(pk=user_id).exists())
