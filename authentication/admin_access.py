from django.contrib.admin import AdminSite
from django.contrib.auth import logout
from django.http import HttpResponse, HttpResponseForbidden, HttpResponseNotAllowed
from django.shortcuts import redirect
from django.db import transaction
from django.db.models import F
from .browser import identity_for, valid_user, revoke, login_redirect, sso_available, transport_allowed
from .models import BrowserIdentity


def has_permission(self, request):
    return bool(getattr(request, 'browser_admin_valid', False)
                and request.user.is_active and request.user.is_staff and request.user.is_superuser)


def app_login(self, request, extra_context=None):
    if request.method != 'GET':
        return HttpResponseNotAllowed(['GET'])
    if self.has_permission(request):
        return redirect('/admin/')
    return login_redirect('/admin/')


def app_logout(self, request, extra_context=None):
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])
    identity = identity_for(request)
    if identity:
        with transaction.atomic():
            if BrowserIdentity.objects.filter(pk=identity.pk, version=identity.version).update(version=F('version') + 1):
                original_secret = identity.secret
                identity.refresh_from_db()
                if identity.secret != original_secret:
                    identity = None
                revoke(identity)
    logout(request)
    return redirect('/login/')


AdminSite.has_permission = has_permission
AdminSite.login = app_login
AdminSite.logout = app_logout


class BrowserAdminMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith('/admin/'):
            return self.get_response(request)
        if not sso_available():
            response = HttpResponse('SSO chưa sẵn sàng: cần áp dụng migration authentication.', status=503)
            response['Cache-Control'] = 'no-store'
            return response
        identity = identity_for(request)
        # Serialize admin actions with switch/logout. A request already in flight
        # completes before the newer identity is installed, never after it.
        with transaction.atomic():
            if identity:
                BrowserIdentity.objects.filter(pk=identity.pk).update(version=F('version'))
                original_secret = identity.secret
                identity.refresh_from_db()
                if identity.secret != original_secret:
                    identity = None
            return self.dispatch(request, identity)

    def dispatch(self, request, identity):
        user = valid_user(identity) if transport_allowed(request) else None
        request.browser_admin_valid = bool(
            user and user.is_staff and user.is_superuser
            and request.user.is_authenticated and request.user.pk == user.pk
            and identity.admin_session == request.session.session_key
            and request.session.get('browser_identity') == str(identity.pk)
            and request.session.get('browser_version') == identity.version)
        if not request.browser_admin_valid:
            logout(request)
            response = (HttpResponseForbidden('Không có quyền truy cập quản trị. Đăng nhập lại ứng dụng nếu phiên đã thay đổi.')
                            if user else login_redirect(
                                request.GET.get('next', '/admin/')
                                if request.path == '/admin/login/' else request.path))
        elif 'HTTP_AUTHORIZATION' in request.META:
            response = HttpResponseForbidden('Admin không chấp nhận Bearer token.')
        else:
            response = self.get_response(request)
            if request.method == 'POST' and request.path == '/admin/password_change/' and response.status_code == 302:
                from accounts.policy import audit
                audit(user, user, 'admin.self_password')
        response['Cache-Control'] = 'no-store'
        return response


class SecureBrowserCookiesMiddleware:
    """Outside SessionMiddleware, so cookies added on its return are covered."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.path.startswith(('/api/', '/lab/')):
            response['Cache-Control'] = 'no-store'
        if request.is_secure():
            for name in ('sessionid', 'csrftoken', 'http_lab_browser'):
                if name in response.cookies:
                    response.cookies[name]['secure'] = True
        return response
