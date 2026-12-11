from django.test import TestCase, Client, override_settings
from django.core.cache import cache
from accounts.models import User
from authentication.test_browser import link_browser
from authentication.browser import safe_next

@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class LearningNavigationTests(TestCase):
    routes = ['/playground/', '/inspector/', '/fuzzing/', '/rate-limiting/', '/xss/stored/', '/xss/reflected/', '/access-control/', '/history/']
    admin_routes = ['/monitoring/requests/', '/monitoring/security/', '/dashboard/', '/users/']

    def test_guest_and_return_destinations(self):
        for path in self.routes + self.admin_routes:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302, path)
            self.assertEqual(safe_next(path), path)
        for path in ['/', '/guide/', '/settings/']:
            self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(safe_next('//evil.example/'), '/profile/')
        self.assertEqual(safe_next('/history/?next=https://evil.example'), '/profile/')

    def test_role_matrix_active_and_breadcrumb(self):
        for role, flags in [('User', {}), ('Admin', {'is_staff':True}), ('SuperAdmin', {'is_staff':True,'is_superuser':True}), ('Owner', {'is_staff':True,'is_superuser':True,'is_owner':True})]:
            cache.clear()
            user = User.objects.create_user(role, role+'@example.test', 'test-password', **flags)
            client = Client()
            _, login = link_browser(client, user)
            self.assertEqual(login.status_code, 200)
            for path in self.routes + self.admin_routes:
                response = client.get(path)
                self.assertEqual(response.status_code, 403 if path in self.admin_routes and not user.is_staff else 200, (role,path))
                if response.status_code == 200:
                    self.assertContains(response, 'aria-label="Đường dẫn"')
                    self.assertEqual(response.content.decode().count('class="nav-item active"'), 1, path)
                    self.assertNotContains(response, 'Phiên bản local: Mức')
            if not user.is_owner:
                user.is_active=False; user.save()
                self.assertEqual(client.get('/history/').status_code, 302)

    def test_guide_and_home_separate_reference(self):
        home = self.client.get('/').content.decode()
        self.assertLess(home.index('>Trang chủ</a>'), home.index('>Hướng dẫn sử dụng</a>'))
        self.assertNotIn('/api/user/', home)
        guide = self.client.get('/guide/').content.decode()
        for word in ['Parsing', 'validation', 'serialization', 'JWT', 'RBAC', 'Stored', 'Reflected', 'không phải công cụ bắt toàn bộ lưu lượng', '415', '429']:
            self.assertIn(word, guide)
