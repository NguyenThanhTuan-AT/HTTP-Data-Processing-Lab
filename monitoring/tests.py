from datetime import timedelta
from io import StringIO
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken
from monitoring.models import HttpLog
from monitoring.services import prune_old_logs

User = get_user_model()


class MonitoringRetentionAndResilienceTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user('mon_user', 'mon_user@example.com', 'Lab-Mon-9274!')
        self.admin = User.objects.create_superuser('mon_admin', 'mon_admin@example.com', 'Lab-Admin-9274!')

    def auth_as(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(user)}')

    def test_middleware_failure_does_not_break_api_response(self):
        self.auth_as(self.user)
        with patch('monitoring.middleware.HttpLog.objects.create', side_effect=RuntimeError('db locked')):
            with self.assertLogs('monitoring.middleware', level='WARNING'):
                response = self.client.get('/api/update-profile/')
        self.assertEqual(response.status_code, 200)

    def test_retention_prunes_by_age_and_max_rows(self):
        logs = [
            HttpLog.objects.create(method='GET', route='api/update-profile/', status_code=200, duration_ms=1.5)
            for _ in range(5)
        ]
        HttpLog.objects.filter(id=logs[0].id).update(created_at=timezone.now() - timedelta(days=40))

        deleted = prune_old_logs(max_rows=2, max_age_days=30)
        self.assertEqual(deleted, 3)
        self.assertEqual(HttpLog.objects.count(), 2)
        remaining_ids = list(HttpLog.objects.order_by('id').values_list('id', flat=True))
        self.assertEqual(remaining_ids, [logs[3].id, logs[4].id])

    def test_prune_endpoint_permissions_and_management_command(self):
        HttpLog.objects.create(method='GET', route='api/user/', status_code=200, duration_ms=2.0)
        HttpLog.objects.create(method='POST', route='api/login/', status_code=200, duration_ms=3.0)

        self.assertEqual(self.client.post('/api/monitoring/prune/', {}, format='json').status_code, 401)
        self.auth_as(self.user)
        self.assertEqual(self.client.post('/api/monitoring/prune/', {}, format='json').status_code, 403)

        self.auth_as(self.admin)
        res = self.client.post('/api/monitoring/prune/', {'max_rows': 1, 'max_age_days': 30}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['deleted'], 1)
        self.assertEqual(res.data['remaining'], 1)

        out = StringIO()
        call_command('prune_http_logs', '--max-rows', '0', '--days', '30', stdout=out)
        self.assertIn('Deleted 1 old HttpLog record(s).', out.getvalue())
        self.assertEqual(HttpLog.objects.count(), 0)

    def test_query_string_filtering_csv_export_and_security_headers(self):
        HttpLog.objects.create(method='POST', route='api/login/', status_code=401, duration_ms=4.2)
        HttpLog.objects.create(method='GET', route='api/update-profile/', status_code=200, duration_ms=1.8)
        self.auth_as(self.admin)

        filtered = self.client.get('/api/monitoring/logs/?method=post&status_code=401&route=login')
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(filtered.data['count'], 1)
        self.assertEqual(filtered.data['results'][0]['method'], 'POST')
        self.assertEqual(filtered.get('X-Content-Type-Options'), 'nosniff')
        self.assertEqual(filtered.get('Referrer-Policy'), 'same-origin')

        invalid_status = self.client.get('/api/monitoring/logs/?status_code=abc')
        self.assertEqual(invalid_status.status_code, 400)

        csv_res = self.client.get('/api/monitoring/logs/export/?method=POST', HTTP_ACCEPT='text/csv')
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn('text/csv', csv_res.get('Content-Type', ''))
        self.assertIn('attachment; filename="http_logs.csv"', csv_res.get('Content-Disposition', ''))
        csv_text = csv_res.content.decode('utf-8-sig')
        self.assertIn('id,created_at,method,route,status_code,duration_ms', csv_text)
        self.assertIn('api/login/', csv_text)
        self.assertNotIn('api/update-profile/', csv_text)

        gzip_res = self.client.get('/', HTTP_ACCEPT_ENCODING='gzip')
        self.assertEqual(gzip_res.status_code, 200)
        self.assertEqual(gzip_res.get('Content-Encoding'), 'gzip')

    def test_csv_accept_does_not_bypass_permissions(self):
        self.client.credentials()
        self.assertEqual(self.client.get('/api/monitoring/logs/export/', HTTP_ACCEPT='text/csv').status_code, 401)
        self.auth_as(self.user)
        self.assertEqual(self.client.get('/api/monitoring/logs/export/', HTTP_ACCEPT='text/csv').status_code, 403)
