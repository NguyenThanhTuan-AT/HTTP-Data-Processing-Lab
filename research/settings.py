# Cấu hình ứng dụng
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
# Synthetic localhost lab only; no production credentials are used here.
SECRET_KEY = 'http-research-local-synthetic-only'
DEBUG = False
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']
INSTALLED_APPS = ['django.contrib.contenttypes', 'django.contrib.staticfiles', 'rest_framework', 'research']
MIDDLEWARE = ['research.middleware.LocalOnly', 'django.middleware.security.SecurityMiddleware',
              'django.middleware.common.CommonMiddleware', 'research.middleware.Measurement',
              'research.middleware.GzipJsonRequestMiddleware']
ROOT_URLCONF = 'research.urls'
TEMPLATES = [{'BACKEND': 'django.template.backends.django.DjangoTemplates',
              'DIRS': [BASE_DIR / 'research' / 'templates'], 'APP_DIRS': True}]
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': BASE_DIR / 'research.sqlite3',
                         'OPTIONS': {'timeout': 10}}}
REST_FRAMEWORK = {'DEFAULT_AUTHENTICATION_CLASSES': [], 'DEFAULT_PERMISSION_CLASSES': [],
                  'UNAUTHENTICATED_USER': None, 'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer']}
STATIC_URL = '/assets/'
STATICFILES_DIRS = [BASE_DIR / 'research' / 'static']
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
LANGUAGE_CODE = 'vi'
TIME_ZONE = 'Asia/Ho_Chi_Minh'
USE_TZ = True
DATA_UPLOAD_MAX_MEMORY_SIZE = 16384
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'no-referrer'
LOGGING = {'version': 1, 'disable_existing_loggers': False,
           'filters': {'redact_request': {'()': 'research.logging_filters.RedactRequestLine'}},
           'handlers': {'research_console': {'class': 'logging.StreamHandler', 'filters': ['redact_request']}},
           'loggers': {'django.server': {'handlers': ['research_console'], 'level': 'INFO', 'propagate': False}}}

