"""Explicit Authorization wins; browser requests enforce Django CSRF validation."""
from rest_framework.authentication import BaseAuthentication, SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from .browser import browser_user


class BrowserOrJWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        if 'HTTP_AUTHORIZATION' in request.META:
            result = JWTAuthentication().authenticate(request)
            if result is None:
                raise AuthenticationFailed('Invalid Authorization header.')
            return result
        user = browser_user(request)
        # Anonymous unsafe cookie-bearing requests (including registration) also
        # require CSRF; authenticated requests always do.
        if user or request.COOKIES:
            SessionAuthentication().enforce_csrf(request)
        return (user, None) if user else None

    def authenticate_header(self, request):
        return 'Bearer'
