"""Local HTTP benchmark script producing real latency metrics (min/median/p95/max)."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request


def percentile(sorted_values, pct):
    if not sorted_values:
        return 0.0
    idx = min(len(sorted_values) - 1, max(0, int(round((pct / 100.0) * (len(sorted_values) - 1)))))
    return sorted_values[idx]


def http_call(url, body=None, token=None, accept_gzip=False):
    headers = {'Accept': 'application/json'}
    if accept_gzip:
        headers['Accept-Encoding'] = 'gzip'
    if body is not None:
        headers['Content-Type'] = 'application/json'
    if token:
        headers['Authorization'] = f'Bearer {token}'
    data = None if body is None else json.dumps(body).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=headers)
    started = time.perf_counter()
    with urllib.request.urlopen(req, timeout=10) as res:
        payload = res.read()
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        return res.status, elapsed_ms, payload, dict(res.headers)


def run_benchmark(num_requests: int):
    source = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix='http-lab-bench-') as directory:
        clean = Path(directory) / 'project'
        shutil.copytree(
            source,
            clean,
            ignore=shutil.ignore_patterns('.git', '.venv', '__pycache__', '*.pyc', '*.sqlite3', '.local-secret', '.env'),
        )
        env = dict(os.environ, DJANGO_DEBUG='false', DJANGO_LOGIN_THROTTLE_RATE='1000/min')
        subprocess.run([sys.executable, 'manage.py', 'migrate', '--noinput'], cwd=clean, env=env, check=True, stdout=subprocess.DEVNULL)

        # Create a temporary admin user inside the isolated benchmark database.
        bench_env = dict(
            env,
            LOCAL_ADMIN_USERNAME='bench_admin',
            LOCAL_ADMIN_EMAIL='bench_admin@example.com',
            LOCAL_ADMIN_PASSWORD='Bench-Temp-Password-9274!',
        )
        subprocess.run([sys.executable, 'manage.py', 'ensure_local_admin'], cwd=clean, env=bench_env, check=True, stdout=subprocess.DEVNULL)

        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]

        proc = subprocess.Popen(
            [sys.executable, 'manage.py', 'runserver', f'127.0.0.1:{port}', '--noreload'],
            cwd=clean,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        base = f'http://127.0.0.1:{port}'
        try:
            for _ in range(40):
                try:
                    http_call(base + '/')
                    break
                except (urllib.error.URLError, TimeoutError):
                    time.sleep(0.25)
            else:
                raise RuntimeError('Benchmark server startup timed out')

            _, _, login_raw, _ = http_call(
                base + '/api/login/',
                body={'username': 'bench_admin', 'password': 'Bench-Temp-Password-9274!'},
            )
            access_token = json.loads(login_raw)['access']

            scenarios = [
                ('GET / (HTML + gzip)', base + '/', None, True),
                ('GET /api/update-profile/ (JWT)', base + '/api/update-profile/', access_token, True),
                ('GET /api/monitoring/stats/ (Admin)', base + '/api/monitoring/stats/', access_token, True),
            ]

            print(f'Benchmark timestamp (UTC): {datetime.now(timezone.utc).isoformat()}')
            print(f'Environment: Python {platform.python_version()} | {platform.system()} {platform.release()} | requests={num_requests}')
            print()
            print('| Endpoint | Requests | OK | Min (ms) | Median (ms) | p95 (ms) | Max (ms) |')
            print('|---|---:|---:|---:|---:|---:|---:|')
            for label, url, token, use_gzip in scenarios:
                latencies = []
                ok_count = 0
                for _ in range(num_requests):
                    status_code, ms, _, _ = http_call(url, token=token, accept_gzip=use_gzip)
                    if status_code == 200:
                        ok_count += 1
                    latencies.append(ms)
                latencies.sort()
                print(
                    f'| {label} | {num_requests} | {ok_count}/{num_requests} '
                    f'| {latencies[0]:.2f} | {statistics.median(latencies):.2f} '
                    f'| {percentile(latencies, 95):.2f} | {latencies[-1]:.2f} |'
                )
            print()
            print('Scope: single-process Django runserver + local SQLite (not a production load test).')
        finally:
            proc.terminate()
            proc.wait(timeout=10)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run local latency benchmark against HTTP Data Processing Lab.')
    parser.add_argument('--requests', type=int, default=60, help='Number of requests per endpoint (default: 60)')
    args = parser.parse_args()
    run_benchmark(max(5, args.requests))
