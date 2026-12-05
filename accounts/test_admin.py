from django.contrib import admin
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken

from accounts.models import User
from monitoring.models import HttpLog
from security_lab.models import LabEntry
from authentication.test_browser import link_browser


class AdminAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser('admin_test', 'admin@example.test', 'test-only-password')
        cls.staff = User.objects.create_user('staff_test', 'staff@example.test', is_staff=True)
        cls.log = HttpLog.objects.create(method='GET', route='api/users/', status_code=200, duration_ms=2)
        cls.entry = LabEntry.objects.create(author_alias='demo', content='<script>alert(1)</script>')

    def test_branding_and_registered_pages_render(self):
        _, linked = link_browser(self.client, self.owner)
        self.assertEqual(linked.status_code, 200)
        response = self.client.get(reverse('admin:index'))
        self.assertContains(response, 'Không gian quản trị')
        self.assertContains(response, 'css/admin.css')
        for name in ('accounts_user', 'monitoring_httplog', 'security_lab_labentry'):
            self.assertEqual(self.client.get(reverse(f'admin:{name}_changelist')).status_code, 200)
        response = self.client.get(reverse('admin:security_lab_labentry_change', args=[self.entry.pk]))
        self.assertContains(response, '&lt;script&gt;alert(1)&lt;/script&gt;')

    def test_tokens_are_not_registered(self):
        self.assertFalse(admin.site.is_registered(OutstandingToken))
        self.assertFalse(admin.site.is_registered(BlacklistedToken))

    def test_staff_denied_even_with_model_permission(self):
        link_browser(self.client, self.staff)
        self.assertEqual(self.client.get(reverse('admin:accounts_user_changelist')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:monitoring_httplog_changelist')).status_code, 403)
        self.staff.user_permissions.add(Permission.objects.get(codename='view_httplog'))
        self.assertEqual(self.client.get(reverse('admin:monitoring_httplog_changelist')).status_code, 403)

    def test_logs_cannot_be_modified_even_by_superuser(self):
        link_browser(self.client, self.owner)
        self.assertEqual(self.client.post(reverse('admin:monitoring_httplog_change', args=[self.log.pk]), {'method': 'DELETE'}).status_code, 403)
        self.assertEqual(self.client.post(reverse('admin:monitoring_httplog_delete', args=[self.log.pk])).status_code, 403)
        self.log.refresh_from_db()
        self.assertEqual(self.log.method, 'GET')

    def test_anonymous_redirects_to_login(self):
        self.assertRedirects(self.client.get(reverse('admin:index')), '/login/?next=%2Fadmin%2F')

    def test_admin_static_assets_work_without_debug(self):
        for path in ('admin/css/base.css', 'admin/js/theme.js', 'css/admin.css'):
            response = self.client.get('/static/' + path)
            self.assertEqual(response.status_code, 200)
            response.close()
        for path in ('admin/../__init__.py', 'admin/../../config/settings.py'):
            self.assertIn(self.client.get('/static/' + path).status_code, (400, 404))
