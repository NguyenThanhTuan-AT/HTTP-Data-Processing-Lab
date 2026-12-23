"""Trusted comment and session endpoints; never render user content as HTML."""
import json
import uuid

from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from .models import CommunityComment, IntegrityComment, CookieObservation
from .community_xss import FIXTURE_SOURCE, SAMPLE_CATALOG, sample_kind, integrity_text

ROLES = {'attacker_demo': 'member', 'victim_demo': 'member', 'admin_demo': 'moderator'}
DISPLAY_NAMES = {'attacker_demo': 'Người dùng 01', 'victim_demo': 'Người dùng 02', 'admin_demo': 'Quản trị viên'}
COOKIE_PATH = '/api/research/xss/community/cookies/'


def identity(request):
    user = request.user
    return user.username if user.is_authenticated and user.username in ROLES else None


def error(message, status):
    response = JsonResponse({'detail': message}, status=status)
    if status == 401:
        response['WWW-Authenticate'] = 'Session realm="lab-community"'
    return response


def body(request):
    if request.content_type != 'application/json':
        return None
    try:
        value = json.loads(request.body)
        return value if isinstance(value, dict) else None
    except (ValueError, UnicodeError):
        return None


def profile(request):
    name = identity(request)
    return {'username': name or 'Guest', 'display_name': DISPLAY_NAMES.get(name, 'Guest'),
            'role': ROLES.get(name, 'guest'), 'authenticated': bool(name)}


@require_http_methods(['GET', 'POST'])
@ensure_csrf_cookie
@csrf_protect
def session(request):
    if request.method == 'POST':
        data = body(request)
        if not data or set(data) != {'username', 'password'} or not all(isinstance(v, str) for v in data.values()):
            return error('Thông tin đăng nhập không hợp lệ.', 400)
        if len(data['password']) > 256 or data['username'] not in ROLES:
            return error('Không xác thực được tài khoản.', 401)
        user = authenticate(request, username=data['username'], password=data['password'])
        if user is None:
            return error('Không xác thực được tài khoản.', 401)
        login(request, user)
    return JsonResponse({**profile(request), 'csrf_token': get_token(request)})


@require_http_methods(['POST'])
@csrf_protect
def sign_out(request):
    logout(request)
    return JsonResponse(profile(request))


def row(comment):
    kind = sample_kind(comment.source)
    return {'id': comment.pk, 'author': comment.author.username,
            'author_display': DISPLAY_NAMES.get(comment.author.username, comment.author.username), 'source': comment.source, 'observation_fixture': kind in ('legacy-dom', 'fixture', 'integrity', 'fixture-v1', 'fixture-v2', 'integrity-v1', 'integrity-v2'), 'sample_kind': kind, 'integrity_text': integrity_text(comment.source) if kind == 'integrity' else None,
            'created_at': comment.created_at.isoformat(), 'updated_at': comment.updated_at.isoformat()}


def integrity_row(obj):
    if obj is None or not obj.run:
        return None
    return {'id': obj.pk, 'author': obj.owner.username,
            'author_display': DISPLAY_NAMES.get(obj.owner.username, obj.owner.username),
            'source': obj.source, 'original_source': obj.original_source, 'source_comment_id': obj.source_comment_id,
            'sample_comment_id': obj.sample_comment_id, 'replacement': obj.replacement, 'run': obj.run,
            'armed': obj.armed, 'scope': 'integrity-test-only'}


