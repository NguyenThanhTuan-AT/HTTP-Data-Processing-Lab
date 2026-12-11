"""Read-only online backup; never overwrite an existing destination."""
import argparse
import os
from pathlib import Path
import sqlite3

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = Path(os.environ.get('DJANGO_DB_PATH', str(root / 'db.sqlite3'))).resolve()
destination = Path(args.output).resolve()
if not source.is_file():
    parser.error('Source database does not exist.')
if source == destination:
    parser.error('Backup destination must differ from source.')
# Exclusive creation protects earlier backups; backup also captures committed WAL.
with destination.open('xb'):
    pass
with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(destination) as dst:
    src.backup(dst)
print('Backup created:', destination)
