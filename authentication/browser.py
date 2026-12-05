"""CSRF-protected JWT exchange; browser authority lives in the database."""
import json
import uuid
from functools import wraps
from urllib.parse import urlencode
from django.contrib.auth import login, logout
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.db.models import F
from django.http import JsonResponse, HttpResponseForbidden
from django.shortcuts import redirect
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from rest_framework.exceptions import AuthenticationFailed
from accounts.models import User
from accounts.serializers import UserSerializer
from .models import BrowserIdentity

COOKIE = 'http_lab_browser'
ERRORS = (TokenError, InvalidToken, AuthenticationFailed, User.DoesNotExist,
          KeyError, ValueError, TypeError, ValidationError)


def sso_available():
    return BrowserIdentity._meta.db_table in connection.introspection.table_names()


def refresh_user(raw):
    token = RefreshToken(raw)
    user = User.objects.get(pk=token['user_id'], is_active=True)
    return token, user


def privileges(user):
    return f'{int(user.is_staff)}:{int(user.is_superuser)}'


def revoke(identity):
    """Caller holds the identity write lock; keep a tombstone for stale writes."""
    try:
        RefreshToken(identity.refresh).blacklist()
    except ERRORS:
        pass
    if identity.admin_session:
        Session.objects.filter(session_key=identity.admin_session).delete()
    identity.refresh = identity.auth_hash = identity.privileges = identity.admin_session = ''
    identity.secret = uuid.uuid4()
    identity.version += 1
    identity.save()


def revoke_token_sessions(raw):
    if not sso_available():
        return
    with transaction.atomic():
        # First operation is a write, avoiding read-to-write lock upgrades on SQLite.
        BrowserIdentity.objects.filter(refresh=raw).update(version=F('version') + 1)
        for identity in BrowserIdentity.objects.filter(refresh=raw):
            revoke(identity)


def identity_for(request):
    try:
        key, secret = request.COOKIES.get(COOKIE, '').split('.')
        identity = BrowserIdentity.objects.filter(pk=key).first()
        return identity if identity and constant_time_compare(str(identity.secret), secret) else None
    except (ValidationError, ValueError, TypeError):
        return None


def valid_user(identity):
    if not identity or not identity.refresh:
        return None
    try:
        _, user = refresh_user(identity.refresh)
        if (constant_time_compare(identity.auth_hash, user.get_session_auth_hash())
                and identity.privileges == privileges(user)):
            return user
    except ERRORS:
        pass
    # Compare-and-swap: late invalidation cannot revoke a newer account.
    with transaction.atomic():
        if BrowserIdentity.objects.filter(pk=identity.pk, version=identity.version).update(version=F('version') + 1):
            identity.refresh_from_db()
            revoke(identity)
    return None


def browser_user(request):
    if not sso_available():
        return None
    return valid_user(identity_for(request))


def safe_next(value):
    if value in ('/', '/profile/', '/settings/', '/inspector/', '/dashboard/', '/users/', '/security-lab/'):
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
    identity = identity_for(request)
    set_identity_cookie = identity is None or request.method != 'GET'
    if request.method == 'GET':
        if identity is None:
            identity = BrowserIdentity.objects.create()
        user = valid_user(identity)
        identity.refresh_from_db()
        response = JsonResponse({'user': UserSerializer(user).data if user else None,
                                 'version': identity.version})
    else:
        try:
            data = json.loads(request.body or '{}')
            if not isinstance(data, dict) or type(data.get('version')) is not int:
                raise ValueError()
        except (ValueError, TypeError):
            return JsonResponse({'detail': 'Session version required.'}, status=409)
        if identity is None:
            return JsonResponse({'detail': 'Initialize browser session first.'}, status=409)
        with transaction.atomic():
            # UPDATE locks writes on SQLite too. Old tabs cannot undo a newer login.
            changed = BrowserIdentity.objects.filter(pk=identity.pk, version=data['version']).update(version=F('version') + 1)
            if not changed:
                return JsonResponse({'detail': 'Session changed; reload.'}, status=409)
            identity.refresh_from_db()
            if request.method == 'POST':
                try:
                    authenticated = JWTAuthentication().authenticate(request)
                    token, user = refresh_user(data.get('refresh', ''))
                    if not authenticated or user.pk != authenticated[0].pk:
                        raise ValueError()
                    # An exchange is only for explicit login, never for polling.
                    if identity.refresh == str(token):
                        raise ValueError()
                except ERRORS:
                    transaction.set_rollback(True)
                    return JsonResponse({'detail': 'Invalid session or token owner mismatch.'}, status=401)
                revoke(identity)
                logout(request)
                identity.refresh = str(token)
                identity.auth_hash = user.get_session_auth_hash()
                identity.privileges = privileges(user)
                if user.is_active and user.is_staff and user.is_superuser:
                    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                    request.session['browser_identity'] = str(identity.pk)
                    request.session['browser_version'] = identity.version
                    request.session.set_expiry(max(1, int(token['exp'] - token.current_time.timestamp())))
                    request.session.save()
                    identity.admin_session = request.session.session_key
                identity.save()
                response = JsonResponse({'user': UserSerializer(user).data, 'version': identity.version,
                                         'next': safe_next(data.get('next'))})
            else:
                revoke(identity)
                logout(request)
                response = JsonResponse({'detail': 'Signed out.', 'version': identity.version})
    # Rotate the browser credential as well as Django's session key on exchange.
    # Existing GETs never overwrite a newer login cookie when arriving late.
    if set_identity_cookie:
        response.set_cookie(COOKIE, f'{identity.pk}.{identity.secret}', httponly=True,
                            secure=request.is_secure(), samesite='Strict', path='/')
    response['Cache-Control'] = 'no-store'
    return response
