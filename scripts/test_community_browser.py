"""Optional browser integration for trusted comments; uses only a fresh test DB."""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
from urllib.request import build_opener, ProxyHandler

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / '.verification'


def run():
    try:
        from playwright.sync_api import sync_playwright, expect
    except ImportError:
        print('NOT RUN: optional Playwright package is not installed.')
        return 2

    VERIFY.mkdir(exist_ok=True)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    base = f'http://127.0.0.1:{port}'
    community = base + '/api/research/xss/community/'
    opener = build_opener(ProxyHandler({}))
    with (VERIFY / 'community-browser-server.log').open('wb') as log:
        server = subprocess.Popen([sys.executable, '-u', str(ROOT / 'scripts/run_isolated_lab.py'), '--port', str(port)],
                                  cwd=ROOT, env={**os.environ, 'LAB_SHOW_COMMUNITY_XSS': '1'}, stdout=log, stderr=subprocess.STDOUT)
        try:
            db = None
            for _ in range(60):
                if server.poll() is not None:
                    raise RuntimeError('Isolated server exited.')
                try:
                    with opener.open(base + '/', timeout=0.5) as response:
                        marker = response.headers.get('X-Lab-Isolated-Database', '')
                        candidate = (VERIFY / marker).resolve()
                        if candidate.parent == VERIFY.resolve() and marker.startswith('isolated-') and candidate.is_file():
                            db = candidate
                            break
                except OSError:
                    pass
                time.sleep(0.25)
            if db is None:
                raise RuntimeError('No verified isolated database. No writes attempted.')

            sys.path.insert(0, str(ROOT))
            os.environ['DJANGO_SETTINGS_MODULE'] = 'research.settings'
            from django.conf import settings
            settings.DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': db}}
            import django
            django.setup()
            from django.contrib.auth import get_user_model
            passwords = {name: secrets.token_urlsafe(24) for name in ('attacker_demo', 'victim_demo')}
            for name, password in passwords.items():
                get_user_model().objects.create_user(name, password=password)

            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                try:
                    a, b = browser.new_context(), browser.new_context()
                    for context in (a, b):
                        context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base+'/') else route.abort())

                    def open_session(context):
                        page = context.new_page()
                        response = page.goto(base+'/')
                        assert response.headers.get('x-lab-isolated-database') == db.name
                        page.locator('[data-page="community-lab"]:visible').first.click()
                        expect(page.locator('#community-tab-session')).to_be_enabled()
                        page.locator('#community-tab-session').click()
                        expect(page.locator('#community-session-status')).to_contain_text('Guest')
                        return page

                    def login(page, name):
                        page.locator('#community-username').select_option(name)
                        page.locator('#community-password').fill(passwords[name])
                        with page.expect_response(lambda r: r.url == community+'session/' and r.request.method == 'POST') as reply:
                            page.locator('#community-login button[type="submit"]').click()
                        assert reply.value.status == 200
                        expect(page.locator('#community-session-status')).to_contain_text({'attacker_demo':'Người dùng 01','victim_demo':'Người dùng 02'}[name])
                        assert passwords[name] not in page.locator('#request-view').text_content()

                    first, second = open_session(a), open_session(b)
                    login(first, 'attacker_demo')
                    with second.expect_response(lambda r: r.url == community+'session/' and r.request.method == 'GET') as reply:
                        second.locator('#community-tab-comments').click()
                    assert reply.value.json()['username'] == 'Guest'
                    expect(second.locator('#community-post')).to_be_disabled()
                    second.locator('#community-tab-session').click()
                    login(second, 'victim_demo')
                    first.locator('#community-tab-comments').click()
                    expect(first.locator('#community-identity')).to_contain_text('Người dùng 01')
                    source = '<b>Kiểm tra văn bản</b>'
                    first.locator('#community-source').fill(source)
                    with first.expect_response(lambda r: r.url == community+'comments/' and r.request.method == 'POST') as reply:
                        first.locator('#community-comment-form button[type="submit"]').click()
                    assert reply.value.status == 201
                    pk = reply.value.json()['id']
                    expect(first.locator('#community-rows')).to_contain_text(source)
                    expect(first.locator('#community-rows b')).to_have_count(0)

                    second.locator('#community-tab-comments').click()
                    expect(second.locator('#community-rows')).to_contain_text(source)
                    with second.expect_response(lambda r: r.url == community+f'comments/{pk}/' and r.request.method == 'GET') as reply:
                        second.locator('#community-rows tr[data-comment-id]').first.click()
                    assert reply.value.status == 200
                    expect(second.locator('#community-source')).to_have_value(source)
                    for id in ('post','put','patch','delete'):
                        expect(second.locator('#community-'+id)).to_be_disabled()
                    expect(second.locator('#community-source')).not_to_be_editable()
                    second.locator('#community-unselect').click()
                    expect(second.locator('#community-post')).to_be_enabled()
                    first.locator('#community-rows tr[data-comment-id]').first.click()
                    expect(first.locator('#community-put')).to_be_enabled()
                    expect(first.locator('#community-delete')).to_be_enabled()
                    first.locator('#community-unselect').click()
                    expect(first.locator('#community-post')).to_be_enabled()
                    print('PASS: independent sessions, trusted CRUD, owner controls and text display.')
                finally:
                    browser.close()
            return 0
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


if __name__ == '__main__':
    raise SystemExit(run())
