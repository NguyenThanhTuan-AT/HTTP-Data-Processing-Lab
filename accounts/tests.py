from io import StringIO
import os
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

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