@require_http_methods(['GET', 'POST', 'PATCH'])
@csrf_protect
@transaction.atomic
def integrity_target(request):
    if not identity(request):
        return error('Cần đăng nhập để sử dụng bản ghi kiểm thử riêng.', 401)
    target = IntegrityComment.objects.select_related('owner').filter(owner=request.user).first()
    if request.method == 'GET':
        return JsonResponse({'target': integrity_row(target)})
    data = body(request)
    if request.method == 'POST':
        if not data or set(data) != {'sample_id'} or type(data['sample_id']) is not int or not 0 < data['sample_id'] <= 2**53-1:
            return error('Cần ID mẫu kiểm thử đã chọn.', 400)
        sample = CommunityComment.objects.filter(pk=data['sample_id']).first()
        if sample is None:
            return error('Mẫu không tồn tại.', 404)
        replacement = integrity_text(sample.source)
        if sample.author_id == request.user.pk or replacement is None:
            return error('Cần mẫu 3 hợp lệ từ người dùng khác.', 403)
        # Select only the reader's latest ordinary comment; do not accept a target ID.
        original = next((c for c in CommunityComment.objects.filter(author=request.user).order_by('-id') if sample_kind(c.source) is None), None)
        if original is None:
            return error('Hãy đăng một bình luận thường trước khi đọc mẫu 3.', 409)
        if original.source == replacement:
            return error('Chọn nội dung thay thế khác nội dung bình luận thường gần nhất.', 409)
        target, created = IntegrityComment.objects.update_or_create(owner=request.user, defaults={
            'source': original.source, 'original_source': original.source, 'source_comment_id': original.pk,
            'sample_comment_id': sample.pk, 'replacement': replacement, 'run': uuid.uuid4().hex, 'armed': True})
        return JsonResponse({'target': integrity_row(target)}, status=201 if created else 200)
    if not data or set(data) != {'run', 'confirm'} or data['confirm'] is not True or not isinstance(data['run'], str):
        return error('Cần xác nhận lượt kiểm thử.', 400)
    if target is None or not target.armed or not target.run or data['run'] != target.run or target.source != target.original_source:
        return error('Lượt kiểm thử không còn sẵn sàng.', 409)
    # Fixed operation on the synthetic copy; recheck both original and stored sample.
    if not CommunityComment.objects.filter(pk=target.source_comment_id, author=request.user, source=target.original_source).exists():
        return error('Bình luận gốc đã thay đổi hoặc bị xóa.', 409)
    sample = CommunityComment.objects.filter(pk=target.sample_comment_id).exclude(author=request.user).first()
    if sample is None or integrity_text(sample.source) != target.replacement:
        return error('Mẫu không còn khớp với lượt kiểm thử.', 409)
    changed = IntegrityComment.objects.filter(pk=target.pk, owner=request.user, run=target.run, armed=True, source=target.original_source).update(source=target.replacement, armed=False, updated_at=timezone.now())
    if changed != 1:
        return error('Lượt kiểm thử không còn sẵn sàng.', 409)
    target.refresh_from_db()
    return JsonResponse({'target': integrity_row(target)})


@require_http_methods(['GET', 'POST'])
@csrf_protect
@transaction.atomic
def cookie_events(request):
    # Only demo identities; never accept cookie values, credentials, or reader IDs.
    if not identity(request):
        return error('Cần đăng nhập.', 401)
    if request.method == 'GET':
        events = CookieObservation.objects.filter(sample__author=request.user).select_related('sample', 'reader').order_by('-updated_at')[:100]
        return JsonResponse({'scope': 'synthetic-diagnostic-only', 'events': [
            {'sample_id': e.sample_id, 'reader_display': DISPLAY_NAMES.get(e.reader.username, 'Lab'),
             'http_visible': e.http_visible, 'http_httponly': e.http_httponly,
             'js_visible': e.js_visible, 'js_httponly': e.js_httponly,
             'time': e.updated_at.isoformat(), 'evidence': 'reader-reported'}
            for e in events if sample_kind(e.sample.source) == 'cookie']})
    data = body(request)
    flags = ('http_visible', 'http_httponly', 'js_visible', 'js_httponly')
    if not data or set(data) != {'sample_id', *flags} or type(data['sample_id']) is not int or not 0 < data['sample_id'] < 2**53 or any(type(data[k]) is not bool for k in flags):
        return error('Chỉ nhận ID mẫu và bốn kết quả boolean.', 400)
    sample = CommunityComment.objects.filter(pk=data['sample_id']).first()
    if not sample:
        return error('Không tìm thấy mẫu.', 404)
    if sample.author_id == request.user.pk or sample_kind(sample.source) != 'cookie':
        return error('Chỉ ghi nhận mẫu Cookie của người dùng khác.', 403)
    _, created = CookieObservation.objects.update_or_create(sample=sample, reader=request.user,
        defaults={k: data[k] for k in flags})
    return JsonResponse({'recorded': True, 'scope': 'synthetic-diagnostic-only'}, status=201 if created else 200)


