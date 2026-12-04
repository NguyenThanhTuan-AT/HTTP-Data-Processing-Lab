from io import StringIO
import os
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

User = get_user_model()


class EnsureLocalAdminCommandTests(TestCase):
    def test_skips_when_env_not_configured(self):
        out = StringIO()
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop('LOCAL_ADMIN_USERNAME', None)
            os.environ.pop('LOCAL_ADMIN_EMAIL', None)
            os.environ.pop('LOCAL_ADMIN_PASSWORD', None)
            with patch('accounts.management.commands.ensure_local_admin.load_dotenv_fallback', return_value={}):
                call_command('ensure_local_admin', '--if-configured', stdout=out)
        self.assertIn('Bo qua tao admin tu dong', out.getvalue())

    def test_creates_and_reuses_local_admin_idempotently(self):
        env_vars = {
            'LOCAL_ADMIN_USERNAME': 'ci_local_admin',
            'LOCAL_ADMIN_EMAIL': 'ci_local_admin@example.com',
            'LOCAL_ADMIN_PASSWORD': 'Ci-Temp-Password-9274!',
        }
        out1 = StringIO()
        out2 = StringIO()
        with patch.dict(os.environ, env_vars, clear=False):
            call_command('ensure_local_admin', stdout=out1)
            call_command('ensure_local_admin', stdout=out2)

        admin_user = User.objects.get(username='ci_local_admin')
        self.assertTrue(admin_user.is_staff)
        self.assertTrue(admin_user.is_superuser)
        self.assertTrue(admin_user.check_password('Ci-Temp-Password-9274!'))
        self.assertIn('Da tao tai khoan admin cuc bo', out1.getvalue())
        self.assertIn('da ton tai', out2.getvalue())

        updated_env = dict(env_vars, LOCAL_ADMIN_PASSWORD='Ci-Temp-Updated-9274!')
        out3 = StringIO()
        with patch.dict(os.environ, updated_env, clear=False):
            call_command('ensure_local_admin', '--sync-password', stdout=out3)
        admin_user.refresh_from_db()
        self.assertTrue(admin_user.check_password('Ci-Temp-Updated-9274!'))
        self.assertIn('Da dong bo', out3.getvalue())

    def test_admin_users_query_string_search_and_role_filter(self):
        admin = User.objects.create_superuser('q_admin', 'q_admin@example.com', 'Lab-Admin-9274!')
        User.objects.create_user('alice_sv', 'alice@example.com', 'Lab-User-9274!', fullname='Nguyen Alice')
        User.objects.create_user('bob_sv', 'bob@example.com', 'Lab-User-9274!', fullname='Tran Bob')

        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(admin)}')
        search_res = client.get('/api/user/?search=alice')
        self.assertEqual(search_res.status_code, 200)
        self.assertEqual(search_res.data['count'], 1)
        self.assertEqual(search_res.data['results'][0]['username'], 'alice_sv')

        staff_res = client.get('/api/user/?is_staff=true')
        self.assertEqual(staff_res.status_code, 200)
        self.assertEqual(staff_res.data['count'], 1)
        self.assertEqual(staff_res.data['results'][0]['username'], 'q_admin')
