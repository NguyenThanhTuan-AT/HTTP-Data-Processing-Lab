# Công cụ thực nghiệm
"""Start localhost verification with a newly created database, never the user's DB."""
import argparse
from datetime import datetime
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--port', type=int, default=8016)
args = parser.parse_args()
if not 1024 <= args.port <= 65535:
    parser.error('Port must be 1024–65535')
os.environ['DJANGO_SETTINGS_MODULE'] = 'research.settings'
from django.conf import settings
db = ROOT / '.verification' / ('isolated-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '.sqlite3')
db.parent.mkdir(exist_ok=True)
# Reserve a new filename; no existing DB can be reused accidentally.
db.touch(exist_ok=False)
settings.DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': db}}
class IsolatedMarker:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response['X-Lab-Isolated-Database'] = db.name
        return response

settings.MIDDLEWARE = ['__main__.IsolatedMarker', *settings.MIDDLEWARE]
import django
django.setup()
# Fixed redirect fixture exists only in this isolated process, never production URLs.
from django.http import HttpResponseRedirect
from django.urls import path
from research.urls import urlpatterns
urlpatterns.insert(0, path('api/research/verification-redirect/', lambda request: HttpResponseRedirect('/api/hhhh/i')))
from django.core.management import call_command
print(f'ISOLATED DATABASE: {db}', flush=True)
call_command('migrate', interactive=False, verbosity=0)
call_command('runserver', f'127.0.0.1:{args.port}', use_reloader=False)
