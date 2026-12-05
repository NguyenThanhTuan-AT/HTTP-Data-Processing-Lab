from django.contrib import admin
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory, TestCase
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

    def test_superuser_cannot_delete_self_in_admin(self):
        other = User.objects.create_user('removable_user', 'removable@example.test', 'test-only-password')
        link_browser(self.client, self.owner)

        own_change = self.client.get(reverse('admin:accounts_user_change', args=[self.owner.pk]))
        self.assertEqual(own_change.status_code, 200)
        self.assertNotContains(own_change, reverse('admin:accounts_user_delete', args=[self.owner.pk]))

        own_delete_url = reverse('admin:accounts_user_delete', args=[self.owner.pk])
        self.assertEqual(self.client.get(own_delete_url).status_code, 403)
        self.assertEqual(self.client.post(own_delete_url, {'post': 'yes'}).status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())

        changelist_url = reverse('admin:accounts_user_changelist')
        confirm_self = self.client.post(changelist_url, {
            'action': 'delete_selected',
            '_selected_action': [str(self.owner.pk)],
        })
        self.assertEqual(confirm_self.status_code, 200)
        self.assertTrue(confirm_self.context['perms_lacking'])

        bulk_self = self.client.post(changelist_url, {
            'action': 'delete_selected',
            '_selected_action': [str(self.owner.pk)],
            'post': 'yes',
        })
        self.assertEqual(bulk_self.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())

        bulk_mixed = self.client.post(changelist_url, {
            'action': 'delete_selected',
            '_selected_action': [str(self.owner.pk), str(other.pk)],
            'post': 'yes',
        })
        self.assertEqual(bulk_mixed.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())
        self.assertTrue(User.objects.filter(pk=other.pk).exists())

        bulk_across = self.client.post(changelist_url, {
            'action': 'delete_selected',
            '_selected_action': [str(other.pk)],
            'select_across': '1',
            'post': 'yes',
        })
        self.assertEqual(bulk_across.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())

        user_admin = admin.site._registry[User]
        req = RequestFactory().post(changelist_url)
        req.user = self.owner
        with self.assertRaises(PermissionDenied):
            user_admin.delete_model(req, self.owner)
        with self.assertRaises(PermissionDenied):
            user_admin.delete_queryset(req, User.objects.filter(pk__in=[self.owner.pk, other.pk]))
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())

    def test_superuser_can_still_delete_other_users_in_admin(self):
        other_single = User.objects.create_user('del_single', 'del_single@example.test', 'test-only-password')
        other_bulk = User.objects.create_user('del_bulk', 'del_bulk@example.test', 'test-only-password')
        link_browser(self.client, self.owner)

        other_change = self.client.get(reverse('admin:accounts_user_change', args=[other_single.pk]))
        self.assertEqual(other_change.status_code, 200)
        self.assertContains(other_change, reverse('admin:accounts_user_delete', args=[other_single.pk]))

        single_delete = self.client.post(
            reverse('admin:accounts_user_delete', args=[other_single.pk]),
            {'post': 'yes'},
        )
        self.assertEqual(single_delete.status_code, 302)
        self.assertFalse(User.objects.filter(pk=other_single.pk).exists())

        bulk_delete = self.client.post(reverse('admin:accounts_user_changelist'), {
            'action': 'delete_selected',
            '_selected_action': [str(other_bulk.pk)],
            'post': 'yes',
        })
        self.assertEqual(bulk_delete.status_code, 302)
        self.assertFalse(User.objects.filter(pk=other_bulk.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())

    def test_superuser_cannot_deactivate_or_demote_self_in_admin(self):
        other = User.objects.create_user('toggle_user', 'toggle@example.test', 'test-only-password')
        link_browser(self.client, self.owner)

        own_change_url = reverse('admin:accounts_user_change', args=[self.owner.pk])
        own_page = self.client.get(own_change_url)
        self.assertEqual(own_page.status_code, 200)
        for field in ('is_active', 'is_staff', 'is_superuser'):
            self.assertNotContains(own_page, f'name="{field}"')

        post_res = self.client.post(own_change_url, {
            'username': self.owner.username,
            'email': self.owner.email,
            'first_name': '',
            'last_name': '',
            'fullname': 'Updated Owner',
            'avatar': '',
            'cover_image': '',
            'date_joined_0': self.owner.date_joined.strftime('%Y-%m-%d'),
            'date_joined_1': self.owner.date_joined.strftime('%H:%M:%S'),
            'is_active': '',
            'is_staff': '',
            'is_superuser': '',
        })
        self.assertEqual(post_res.status_code, 302)
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.is_active)
        self.assertTrue(self.owner.is_staff)
        self.assertTrue(self.owner.is_superuser)
        self.assertEqual(self.owner.fullname, 'Updated Owner')

        user_admin = admin.site._registry[User]
        req = RequestFactory().post(own_change_url)
        req.user = self.owner
        demoted = User.objects.get(pk=self.owner.pk)
        demoted.is_superuser = False
        with self.assertRaises(PermissionDenied):
            user_admin.save_model(req, demoted, form=None, change=True)

        other_change_url = reverse('admin:accounts_user_change', args=[other.pk])
        other_page = self.client.get(other_change_url)
        self.assertEqual(other_page.status_code, 200)
        for field in ('is_active', 'is_staff', 'is_superuser'):
            self.assertContains(other_page, f'name="{field}"')
