"""Bounded in-process HTTP exercises. No URL fetching or production account writes."""
from html import escape
from secrets import token_urlsafe
from accounts.models import SecurityAudit
from time import perf_counter
from django.core.cache import cache
from django.db.models import Avg, Count
from django.shortcuts import render
from authentication.browser import page_access
from rest_framework import serializers
from rest_framework.exceptions import Throttled
from rest_framework.parsers import JSONParser
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView
from .practice_models import PracticeData, PracticeEvent


def budget(user, scope, limit):
    # Atomic counters in the configured cache. LocMem is single-process local MVP.
    key = f'practice:{scope}:{user.pk}'
    cache.add(key, 0, 60)
    try:
        count = cache.incr(key)
    except ValueError:
        cache.add(key, 1, 60)
        count = 1
    if count > limit:
        raise Throttled(wait=60)


class DataSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=80)
    quantity = serializers.IntegerField(min_value=0, max_value=1000)


class DataView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]

    def get(self, request):
        item = PracticeData.objects.filter(owner=request.user).first()
        return Response({'item': DataSerializer(item).data if item else None,
                         'query': request.query_params.get('format_hint', '')[:80],
                         'header': request.headers.get('X-Lab-Note', '')[:80]})

    def write(self, request, partial=False, create=False):
        item = PracticeData.objects.filter(owner=request.user).first()
        if create and item:
            return Response({'detail': 'Synthetic item already exists; use PUT/PATCH.'}, status=409)
        if not create and not item:
            return Response({'detail': 'Create a synthetic item first.'}, status=404)
        serializer = DataSerializer(data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        if item:
            for key, value in serializer.validated_data.items():
                setattr(item, key, value)
            item.save()
        else:
            item = PracticeData.objects.create(owner=request.user, **serializer.validated_data)
        return Response(DataSerializer(item).data, status=201 if create else 200)

    def post(self, request):
        return self.write(request, create=True)

    def put(self, request):
        return self.write(request)

    def patch(self, request):
        return self.write(request, partial=True)

    def delete(self, request):
        deleted, _ = PracticeData.objects.filter(owner=request.user).delete()
        return Response(status=204 if deleted else 404)


class RateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        budget(request.user, 'rate-target', 5)
        return Response({'detail': 'Synthetic rate-limited response (5/min/user).'})


class StaffProbe(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        return Response({'detail': 'Staff permission accepted; no account data exposed.'})


TARGETS = {'/api/practice/data/': DataView, '/api/practice/rate/': RateView,
           '/api/practice/staff-probe/': StaffProbe}


def invoke(user, target, method, body='', headers=None, query='', auth='current'):
    extra = {}
    headers = headers or {}
    if 'X-Lab-Note' in headers:
        extra['HTTP_X_LAB_NOTE'] = headers['X-Lab-Note']
    if auth == 'invalid':
        extra['HTTP_AUTHORIZATION'] = 'Bearer invalid.jwt.token'
    req = APIRequestFactory().generic(method, target + query, body,
            content_type=headers.get('Content-Type', 'application/json'), **extra)
    if auth == 'current':
        force_authenticate(req, user=user)
    start = perf_counter()
    response = TARGETS[target].as_view()(req)
    response.render()
    return {'status': response.status_code, 'headers': dict(response.items()),
            'body': response.data, 'time_ms': round((perf_counter() - start) * 1000, 2)}


def record(user, kind, method, target, result, expected=None):
    passed = result['status'] == expected if expected is not None else None
    PracticeEvent.objects.create(owner=user, kind=kind, method=method, target=target,
        status_code=result['status'], duration_ms=result['time_ms'], passed=passed)
    # Keep at most 200 personal metadata events; never touch existing application data.
    old = list(PracticeEvent.objects.filter(owner=user).order_by('-id').values_list('id', flat=True)[200:])
    if old:
        PracticeEvent.objects.filter(owner=user, id__in=old).delete()
    if expected is not None:
        result.update(expected=expected, passed=passed)
    return result


class ExecuteSerializer(serializers.Serializer):
    target = serializers.ChoiceField(choices=[*TARGETS, '/api/practice/validate/'])
    method = serializers.ChoiceField(choices=['GET', 'POST', 'PUT', 'PATCH', 'DELETE'])
    body = serializers.CharField(max_length=4096, allow_blank=True, default='', trim_whitespace=False)
    query = serializers.ChoiceField(choices=['', '?format_hint=json', '?format_hint=text'], default='')
    headers = serializers.DictField(child=serializers.CharField(max_length=80), default=dict)
    auth = serializers.ChoiceField(choices=['current', 'none', 'invalid'], default='current')

    def validate_headers(self, value):
        if set(value) - {'Content-Type', 'X-Lab-Note'}:
            raise serializers.ValidationError('Only Content-Type and X-Lab-Note are allowed; no credentials.')
        if any('\r' in v or '\n' in v for v in value.values()):
            raise serializers.ValidationError('Header line breaks are forbidden.')
        return value


class ExecuteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        budget(request.user, 'execute', 30)
        serializer = ExecuteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        args = serializer.validated_data
        result = invoke(request.user, **args)
        return Response(record(request.user, 'playground', args['method'], args['target'], result))


class SuiteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        kind = request.data.get('kind') if isinstance(request.data, dict) else None
        if kind not in {'fuzzing', 'security', 'rate'} or set(request.data) != {'kind'}:
            return Response({'detail': 'Choose fuzzing, security or rate; targets/cases are fixed.'}, status=400)
        budget(request.user, 'suite', 3)
        target = '/api/practice/data/'
        if kind == 'fuzzing':
            # All invalid: verify parsing/validation without changing even synthetic state.
            cases = [('Malformed JSON', 'POST', '{broken', {}, 'current', 400),
                     ('Missing required name', 'PUT', '{"quantity":1}', {}, 'current', 400),
                     ('Wrong type', 'PUT', '{"name":"demo","quantity":[]}', {}, 'current', 400),
                     ('Negative boundary', 'PUT', '{"name":"demo","quantity":-1}', {}, 'current', 400),
                     ('Upper boundary', 'PUT', '{"name":"demo","quantity":1001}', {}, 'current', 400),
                     ('Unsupported media', 'PUT', 'demo', {'Content-Type': 'text/plain'}, 'current', 415)]
            # Use a validation-only view so fuzzing never modifies the personal item.
            target = '/api/practice/validate/'
        elif kind == 'security':
            cases = [('Missing credentials', 'GET', '', {}, 'none', 401),
                     ('Invalid JWT', 'GET', '', {}, 'invalid', 401),
                     ('Current identity', 'GET', '', {}, 'current', 200)]
        else:
            target = '/api/practice/rate/'
            consumed = cache.get(f'practice:rate-target:{request.user.pk}', 0)
            cases = [(f'Bounded request {i+1}', 'GET', '', {}, 'current',
                      429 if consumed + i >= 5 else 200) for i in range(8)]
        results = []
        for label, method, body, headers, auth, expected in cases:
            result = invoke(request.user, target, method, body, headers, auth=auth)
            result = record(request.user, kind, method, target, result, expected)
            result['case'] = label
            results.append(result)
        if kind == 'security':
            result = invoke(request.user, '/api/practice/staff-probe/', 'GET')
            results.append(dict(record(request.user, kind, 'GET', '/api/practice/staff-probe/',
                result, 200 if request.user.is_staff else 403), case='Backend staff permission'))
        return Response({'kind': kind, 'count': len(results), 'results': results,
                         'passed': all(r['passed'] for r in results)})


class ValidationView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]

    def put(self, request):
        serializer = DataSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data)

    post = put


