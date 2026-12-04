from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken
from security_lab.models import LabEntry

User = get_user_model()


class SecurityLabTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user('lab_user', 'lab_user@example.com', 'Lab-User-9274!')
        self.admin = User.objects.create_superuser('lab_admin', 'lab_admin@example.com', 'Lab-Admin-9274!')

    def auth_as(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(user)}')

    def test_lab_requires_admin_and_returns_ready_status(self):
        self.assertEqual(self.client.get('/lab/').status_code, 401)
        self.auth_as(self.user)
        self.assertEqual(self.client.get('/lab/').status_code, 403)
        self.auth_as(self.admin)
        res = self.client.get('/lab/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['status'], 'ready')
        self.assertTrue(res.data['safe_mode_default'])

    def test_stored_xss_default_patched_vs_local_unsafe_preview(self):
        self.auth_as(self.admin)
        payload = "<script>window.__xss='pwned';</script>"
        create_res = self.client.post(
            '/lab/entries/',
            {'author_alias': 'attacker_sim', 'content': payload},
            format='json',
        )
        self.assertEqual(create_res.status_code, 201)
        self.assertTrue(create_res.data['has_html_markup'])
        self.assertIn('&lt;script&gt;', create_res.data['escaped_content'])

        # Default /lab/render/ must stay patched and escape script tags.
        safe_res = self.client.get('/lab/render/', HTTP_HOST='127.0.0.1:8000', REMOTE_ADDR='127.0.0.1')
        self.assertEqual(safe_res.status_code, 200)
        self.assertEqual(safe_res.get('X-XSS-Lab-Mode'), 'patched-escaped')
        self.assertIn("script-src 'none'", safe_res.get('Content-Security-Policy', ''))
        safe_html = safe_res.content.decode('utf-8')
        self.assertIn('&lt;script&gt;', safe_html)
        self.assertNotIn(payload, safe_html)

        # Unsafe preview requires explicit confirm=local AND loopback source.
        missing_confirm = self.client.get('/lab/render/?mode=unsafe', HTTP_HOST='127.0.0.1:8000', REMOTE_ADDR='127.0.0.1')
        self.assertEqual(missing_confirm.status_code, 403)

        remote_blocked = self.client.get(
            '/lab/render/?mode=unsafe&confirm=local',
            HTTP_HOST='127.0.0.1:8000',
            REMOTE_ADDR='203.0.113.10',
        )
        self.assertEqual(remote_blocked.status_code, 403)

        forwarded_blocked = self.client.get(
            '/lab/render/?mode=unsafe&confirm=local',
            HTTP_HOST='127.0.0.1:8000',
            REMOTE_ADDR='127.0.0.1',
            HTTP_X_FORWARDED_FOR='203.0.113.10',
        )
        self.assertEqual(forwarded_blocked.status_code, 403)

        local_unsafe = self.client.get(
            '/lab/render/?mode=unsafe&confirm=local',
            HTTP_HOST='127.0.0.1:8000',
            REMOTE_ADDR='127.0.0.1',
        )
        self.assertEqual(local_unsafe.status_code, 200)
        self.assertEqual(local_unsafe.get('X-XSS-Lab-Mode'), 'vulnerable-local-only')
        self.assertIn(payload, local_unsafe.content.decode('utf-8'))

        # Reset removes synthetic attack payload and restores clean seed entries.
        reset_res = self.client.post('/lab/reset/', {}, format='json')
        self.assertEqual(reset_res.status_code, 200)
        self.assertEqual(LabEntry.objects.count(), 2)
        self.assertFalse(LabEntry.objects.filter(content__contains='<script>').exists())
