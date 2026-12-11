from pathlib import Path
from django.conf import settings
from django.test import TestCase


class WebUiTests(TestCase):
    def test_frontend_pages_render_with_shared_assets(self):
        routes = [
            ('/', 'HTTP Data Processing Lab'),
            ('/register/', 'Đăng ký tài khoản mới'),
            ('/login/', 'Đăng nhập'),
            ('/profile/', 'Hồ sơ cá nhân'),
            ('/users/', 'Quản lý người dùng'),
            ('/inspector/', 'HTTP Inspector'),
            ('/dashboard/', 'Dashboard Giám sát HTTP'),
            ('/security-lab/', 'Security Lab'),
            ('/settings/', 'Cài đặt'),
        ]
        for url, heading in routes:
            with self.subTest(url=url):
                response = self.client.get(url)
                if url in {'/profile/', '/users/', '/inspector/', '/dashboard/', '/security-lab/'}:
                    self.assertEqual(response.status_code, 302)
                    continue
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, heading)
                self.assertContains(response, '<title>HTTP Data Processing Lab</title>')
                self.assertContains(response, '/static/css/app.css')
                self.assertContains(response, '/static/js/app.js')

        settings_res = self.client.get('/settings/')
        self.assertContains(settings_res, 'data-theme-choice="light"')
        self.assertContains(settings_res, 'data-theme-choice="dark"')
        self.assertContains(settings_res, 'data-theme-choice="system"')

    def test_static_js_avoids_inner_html_sink(self):
        js_dir = Path(settings.BASE_DIR) / 'static' / 'js'
        js_files = sorted(js_dir.glob('*.js'))
        self.assertGreaterEqual(len(js_files), 6)
        for js_file in js_files:
            content = js_file.read_text(encoding='utf-8')
            self.assertNotIn('innerHTML', content, msg=f'Unsafe innerHTML found in {js_file.name}')
            self.assertNotIn('outerHTML', content, msg=f'Unsafe outerHTML found in {js_file.name}')

    def test_static_assets_served_when_debug_false(self):
        css_res = self.client.get('/static/css/app.css')
        js_res = self.client.get('/static/js/app.js')
        self.assertEqual(css_res.status_code, 200)
        self.assertEqual(js_res.status_code, 200)
        self.assertIn('text/css', css_res.get('Content-Type', ''))
        traversal_res = self.client.get('/static/../config/settings.py')
        self.assertIn(traversal_res.status_code, (400, 404))

    def test_inspector_uses_internal_allowlist_only(self):
        inspector_js = (Path(settings.BASE_DIR) / 'static' / 'js' / 'inspector.js').read_text(encoding='utf-8')
        for endpoint in [
            '/api/user/',
            '/api/user/{id}/',
            '/api/login/',
            '/api/token/refresh/',
            '/api/update-profile/',
            '/api/monitoring/logs/',
            '/api/monitoring/stats/',
            '/api/monitoring/prune/',
            '/lab/',
            '/lab/entries/',
        ]:
            self.assertIn(endpoint, inspector_js)
        self.assertNotIn('http://', inspector_js)
        self.assertNotIn('https://', inspector_js)

    def test_home_banner_uses_browser_identity_not_experimental_jwt(self):
        home = (Path(settings.BASE_DIR) / 'templates' / 'home.html').read_text(encoding='utf-8')
        app = (Path(settings.BASE_DIR) / 'static' / 'js' / 'app.js').read_text(encoding='utf-8')
        self.assertNotIn('tokens.access', home)
        self.assertIn('Phiên trình duyệt:', app)