TARGETS['/api/practice/validate/'] = ValidationView


class HistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        fields = ['id', 'created_at', 'kind', 'method', 'target', 'status_code', 'duration_ms', 'passed']
        return Response(list(PracticeEvent.objects.filter(owner=request.user).order_by('-id').values(*fields)[:200]))


class PracticeMonitoringView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        events = PracticeEvent.objects.all()
        return Response({'count': events.count(),
            'average_ms': events.aggregate(value=Avg('duration_ms'))['value'] or 0,
            'by_kind': list(events.values('kind', 'passed').annotate(count=Count('id'))),
            'by_method': list(events.values('method').annotate(count=Count('id'))),
            'by_status': list(events.values('status_code').annotate(count=Count('id'))),
            # Audited application actions, separately from synthetic target HTTP statuses.
            'security_events': list(SecurityAudit.objects.values('action').annotate(count=Count('id')).order_by('action')),
            'simulated_security_statuses': list(events.filter(kind__in=['security', 'rate']).values('kind', 'status_code').annotate(count=Count('id'))),
            'security_note': 'security_events là hành động audit thực tế; by_status chỉ là mã HTTP, không suy diễn tấn công. simulated_security_statuses là kiểm thử chủ động.',
            'recent': list(events.order_by('-id').values('created_at', 'kind', 'method', 'target', 'status_code', 'duration_ms', 'passed')[:100])})


def xss_demo(mode, stored=False):
    # All executable markup is fixed here. No request text or credential enters either frame.
    nonce = token_urlsafe(24)
    payload = '<b>DEMO</b><script nonce="' + nonce + '">document.body.dataset.demo="xss"</script>'
    def document(protected):
        csp = "default-src 'none'; script-src 'nonce-" + nonce + "'; connect-src 'none'; form-action 'none'; base-uri 'none'"
        report = ('<script nonce="' + nonce + '">parent.postMessage({lab:"xss-demo", challenge:"' + nonce
                  + '", executed:document.body.dataset.demo==="xss"},"*")</script>')
        return '<!doctype html><meta http-equiv="Content-Security-Policy" content="' + escape(csp, quote=True) + '"><body>' + (escape(payload) if protected else payload) + report
    return {'mode': mode, 'stored_marker': stored, 'payload': payload, 'escaped': escape(payload),
            'challenge': nonce, 'before_document': document(False), 'after_document': document(True),
            'expected': {'before_executed': True, 'after_executed': False},
            'detail': 'HTML cố định trong iframe opaque origin; chỉ script nonce, cấm mạng/form/navigation. Không có dữ liệu thật.'}


class XSSView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        mode = request.data.get('mode') if isinstance(request.data, dict) else None
        if mode not in {'stored', 'reflected'}:
            return Response({'detail': 'Choose stored or reflected.'}, status=400)
        budget(request.user, 'xss', 20)
        if mode == 'stored':
            request.session['practice_xss_owner'] = request.user.pk
        record(request.user, 'security', 'POST', '/api/practice/xss/', {'status': 200, 'time_ms': 0}, 200)
        return Response(xss_demo(mode, mode == 'stored'))

    def get(self, request):
        stored = request.session.get('practice_xss_owner') == request.user.pk
        return Response(xss_demo('stored', True) if stored else {'stored_marker': False, 'payload': None})


@page_access(staff=False)
def practice_page(request):
    return render(request, 'webui/practice.html', {'active_nav': 'practice'})
