"""Real HTTP cross-port regression with disposable SQLite; never touches real DB."""
import http.cookiejar
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

root = Path(__file__).resolve().parents[1]

def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]

with tempfile.TemporaryDirectory(prefix='http-lab-cross-port-') as tmp:
    env = dict(os.environ, DJANGO_DB_PATH=str(Path(tmp)/'test.sqlite3'),
               DJANGO_SECRET_KEY=secrets.token_urlsafe(48), PYTHONUTF8='1')
    subprocess.run([sys.executable, 'manage.py', 'migrate', '--noinput'], cwd=root, env=env, check=True, stdout=subprocess.DEVNULL)
    fixture = "from accounts.models import User; User.objects.create_superuser('cross_owner','owner@example.test','Fixture-Only-9274!',is_owner=True); User.objects.create_user('cross_user','user@example.test','Fixture-Only-9274!')"
    subprocess.run([sys.executable, 'manage.py', 'shell', '-c', fixture], cwd=root, env=env, check=True, stdout=subprocess.DEVNULL)
    ports = [free_port(), free_port()]
    assert ports[0] != ports[1]
    processes = []
    jar = http.cookiejar.CookieJar()
    browser = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(jar))
    anonymous = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def call(port, path, method='GET', data=None, csrf=False, headers=None, client=browser):
        h = {'Content-Type':'application/json', **(headers or {})}
        if csrf:
            h['X-CSRFToken'] = next(c.value for c in jar if c.name == 'csrftoken')
        request = urllib.request.Request(f'http://127.0.0.1:{port}'+path, method=method,
            data=None if data is None else json.dumps(data).encode(), headers=h)
        try:
            result = client.open(request, timeout=5)
        except urllib.error.HTTPError as error:
            result = error
        with result:
            raw = result.read()
            return result.status, json.loads(raw) if 'application/json' in result.headers.get('Content-Type','') else None

    def state(port):
        code, payload = call(port, '/api/browser-session/')
        assert code == 200
        assert set(payload) == {'user','version'}
        return payload

    def login(port, username):
        version = state(port)['version']
        code, payload = call(port, '/api/browser-session/', 'POST',
            {'version':version, 'username':username, 'password':'Fixture-Only-9274!'}, csrf=True)
        assert code == 200, (code, payload)
        assert 'access' not in payload and 'refresh' not in payload
        return payload['version']

    try:
        for port in ports:
            processes.append(subprocess.Popen([sys.executable,'manage.py','runserver',f'127.0.0.1:{port}','--noreload'], cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        for port in ports:
            for attempt in range(60):
                try:
                    state(port)
                    break
                except (urllib.error.URLError, TimeoutError):
                    time.sleep(.2)
            else:
                raise RuntimeError('Local server failed to start')
        a,b = ports
        first = login(a, 'cross_owner')
        for path in ('/api/update-profile/','/api/user/','/api/monitoring/stats/','/lab/entries/','/admin/'):
            assert call(b,path)[0] == 200, path
        assert call(b,'/api/update-profile/','PATCH',{'fullname':'blocked'})[0] == 403
        assert call(b,'/api/update-profile/','PATCH',{'fullname':'cross-port'},csrf=True)[0] == 200
        assert call(b,'/api/update-profile/','PATCH',{'fullname':'blocked'},csrf=True,headers={'Origin':f'http://127.0.0.1:{a}'})[0] == 403
        assert call(b,'/api/update-profile/',headers={'Authorization':'Bearer invalid'})[0] == 401
        assert call(b,'/api/update-profile/',client=anonymous)[0] == 401
        code,pair = call(a,'/api/login/','POST',{'username':'cross_owner','password':'Fixture-Only-9274!'},client=anonymous)
        assert code == 200
        assert call(b,'/api/token/refresh/','POST',{'refresh':pair['refresh']},client=anonymous)[0] == 200
        assert call(b,'/api/logout/','POST',{'refresh':pair['refresh']},headers={'Authorization':'Bearer '+pair['access']},client=anonymous)[0] == 200
        assert call(a,'/api/token/refresh/','POST',{'refresh':pair['refresh']},client=anonymous)[0] == 401
        assert call(b,'/admin/')[0] == 200
        latest = login(b,'cross_user')
        assert call(a,'/api/browser-session/','DELETE',{'version':first},csrf=True)[0] == 409
        assert state(a)['user']['username'] == 'cross_user'
        assert call(a,'/admin/')[0] == 403
        assert call(a,'/api/update-profile/')[0] == 200
        assert call(a,'/api/browser-session/','DELETE',{'version':latest},csrf=True)[0] == 200
        assert state(b)['user'] is None
        assert call(b,'/api/update-profile/')[0] == 401
        print('PASS: two real HTTP servers, same hostname and temporary DB; cookie APIs/Admin, CSRF/cross-origin, invalid JWT/no-auth, independent JWT refresh/blacklist, switch/stale logout and cross-port revocation.')
    finally:
        for process in processes:
            process.terminate()
        for process in processes:
            process.wait(timeout=10)
