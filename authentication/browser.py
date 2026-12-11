"""CSRF-protected browser session, independent of experimental JWT credentials."""
import json
import uuid
from functools import wraps
from urllib.parse import urlencode
from django.contrib.auth import authenticate, login, logout
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from rest_framework.throttling import ScopedRateThrottle
from types import SimpleNamespace
from accounts.policy import audit
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.db.models import F
from django.http import JsonResponse, HttpResponseForbidden
from django.shortcuts import redirect
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods
from accounts.models import User
from accounts.serializers import UserSerializer
from .models import BrowserIdentity

COOKIE = 'http_lab_browser'


def sso_available():
    tables = connection.introspection.table_names()
    if BrowserIdentity._meta.db_table not in tables:
        return False
    with connection.cursor() as cursor:
        columns = {c.name for c in connection.introspection.get_table_description(cursor, BrowserIdentity._meta.db_table)}
    return {'user_id', 'expires_at'}.issubset(columns)


def privileges(user):
    return f'{int(user.is_staff)}:{int(user.is_superuser)}:{int(user.is_owner)}'


def revoke(identity):
    """Caller holds the identity write lock; keep a tombstone for stale writes."""
    if identity.user_id:
        audit(None, identity.user, 'browser.revoke')
    if identity.admin_session:
        Session.objects.filter(session_key=identity.admin_session).delete()
    identity.user = None
    identity.expires_at = None
    identity.refresh = identity.auth_hash = identity.privileges = identity.admin_session = ''
    identity.secret = uuid.uuid4()
    identity.version += 1
    identity.save()


def identity_for(request):
    try:
        key, secret = request.COOKIES.get(COOKIE, '').split('.')
        identity = BrowserIdentity.objects.filter(pk=key).first()
        return identity if identity and constant_time_compare(str(identity.secret), secret) else None
    except (ValidationError, ValueError, TypeError):
        return None


def valid_user(identity):
    if identity and not BrowserIdentity.objects.filter(pk=identity.pk, secret=identity.secret, version=identity.version).exists():
        return None
    if not identity or not identity.user_id:
        return None
    try:
        user = User.objects.get(pk=identity.user_id, is_active=True)
        if (identity.expires_at and identity.expires_at > timezone.now()
                and constant_time_compare(identity.auth_hash, user.get_session_auth_hash())
                and identity.privileges == privileges(user)):
            return user
    except User.DoesNotExist:
        pass
    # Compare-and-swap: late invalidation cannot revoke a newer account.
    with transaction.atomic():
        if BrowserIdentity.objects.filter(pk=identity.pk, version=identity.version).update(version=F('version') + 1):
            identity.refresh_from_db()
            revoke(identity)
    return None


def transport_allowed(request):
    return request.is_secure() or request.META.get('REMOTE_ADDR') in ('127.0.0.1', '::1')


def browser_user(request):
    if not sso_available() or not transport_allowed(request):
        return None
    return valid_user(identity_for(request))


def safe_next(value):
    if value in ('/', '/profile/', '/settings/', '/inspector/', '/dashboard/', '/users/', '/security-lab/', '/playground/', '/guide/', '/fuzzing/', '/rate-limiting/', '/xss/stored/', '/xss/reflected/', '/access-control/', '/history/', '/monitoring/requests/', '/monitoring/security/'):
        return value
    if (isinstance(value, str) and value.startswith('/admin/')
            and all(c.isalnum() or c in '/_-' for c in value)
            and value not in {'/admin/login/', '/admin/logout/'}):
        return value
    return '/profile/'


def login_redirect(path):
    return redirect('/login/?' + urlencode({'next': safe_next(path)}))


