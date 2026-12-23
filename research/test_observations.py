from django.conf import settings
from django.test import Client, TestCase

from .models import CommunityComment, Item, XssItem
from .observations import BASE, COOKIE_NAMES, COOKIE_PATH, SESSION_NAME, SESSION_PATH


class ObservationTests(TestCase):
    def browser(self):
        return Client(HTTP_X_LAB_REQUEST='research')

    def test_cookie_attributes_and_reset(self):
        browser = self.browser()
        self.assertEqual(browser.get(COOKIE_PATH).json()['received'], dict.fromkeys(COOKIE_NAMES, False))
        response = browser.post(COOKIE_PATH)
        self.assertEqual(response.status_code, 200)
        for i, name in enumerate(COOKIE_NAMES):
            cookie = response.cookies[name]
            self.assertEqual(cookie['path'], COOKIE_PATH)
            self.assertEqual(bool(cookie['httponly']), bool(i))
            self.assertTrue(cookie['secure'])
            self.assertEqual(cookie['samesite'], 'Strict')
            self.assertEqual(cookie['max-age'], 300)
            self.assertNotIn(cookie.value, response.content.decode())
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(browser.get(COOKIE_PATH).json()['received'], dict.fromkeys(COOKIE_NAMES, True))
        deleted = browser.delete(COOKIE_PATH)
        for name in COOKIE_NAMES:
            self.assertEqual(deleted.cookies[name]['max-age'], 0)
        # Django's test client is not a browser; it does not enforce expiry.
        page = browser.get(COOKIE_PATH + 'page/')
        self.assertContains(page, '/assets/observation-cookie.js')
        self.assertIn("script-src 'self'", page['Content-Security-Policy'])

    def test_session_independent_and_no_application_privileges(self):
        a, b = self.browser(), self.browser()
        before = [model.objects.count() for model in (CommunityComment, Item, XssItem)]
        self.assertEqual(a.get(SESSION_PATH + 'read/').status_code, 401)
        response = a.post(SESSION_PATH)
        self.assertEqual(response.status_code, 201)
        cookie = response.cookies[SESSION_NAME]
        self.assertTrue(cookie['httponly'])
        self.assertTrue(cookie['secure'])
        self.assertEqual(cookie['path'], SESSION_PATH)
        self.assertNotIn(cookie.value, response.content.decode())
        self.assertTrue(a.get(SESSION_PATH).json()['active'])
        self.assertEqual(a.get(SESSION_PATH + 'read/').status_code, 200)
        self.assertEqual(a.get(SESSION_PATH + 'edit/').status_code, 200)
        self.assertTrue(a.get(SESSION_PATH + 'edit/').json()['allowed'])
        self.assertEqual(a.get(SESSION_PATH + 'moderator/').status_code, 403)
        self.assertEqual(b.get(SESSION_PATH + 'read/').status_code, 401)
        self.assertEqual(b.get(SESSION_PATH).json()['active'], False)
        self.assertEqual(a.get('/api/research/xss/community/session/').json()['username'], 'Guest')
        b.post(SESSION_PATH)
        self.assertEqual(a.delete(SESSION_PATH).status_code, 200)
        self.assertEqual(a.get(SESSION_PATH + 'read/').status_code, 401)
        self.assertEqual(b.get(SESSION_PATH + 'read/').status_code, 200)
        b.delete(SESSION_PATH)
        self.assertEqual(before, [model.objects.count() for model in (CommunityComment, Item, XssItem)])

    def test_reject_cross_origin_or_missing_header(self):
        self.assertEqual(Client().post(COOKIE_PATH).status_code, 403)
        self.assertEqual(self.browser().post(SESSION_PATH, HTTP_ORIGIN='https://example.invalid').status_code, 403)
        self.assertEqual(self.browser().get(BASE + 'session/read/').status_code, 401)

    def test_short_session_expiration_keeps_cookie_without_privileges(self):
        import time
        browser = self.browser()
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.create_user(username='victim_demo')
        browser.force_login(user)
        auth_path = '/api/research/xss/community/session/'
        auth_before = browser.get(auth_path).json()
        self.assertTrue(auth_before['authenticated'])
        created = browser.post(SESSION_PATH+'?lifetime=short')
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()['expires_in'], 3)
        self.assertEqual(created.cookies[SESSION_NAME]['max-age'], 300)
        self.assertEqual(browser.get(SESSION_PATH+'read/').status_code, 200)
        time.sleep(3.1)
        self.assertIn(SESSION_NAME, browser.cookies)
        self.assertEqual(browser.get(SESSION_PATH+'read/').status_code, 401)
        self.assertEqual(browser.get(SESSION_PATH+'edit/').status_code, 401)
        self.assertEqual(browser.get(SESSION_PATH+'moderator/').status_code, 401)
        state = browser.get(SESSION_PATH).json()
        self.assertTrue(state['cookie_present'])
        self.assertFalse(state['active'])
        self.assertEqual(browser.delete(SESSION_PATH).status_code, 200)
        auth_after = browser.get(auth_path).json()
        self.assertEqual(auth_after['username'], auth_before['username'])
        self.assertEqual(auth_after['role'], auth_before['role'])
        self.assertTrue(auth_after['authenticated'])
