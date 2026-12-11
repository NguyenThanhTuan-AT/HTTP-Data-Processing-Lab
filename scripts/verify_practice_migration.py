"""Verify additive practice migration on online backup; never migrate the source DB."""
import hashlib
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
source = Path(os.environ.get('DJANGO_DB_PATH', ROOT / 'db.sqlite3')).resolve()
if not source.is_file():
    raise SystemExit('Source DB missing; no file created.')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


before = digest(source)
with tempfile.TemporaryDirectory(prefix='practice-migration-') as directory:
    copy = Path(directory) / 'copy.sqlite3'
    with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)) as src, closing(sqlite3.connect(copy)) as dst:
        src.backup(dst)
    with closing(sqlite3.connect(copy)) as db:
        existing = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        preserved = [t for t in ['accounts_user', 'monitoring_httplog', 'security_lab_labentry',
                     'token_blacklist_outstandingtoken', 'token_blacklist_blacklistedtoken',
                     'security_lab_practicedata', 'security_lab_practiceevent'] if t in existing]
        snapshots = {t: (list(db.execute(f'PRAGMA table_info("{t}")')),
                         list(db.execute(f'SELECT * FROM "{t}" ORDER BY rowid'))) for t in preserved}
    env = dict(os.environ, DJANGO_DB_PATH=str(copy))
    subprocess.run([sys.executable, 'manage.py', 'migrate', '--noinput'], cwd=ROOT, env=env, check=True)
    with closing(sqlite3.connect(copy)) as db:
        assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        for table, (columns, rows) in snapshots.items():
            names = ','.join('"' + col[1] + '"' for col in columns)
            assert list(db.execute(f'SELECT {names} FROM "{table}" ORDER BY rowid')) == rows, table
        for table in ['security_lab_practicedata', 'security_lab_practiceevent']:
            if table not in existing:
                assert db.execute(f'SELECT count(*) FROM {table}').fetchone()[0] == 0
    subprocess.run([sys.executable, 'manage.py', 'check'], cwd=ROOT, env=env, check=True)
assert digest(source) == before, 'Source database changed during verification (check concurrent writers).'
print('PASS: migrated backup, old account/data/log/token values preserved, integrity OK; source SHA-256 unchanged.')