def page_access(staff=False, guest=False):
    def decorate(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            user = browser_user(request)
            request.lab_user = user
            if guest and user:
                return redirect(safe_next(request.GET.get('next')))
            if not guest and not user:
                return login_redirect(request.path)
            if not guest and staff and not user.is_staff:
                return HttpResponseForbidden('Không có quyền truy cập.')
            response = view(request, *args, **kwargs)
            response['Cache-Control'] = 'no-store'
            return response
        return wrapped
    return decorate


@ensure_csrf_cookie
@require_http_methods(['GET', 'POST', 'DELETE'])
def browser_session(request):
    if not sso_available():
        response = JsonResponse({'detail': 'SSO chưa sẵn sàng: cần áp dụng migration authentication trước khi đăng nhập.'}, status=503)
        response['Cache-Control'] = 'no-store'
        return response
    if 'HTTP_AUTHORIZATION' in request.META:
        return JsonResponse({'detail': 'Browser session does not accept JWT credentials.'}, status=401)
    if not transport_allowed(request):
        return JsonResponse({'detail': 'HTTPS required outside loopback development.'}, status=403)
    identity = identity_for(request)
    set_identity_cookie = identity is None or request.method != 'GET'
    if request.method == 'GET':
        if identity is None:
            identity = BrowserIdentity.objects.create()
        user = valid_user(identity)
        identity.refresh_from_db()
        response = JsonResponse({'user': UserSerializer(user).data if user else None, 'version': identity.version})
    else:
        try:
            data = json.loads(request.body or '{}')
            if not isinstance(data, dict) or type(data.get('version')) is not int:
                raise ValueError()
        except (ValueError, TypeError):
            return JsonResponse({'detail': 'Session version required.'}, status=409)
        if identity is None:
            return JsonResponse({'detail': 'Initialize browser session first.'}, status=409)
        user = None
        if request.method == 'POST':
            throttle = ScopedRateThrottle()
            if not throttle.allow_request(request, SimpleNamespace(throttle_scope='login')):
                return JsonResponse({'detail': 'Quá nhiều lần đăng nhập. Vui lòng chờ một phút rồi thử lại.'}, status=429)
            if not isinstance(data.get('username'), str) or not isinstance(data.get('password'), str):
                return JsonResponse({'detail': 'Tên đăng nhập hoặc mật khẩu không chính xác. Vui lòng kiểm tra và thử lại.'}, status=401)
            user = authenticate(request, username=data.get('username'), password=data.get('password'))
            if not user or not user.is_active:
                audit(None, None, 'browser.login_failed')
                return JsonResponse({'detail': 'Tên đăng nhập hoặc mật khẩu không chính xác. Vui lòng kiểm tra và thử lại.'}, status=401)
        with transaction.atomic():
            changed = BrowserIdentity.objects.filter(pk=identity.pk, secret=identity.secret, version=data['version']).update(version=F('version') + 1)
            if not changed:
                return JsonResponse({'detail': 'Session changed; reload.'}, status=409)
            identity.refresh_from_db()
            previous = valid_user(identity)
            revoke(identity)
            logout(request)
            if request.method == 'POST':
                # Re-read current DB flags while holding the browser write lock.
                current = User.objects.filter(pk=user.pk, is_active=True).first()
                if not current or not constant_time_compare(current.password, user.password):
                    transaction.set_rollback(True)
                    return JsonResponse({'detail': 'Credentials changed; retry login.'}, status=401)
                user = current
                identity.user = user
                identity.auth_hash = user.get_session_auth_hash()
                identity.privileges = privileges(user)
                identity.expires_at = timezone.now() + timedelta(seconds=settings.BROWSER_SESSION_AGE)
                login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                request.session['browser_identity'] = str(identity.pk)
                request.session['browser_version'] = identity.version
                request.session.set_expiry(settings.BROWSER_SESSION_AGE)
                request.session.save()
                identity.admin_session = request.session.session_key
                identity.save()
                audit(user, user, 'browser.login')
                response = JsonResponse({'user': UserSerializer(user).data, 'version': identity.version, 'next': safe_next(data.get('next'))})
            else:
                audit(previous, previous, 'browser.logout')
                response = JsonResponse({'detail': 'Signed out.', 'version': identity.version})
    if set_identity_cookie:
        response.set_cookie(COOKIE, f'{identity.pk}.{identity.secret}', httponly=True,
                            secure=request.is_secure(), samesite='Strict', path='/')
    response['Cache-Control'] = 'no-store'
    return response