def validated_source(request):
    data = body(request)
    if not data or set(data) != {'source'} or not isinstance(data['source'], str):
        return None
    source = data['source']
    try:
        return source if source.strip() and len(source.encode('utf-8')) <= 8000 else None
    except UnicodeError:
        return None


def may_mutate(request, comment, method):
    name = identity(request)
    return bool(name and (comment.author_id == request.user.pk or
                         (method == 'DELETE' and ROLES[name] == 'moderator')))


@require_http_methods(['POST'])
@csrf_protect
def permission_probe(request, pk):
    """Explicit read-only authorization/CSRF control; never mutates a comment."""
    data = body(request)
    if not data or set(data) != {'method'} or data['method'] not in ('PUT', 'PATCH', 'DELETE'):
        return error('Phương thức kiểm tra không hợp lệ.', 400)
    if not identity(request):
        return error('Cần đăng nhập.', 401)
    comment = CommunityComment.objects.filter(pk=pk).first()
    if comment is None:
        return error('Không tìm thấy bình luận.', 404)
    if not may_mutate(request, comment, data['method']):
        return error('Không đủ quyền.', 403)
    return JsonResponse({'allowed': True, 'method': data['method'], 'read_only': True})


@require_http_methods(['GET', 'POST', 'PUT', 'PATCH', 'DELETE'])
@csrf_protect
@transaction.atomic
def comments(request, pk=None):
    if request.method == 'GET':
        if pk is None:
            return JsonResponse({'product': {'id': 1, 'name': 'Sản phẩm thực nghiệm HTTP'},
                                 'fixture': FIXTURE_SOURCE, 'samples': SAMPLE_CATALOG,
                                 'comments': [row(c) for c in CommunityComment.objects.select_related('author').order_by('id')]})
        existing = CommunityComment.objects.select_related('author').filter(pk=pk).first()
        return JsonResponse(row(existing)) if existing else error('Không tìm thấy bình luận.', 404)
    name = identity(request)
    if not name:
        return error('Cần đăng nhập.', 401)
    if request.method == 'POST':
        if pk is not None:
            return error('POST chỉ áp dụng cho danh sách.', 405)
        source = validated_source(request)
        if source is None:
            return error('Nội dung không hợp lệ (tối đa 8000 byte UTF-8).', 400)
        if CommunityComment.objects.count() >= 500:
            return error('Đã đạt giới hạn bình luận.', 409)
        return JsonResponse(row(CommunityComment.objects.create(author=request.user, source=source)), status=201)
    if pk is None:
        return error('Cần ID bình luận.', 400)
    existing = CommunityComment.objects.select_related('author').filter(pk=pk).first()
    if existing is None:
        return error('Không tìm thấy bình luận.', 404)
    if not may_mutate(request, existing, request.method):
        return error('Không đủ quyền.', 403)
    if request.method == 'DELETE':
        existing.delete()
        return JsonResponse({'deleted': pk})
    source = validated_source(request)
    if source is None:
        return error('Nội dung không hợp lệ.', 400)
    if existing.source != source:
        CookieObservation.objects.filter(sample=existing).delete()
    existing.source = source
    existing.save(update_fields=['source', 'updated_at'])
    return JsonResponse(row(existing))


@require_http_methods(['GET', 'POST', 'DELETE'])
@csrf_protect
def test_cookies(request):
    """Only two fixed, non-authenticating cookies; never echo cookie values."""
    names = ('lab_test_visible', 'lab_test_httponly')
    if request.method == 'GET':
        return JsonResponse({'received': {name: name in request.COOKIES for name in names},
                             'observation': 'HTTP request presence only'})
    response = JsonResponse({'configured': {'path': COOKIE_PATH, 'domain': 'host-only',
                             'secure': True, 'samesite': 'Strict', 'max_age': 300,
                             'cookies': {names[0]: {'httponly': False}, names[1]: {'httponly': True}}},
                             'action': 'set' if request.method == 'POST' else 'delete'})
    for index, name in enumerate(names):
        if request.method == 'DELETE':
            response.delete_cookie(name, path=COOKIE_PATH, samesite='Strict')
        else:
            response.set_cookie(name, 'test-only', path=COOKIE_PATH, max_age=300,
                                secure=True, httponly=bool(index), samesite='Strict')
    return response
