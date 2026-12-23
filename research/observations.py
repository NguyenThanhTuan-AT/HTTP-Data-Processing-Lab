"""Non-privileged HTTP observations, isolated from community authentication."""
import hashlib
import secrets

from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods

BASE = '/api/research/xss/observations/'
COOKIE_PATH = BASE + 'cookies/'
SESSION_PATH = BASE + 'session/'
COOKIE_NAMES = ('lab_observation_visible', 'lab_observation_httponly')
SESSION_NAME = 'lab_observation_session'
AGE = 300
SHORT_SESSION_AGE = 3


def cookie_attributes(response, names):
    return {name: {key: response.cookies[name][key] for key in
                   ('path', 'secure', 'httponly', 'samesite', 'max-age')}
            for name in names if name in response.cookies}


def set_test_cookie(response, name, value, path, httponly):
    response.set_cookie(name, value, max_age=AGE, path=path, secure=True,
                        httponly=httponly, samesite='Strict')


@require_http_methods(['GET', 'POST', 'DELETE'])
def cookies(request):
    # LocalOnly verifies the origin and custom header on writes. These cookies
    # are non-authenticating, and have a path outside the real session scope.
    response = JsonResponse({'received': {name: name in request.COOKIES for name in COOKIE_NAMES}})
    if request.method == 'GET':
        return response
    for index, name in enumerate(COOKIE_NAMES):
        if request.method == 'POST':
            set_test_cookie(response, name, 'synthetic', COOKIE_PATH, bool(index))
        else:
            response.delete_cookie(name, path=COOKIE_PATH, samesite='Strict')
    response.content = JsonResponse({'configured_set_cookie': cookie_attributes(response, COOKIE_NAMES),
                                     'action': 'set' if request.method == 'POST' else 'delete'}).content
    return response


@require_http_methods(['GET'])
def cookie_page(request):
    # Trusted fixed page: no untrusted markup, no authentication cookies in scope.
    return HttpResponse('<!doctype html><meta charset="utf-8"><title>Cookie observation</title>'
                        '<p id="observation-result">Chưa quan sát.</p>'
                        '<script src="/assets/observation-cookie.js" defer></script>')


def session_key(value):
    if not isinstance(value, str) or len(value) != 43:
        return None
    return 'lab-observation:' + hashlib.sha256(value.encode('utf-8')).hexdigest()


@require_http_methods(['GET', 'POST', 'DELETE'])
def session(request):
    lifetime = request.GET.get('lifetime', 'normal')
    if request.method == 'POST' and lifetime not in ('normal', 'short'):
        return JsonResponse({'detail': 'Invalid observation lifetime'}, status=400)
    key = session_key(request.COOKIES.get(SESSION_NAME))
    active = bool(key and cache.get(key))
    if request.method == 'GET':
        return JsonResponse({'active': active, 'cookie_present': SESSION_NAME in request.COOKIES, 'scope': 'observation-only'})
    if key:
        cache.delete(key)
    if request.method == 'DELETE':
        response = JsonResponse({'active': False, 'scope': 'observation-only'})
        response.delete_cookie(SESSION_NAME, path=SESSION_PATH, samesite='Strict')
        return response
    token = secrets.token_urlsafe(32)
    age = SHORT_SESSION_AGE if lifetime == 'short' else AGE
    cache.set(session_key(token), True, age)
    # In the short experiment the cookie deliberately outlives the server entry.
    # This demonstrates expiration of the server-side session, not cookie removal.
    response = JsonResponse({'active': True, 'scope': 'observation-only', 'expires_in': age, 'cookie_max_age': AGE}, status=201)
    set_test_cookie(response, SESSION_NAME, token, SESSION_PATH, True)
    return response


@require_http_methods(['GET'])
def session_permission(request, operation):
    # Read-only authorization checks for synthetic read/edit/moderator permissions.
    # An edit permission check never reads or alters application resources.
    key = session_key(request.COOKIES.get(SESSION_NAME))
    if not key or not cache.get(key):
        return JsonResponse({'detail': 'No active observation session'}, status=401)
    if operation == 'moderator':
        return JsonResponse({'detail': 'Observation session has no moderator permission'}, status=403)
    if operation not in ('read', 'edit'):
        return JsonResponse({'detail': 'Unknown observation'}, status=404)
    return JsonResponse({'allowed': True, 'scope': 'observation-only'})
