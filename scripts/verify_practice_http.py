"""Loopback HTTP smoke check with disposable DB and synthetic account only."""
import http.cookiejar
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

with tempfile.TemporaryDirectory(prefix='practice-http-') as directory:
    os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
    os.environ['DJANGO_DB_PATH'] = str(Path(directory) / 'http.sqlite3')
    os.environ['DJANGO_SECRET_KEY'] = 'disposable-local-http-smoke-key-not-for-deployment'
    import django
    django.setup()
    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    print('Preparing disposable database...', flush=True)
    call_command('migrate', verbosity=0, interactive=False)
    user = get_user_model().objects.create_user('http_fixture', 'http_fixture@example.com', 'Fixture-Only-9274!')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    origin = f'http://127.0.0.1:{port}'
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(jar))

    def request(path, data=None):
        headers = {'Content-Type': 'application/json'}
        if data is not None:
            headers['X-CSRFToken'] = next((c.value for c in jar if c.name == 'csrftoken'), '')
        req = urllib.request.Request(origin + path, data=None if data is None else json.dumps(data).encode(), headers=headers)
        try:
            response = opener.open(req, timeout=5)
        except urllib.error.HTTPError as error:
            response = error
        raw = response.read().decode()
        return response.status, json.loads(raw) if response.headers.get_content_type() == 'application/json' else raw

    process = subprocess.Popen([sys.executable, 'manage.py', 'runserver', f'127.0.0.1:{port}', '--noreload'],
        cwd=ROOT, env=os.environ.copy(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    print('Checking loopback HTTP...', flush=True)
    try:
        deadline = time.monotonic() + 20
        for _ in range(100):
            if time.monotonic() > deadline:
                raise RuntimeError('Loopback readiness deadline exceeded.')
            try:
                status, state = request('/api/browser-session/')
                if status == 200:
                    break
            except (OSError, urllib.error.URLError):
                time.sleep(.1)
        else:
            raise RuntimeError('Loopback HTTP server did not become ready.')
        assert request('/api/browser-session/', {'username': user.username, 'password': 'Fixture-Only-9274!', 'version': state['version']})[0] == 200
        status, page = request('/playground/')
        assert status == 200 and 'sandbox="allow-scripts"' in page and 'js/practice.js' in page
        assert request('/static/js/practice.js')[0] == 200
        for method, body, expected in [('POST', '{"name":"HTTP demo","quantity":1}', 201),
                                       ('PATCH', '{"quantity":2}', 200), ('DELETE', '', 204)]:
            status, result = request('/api/practice/execute/', {'target': '/api/practice/data/', 'method': method, 'body': body})
            assert status == 200 and result['status'] == expected, result
        for kind in ['fuzzing', 'security', 'rate']:
            status, result = request('/api/practice/suite/', {'kind': kind})
            assert status == 200 and result['passed'], result
        assert request('/api/practice/xss/', {'mode': 'stored'})[0] == 200
        assert request('/api/practice/xss/')[1]['stored_marker'] is True
        assert request('/api/practice/monitoring/')[0] == 403
        user.is_staff = True
        user.save()
        # Existing authority hash deliberately invalidates cookie after privilege change.
        assert request('/api/practice/history/')[0] == 401
        state = request('/api/browser-session/')[1]
        assert request('/api/browser-session/', {'username': user.username, 'password': 'Fixture-Only-9274!', 'version': state['version']})[0] == 200
        assert request('/api/practice/monitoring/')[0] == 200
        print('PASS: real loopback HTTP, cookie+CSRF, template/assets, CRUD, suites, stored session, RBAC and privilege revocation.')
    finally:
        process.terminate()
        process.wait(timeout=10)
        from django.db import connections
        connections.close_all()
