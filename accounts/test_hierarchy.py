from io import StringIO
from django.contrib import admin
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.test import TestCase
from accounts.models import User, SecurityAudit
from authentication.test_browser import link_browser


class HierarchyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser('system_owner', 'owner@test.local', 'test-only-password', is_owner=True)
        cls.a = User.objects.create_superuser('super_a', 'a@test.local', 'test-only-password')
        cls.b = User.objects.create_superuser('super_b', 'b@test.local', 'test-only-password')
        cls.staff = User.objects.create_user('staff', 'staff@test.local', 'test-only-password', is_staff=True)
        cls.user = User.objects.create_user('ordinary', 'user@test.local', 'test-only-password')

    def form(self, user, **changes):
        data = {'username': user.username, 'email': user.email, 'fullname': user.fullname,
                'date_joined_0': user.date_joined.strftime('%Y-%m-%d'),
                'date_joined_1': user.date_joined.strftime('%H:%M:%S'), 'is_active': 'on'}
        if user.is_staff: data['is_staff'] = 'on'
        if user.is_superuser: data['is_superuser'] = 'on'
        data.update(changes)
        return data

    def test_owner_database_constraints(self):
        for changes in ({'is_owner': True},):
            with self.assertRaises(IntegrityError), transaction.atomic():
                User.objects.filter(pk=self.a.pk).update(**changes)
        for field in ('is_active', 'is_staff', 'is_superuser'):
            with self.assertRaises(IntegrityError), transaction.atomic():
                User.objects.filter(pk=self.owner.pk).update(**{field: False})

    def test_two_way_equal_rank_and_owner_protected_direct_urls(self):
        for actor, target in ((self.a, self.b), (self.b, self.a), (self.a, self.owner)):
            link_browser(self.client, actor)
            base = f'/admin/accounts/user/{target.pk}/'
            for suffix, data in [('change/', self.form(target, fullname='forbidden')),
                                 ('change/', self.form(target, is_active='')),
                                 ('change/', self.form(target, is_superuser='')),
                                 ('delete/', {'post': 'yes'}),
                                 ('password/', {'password1': 'Other-Safe-Password-827!', 'password2': 'Other-Safe-Password-827!'})]:
                self.assertEqual(self.client.post(base+suffix, data).status_code, 403, (actor.pk, target.pk, suffix))
            target.refresh_from_db()
            self.assertTrue(target.is_active and target.is_superuser)
            self.assertEqual(target.fullname, '')
            self.assertTrue(target.check_password('test-only-password'))

    def test_mixed_bulk_is_atomic(self):
        link_browser(self.client, self.a)
        response = self.client.post('/admin/accounts/user/', {'action': 'delete_selected',
            '_selected_action': [str(self.user.pk), str(self.b.pk)], 'post': 'yes'})
        self.assertEqual(response.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.b.pk).exists())

    def test_only_owner_grants_and_revokes_superadmin(self):
        link_browser(self.client, self.a)
        response = self.client.post(f'/admin/accounts/user/{self.user.pk}/change/', self.form(self.user, is_staff='on', is_superuser='on'))
        self.assertEqual(response.status_code, 403)
        link_browser(self.client, self.owner)
        response = self.client.post(f'/admin/accounts/user/{self.user.pk}/change/', self.form(self.user, is_staff='on', is_superuser='on'))
        self.assertEqual(response.status_code, 302, response.content[:500])
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_superuser)
        response = self.client.post(f'/admin/accounts/user/{self.user.pk}/change/', self.form(self.user, is_superuser=''))
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_superuser)
        from django.contrib.admin.models import LogEntry
        for record in LogEntry.objects.all():
            self.assertTrue(record.object_repr.startswith('Account #'))
            self.assertNotIn(self.user.username, record.change_message)

    def test_superadmin_can_grant_admin_but_not_equal_rank_on_add(self):
        link_browser(self.client, self.a)
        response = self.client.post(f'/admin/accounts/user/{self.user.pk}/change/', self.form(self.user, is_staff='on'))
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_staff)
        from accounts.policy import validate_assignment
        from django.core.exceptions import PermissionDenied
        with self.assertRaises(PermissionDenied):
            validate_assignment(self.a, None, User(is_staff=True, is_superuser=True))
        with self.assertRaises(PermissionDenied):
            validate_assignment(self.owner, None, User(is_owner=True, is_staff=True, is_superuser=True))

    def test_indirect_permissions_and_audit_are_not_web_mutable(self):
        self.assertFalse(admin.site.is_registered(Group))
        self.assertFalse(admin.site.is_registered(Permission))
        link_browser(self.client, self.owner)
        for field in ('groups', 'user_permissions', 'is_owner'):
            response = self.client.post(f'/admin/accounts/user/{self.user.pk}/change/', self.form(self.user, **{field: '1'}))
            self.assertEqual(response.status_code, 403)
        record = SecurityAudit.objects.first()
        for suffix in ('change/', 'delete/'):
            self.assertEqual(self.client.post(f'/admin/accounts/securityaudit/{record.pk}/{suffix}', {'post': 'yes'}).status_code, 403)
        self.assertNotIn('test-only-password', str(list(SecurityAudit.objects.values())))

    def test_owner_self_protection_and_profile(self):
        link_browser(self.client, self.owner)
        for endpoint in (f'/api/user/{self.owner.pk}/', f'/admin/accounts/user/{self.owner.pk}/delete/'):
            response = self.client.delete(endpoint) if endpoint.startswith('/api/') else self.client.post(endpoint, {'post':'yes'})
            self.assertEqual(response.status_code, 403)
        response = self.client.patch('/api/update-profile/', {'fullname':'Personal name', 'is_owner':False}, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.is_owner)
        self.assertEqual(self.owner.fullname, 'Personal name')
        self.assertEqual(self.client.post(f'/admin/accounts/user/{self.owner.pk}/change/', self.form(self.owner, fullname='Self profile')).status_code, 302)
        response = self.client.post('/admin/password_change/', {'old_password':'test-only-password', 'new_password1':'Changed-Owner-Fixture-9274!', 'new_password2':'Changed-Owner-Fixture-9274!'})
        self.assertEqual(response.status_code, 302)
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password('Changed-Owner-Fixture-9274!'))
        self.assertTrue(SecurityAudit.objects.filter(action='admin.self_password', target_id_value=self.owner.pk).exists())
        self.assertEqual(self.client.get('/api/update-profile/').status_code, 401)

    def test_provision_transfer_recovery_validation(self):
        def command(username, mode, **kw):
            call_command('provision_owner', username, mode=mode, confirm=username, stdout=StringIO(), **kw)
        with self.assertRaises(CommandError): command(self.a.username, 'initial')
        with self.assertRaises(CommandError): command(self.a.username, 'transfer', from_owner='wrong')
        command(self.a.username, 'transfer', from_owner=self.owner.username)
        self.owner.refresh_from_db(); self.a.refresh_from_db()
        self.assertFalse(self.owner.is_owner)
        self.assertTrue(self.owner.is_superuser and self.a.is_owner)
        command(self.b.username, 'recovery', from_owner=self.a.username)
        self.assertTrue(User.objects.get(pk=self.b.pk).is_owner)
        self.assertEqual(User.objects.filter(is_owner=True).count(), 1)

    def test_initial_requires_explicit_valid_account_and_confirmation(self):
        User.objects.filter(pk=self.owner.pk).update(is_owner=False)
        for kw in ({'confirm':'wrong'}, {'confirm':self.user.username}):
            if kw['confirm'] == self.user.username:
                self.user.is_active=False; self.user.save()
            with self.assertRaises(CommandError):
                call_command('provision_owner', self.user.username, mode='initial', stdout=StringIO(), **kw)
        call_command('provision_owner', self.staff.username, mode='initial', confirm=self.staff.username, stdout=StringIO())
        self.staff.refresh_from_db()
        self.assertTrue(self.staff.is_owner and self.staff.is_staff and self.staff.is_superuser)

    def test_admin_api_scope_is_not_broadened(self):
        link_browser(self.client, self.owner)
        self.assertEqual(self.client.delete(f'/api/user/{self.a.pk}/').status_code, 403)
        link_browser(self.client, self.staff)
        self.assertEqual(self.client.get('/admin/accounts/user/').status_code, 403)
