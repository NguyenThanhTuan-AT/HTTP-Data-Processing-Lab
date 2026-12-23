# Cấu hình ứng dụng
from pathlib import Path
import os
import secrets

BASE_DIR = Path(__file__).resolve().parent.parent
# Synthetic localhost lab only; no production credentials are used here.
SECRET_KEY = os.environ.get('LAB_SECRET_KEY') or secrets.token_urlsafe(48)
DEBUG = False
# Biến môi trường ghi đè cấu hình hiển thị lưu trên máy, nếu được đặt.
LAB_SHOW_COMMUNITY_XSS = (os.environ['LAB_SHOW_COMMUNITY_XSS'] == '1'
                          if 'LAB_SHOW_COMMUNITY_XSS' in os.environ else None)
LAB_COMMUNITY_VISIBILITY_FILE = BASE_DIR / '.verification' / 'community-ui.txt'
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']
INSTALLED_APPS = ['django.contrib.contenttypes', 'django.contrib.auth', 'django.contrib.sessions', 'django.contrib.staticfiles', 'rest_framework', 'research']
MIDDLEWARE = ['research.middleware.LocalOnly', 'django.middleware.security.SecurityMiddleware',
              'django.contrib.sessions.middleware.SessionMiddleware',
              'django.contrib.auth.middleware.AuthenticationMiddleware',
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
SESSION_COOKIE_NAME = 'lab_community_session'
SESSION_COOKIE_PATH = '/api/research/xss/community/'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_SAMESITE = 'Strict'
SESSION_COOKIE_AGE = 3600
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_SAMESITE = 'Strict'
CSRF_COOKIE_NAME = 'lab_community_csrf'
CSRF_COOKIE_PATH = SESSION_COOKIE_PATH
CSRF_COOKIE_HTTPONLY = True
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
DATA_UPLOAD_MAX_MEMORY_SIZE = 16384
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'no-referrer'
LOGGING = {'version': 1, 'disable_existing_loggers': False,
           'filters': {'redact_request': {'()': 'research.logging_filters.RedactRequestLine'}},
           'handlers': {'research_console': {'class': 'logging.StreamHandler', 'filters': ['redact_request']}},
           'loggers': {'django.server': {'handlers': ['research_console'], 'level': 'INFO', 'propagate': False}}}

