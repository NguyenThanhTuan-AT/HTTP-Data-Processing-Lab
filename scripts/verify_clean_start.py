"""Verify a source-only copy with a new SQLite database and a real local HTTP server."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

source = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='http-lab-check-') as directory:
    clean = Path(directory) / 'project'
    shutil.copytree(source, clean, ignore=shutil.ignore_patterns(
        '.git', '.venv', '.verification', '__pycache__', '*.pyc', '*.sqlite3', '.local-secret', '.env'))
    env = dict(os.environ, DJANGO_DEBUG='false', DJANGO_DB_PATH=str(clean / 'db.sqlite3'))
    for command in [['check'], ['migrate', '--noinput'], ['makemigrations', '--check', '--dry-run']]:
        subprocess.run([sys.executable, 'manage.py', *command], cwd=clean, env=env, check=True)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    process = subprocess.Popen([sys.executable, 'manage.py', 'runserver', f'127.0.0.1:{port}', '--noreload'],
                               cwd=clean, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f'http://127.0.0.1:{port}'

    def request(path, body=None, token=None):
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = f'Bearer {token}'
        req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.status, response.read()

    try:
        for attempt in range(40):
            try:
                status, body = request('/')
                break
            except (urllib.error.URLError, TimeoutError):
                if process.poll() is not None:
                    raise RuntimeError('HTTP server stopped before startup')
                time.sleep(0.25)
        else:
            raise RuntimeError('HTTP server startup timed out')
        assert status == 200 and b'HTTP Data Processing Lab' in body
        status, body = request('/api/user/', {'username': 'smoke', 'email': 'smoke@example.com',
                                             'fullname': 'Local smoke', 'password': 'Smoke-Example-9274!'})
        assert status == 201 and 'password' not in json.loads(body)
        status, body = request('/api/login/', {'username': 'smoke', 'password': 'Smoke-Example-9274!'})
        assert status == 200
        token = json.loads(body)['access']
        status, body = request('/api/update-profile/', token=token)
        assert status == 200 and json.loads(body)['username'] == 'smoke'
        print('PASS: source-only copy, fresh migrations/check, real HTTP home/register/login/profile')
        print('Scope: reused installed Python dependencies; not a GitHub clone or member-machine confirmation.')
    finally:
        process.terminate()
        process.wait(timeout=10)
