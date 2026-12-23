# Xử lý nghiệp vụ
import base64
import binascii
import csv
import gzip
import hashlib
import io
import json
import math
import re
import time
from html import escape
from secrets import token_urlsafe
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from rest_framework import serializers
from rest_framework.parsers import JSONParser
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Event, Item, StoredDemo
from .visibility import community_visible


def home(request):
    return render(request, 'research.html', {'show_community_xss': community_visible()})


class ValidateHeaders(APIView):
    """Receive the editor's raw text when it cannot represent HTTP headers.

    This is a real validation response, not a simulated response from Items.
    Never forward invalid header names/values or make outbound requests.
    """
    parser_classes = [JSONParser]

    def post(self, request):
        raw = request.data.get('headers_raw') if isinstance(request.data, dict) else None
        error = None
        if not isinstance(raw, str):
            error = 'headers_raw phải là chuỗi chứa nguyên văn ô Headers.'
        else:
            try:
                headers = json.loads(raw) if raw.strip() else {}
            except ValueError:
                error = 'Headers sai cú pháp JSON. Kiểm tra dấu nháy kép, dấu hai chấm, dấu phẩy và cặp ngoặc {}.'
            else:
                if not isinstance(headers, dict):
                    error = 'Headers phải là JSON object.'
                else:
                    seen = set()
                    for key, value in headers.items():
                        lower = key.lower()
                        if lower not in ('content-type', 'authorization', 'x-lab-note', 'if-none-match', 'prefer'):
                            error = 'Tên header không được hỗ trợ trong Lab. Chỉ dùng Content-Type, Authorization, X-Lab-Note, If-None-Match, Prefer.'
                        elif lower in seen:
                            error = 'Header bị lặp với cách viết hoa/thường khác nhau.'
                        elif not isinstance(value, str):
                            error = 'Giá trị header phải là chuỗi trong dấu nháy kép.'
                        elif re.search(r'[\x00-\x1f\x7f]', value):
                            error = 'Giá trị header không được chứa ký tự điều khiển hoặc xuống dòng.'
                        elif any(ord(char) > 255 for char in value):
                            error = 'Giá trị header chứa ký tự trình duyệt không thể gửi dưới dạng HTTP header.'
                        seen.add(lower)
                        if error:
                            break
        if error:
            return Response({'stage': 'headers', 'detail': error,
                             'note': 'Server đã nhận nguyên văn ô Headers để kiểm tra. Đây là lỗi đầu vào Headers của Lab; API đích chưa được thực hiện.'}, status=400)
        return Response({'stage': 'headers', 'valid': True})


class ItemSerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=80, allow_blank=False, trim_whitespace=False)
    quantity = serializers.IntegerField(min_value=0, max_value=1000)

    class Meta:
        model = Item
        fields = ['id', 'name', 'quantity']
        read_only_fields = ['id']

    def validate_name(self, value):
        if not value.strip():
            raise serializers.ValidationError('Tên bản ghi không được để trống.')
        if any(ord(ch) < 32 or 0xD800 <= ord(ch) <= 0xDFFF for ch in value):
            raise serializers.ValidationError('Tên bản ghi không được chứa ký tự điều khiển hoặc mã Unicode không hợp lệ.')
        return value

    def to_internal_value(self, data):
        if isinstance(data, dict) and set(data) - {'name', 'quantity'}:
            raise serializers.ValidationError({'non_field_errors': ['Unknown field.']})
        return super().to_internal_value(data)


class Items(APIView):
    parser_classes = [JSONParser]

    @property
    def allowed_methods(self):
        return ['GET', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS'] if self.kwargs.get('pk') is not None else ['GET', 'POST', 'HEAD', 'OPTIONS']

    def get(self, request, pk=None):
        if pk is not None:
            item = Item.objects.filter(pk=pk).first()
            return Response(ItemSerializer(item).data if item else {'detail': 'Not found.'}, status=200 if item else 404)
        items = Item.objects.order_by('id')
        q = request.query_params.get('q', '')
        if len(q) > 80:
            return Response({'detail': 'q tối đa 80 ký tự.'}, status=400)
        if q:
            items = items.filter(name__icontains=q)
        minimum = request.query_params.get('min_quantity')
        if minimum is not None:
            try:
                minimum = int(minimum)
                if not 0 <= minimum <= 1000:
                    raise ValueError()
            except ValueError:
                return Response({'detail': 'min_quantity phải từ 0 đến 1000.'}, status=400)
            items = items.filter(quantity__gte=minimum)
        return Response({'items': ItemSerializer(items, many=True).data, 'query': {'q': q, 'min_quantity': minimum},
                         'note': request.headers.get('X-Lab-Note', '')[:80]})

    def post(self, request, pk=None):
        if pk is not None:
            return Response({'detail': 'Phương thức không được hỗ trợ tại đường dẫn này.'}, status=405)
        payload = request.data
        serializer = ItemSerializer(data=payload)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            if Item.objects.count() >= 200:
                return Response({'detail': 'Tối đa 200 bản ghi giả; xóa bản ghi cũ trước.'}, status=409)
            serializer.save()
        return Response(serializer.data, status=201)

    def update(self, request, pk, partial):
        item = Item.objects.filter(pk=pk).first()
        if not item:
            return Response({'detail': 'Not found.'}, status=404)
        serializer = ItemSerializer(item, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def put(self, request, pk=None):
        return self.update(request, pk, False) if pk is not None else Response({'detail': 'PUT cần ID trong đường dẫn.'}, status=405)

    def patch(self, request, pk=None):
        return self.update(request, pk, True) if pk is not None else Response({'detail': 'PATCH cần ID trong đường dẫn.'}, status=405)

    def delete(self, request, pk=None):
        if pk is None:
            return Response({'detail': 'Chỉ xóa theo id.'}, status=405)
        count, _ = Item.objects.filter(pk=pk).delete()
        if not count:
            return Response({'detail': 'Not found.'}, status=404)
        prefer = request.headers.get('Prefer', '').lower()
        if request.query_params.get('no_content') in ('1', 'true') or 'return=minimal' in prefer:
            return Response(status=204)
        return Response({'message': 'Đã xóa bản ghi thành công.', 'id': pk}, status=200)


def _negotiate_encoding(accept_encoding):
    """Select gzip via RFC 9110 Accept-Encoding negotiation unless q=0 disables it."""
    for item in (accept_encoding or '').split(','):
        parts = [p.strip().lower() for p in item.split(';') if p.strip()]
        if not parts or parts[0] not in ('gzip', 'x-gzip'):
            continue
        q_val = 1.0
        for param in parts[1:]:
            if param.startswith('q='):
                try:
                    q_val = float(param[2:])
                except ValueError:
                    q_val = 0.0
        if q_val > 0:
            return 'gzip'
    return 'identity'


class Dataset(APIView):
    def get(self, request):
        representation = request.query_params.get('representation', 'json')
        raw_encoding = request.query_params.get('encoding')
        if raw_encoding in (None, '', 'auto'):
            encoding = _negotiate_encoding(request.headers.get('Accept-Encoding', ''))
        else:
            encoding = raw_encoding
        if representation not in ('json', 'csv') or encoding not in ('identity', 'gzip'):
            return Response({'detail': 'representation=json|csv; encoding=identity|gzip|auto'}, status=400)
        try:
            count = int(request.query_params.get('count', '100'))
            quantity = int(request.query_params.get('quantity', '3'))
            name = request.query_params.get('name', 'Dữ liệu giả HTTP')
            if not 1 <= count <= 500 or not 0 <= quantity <= 1000 or not 1 <= len(name.strip()) <= 80:
                raise ValueError()
        except ValueError:
            return Response({'detail': 'count: 1–500; quantity: 0–1000; name: 1–80 ký tự.'}, status=400)
        dataset = [{'id': i, 'name': f'{name} {i:03d}', 'quantity': quantity} for i in range(1, count + 1)]
        if representation == 'json':
            raw = json.dumps(dataset, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
            content_type = 'application/json; charset=utf-8'
        else:
            stream = io.StringIO(newline='')
            writer = csv.DictWriter(stream, fieldnames=['id', 'name', 'quantity'])
            writer.writeheader()
            writer.writerows(dataset)
            raw = stream.getvalue().encode('utf-8')
            content_type = 'text/csv; charset=utf-8'
        body = gzip.compress(raw, mtime=0) if encoding == 'gzip' else raw
        etag = f'"{hashlib.sha256(f"{representation}:{encoding}:".encode("utf-8") + body).hexdigest()[:16]}"'
        inm = request.headers.get('If-None-Match', '').strip()
        etag_matched = inm == '*' or any(
            tag.strip().removeprefix('W/') == etag
            for tag in inm.split(',')
            if tag.strip()
        )
        if etag_matched:
            response = HttpResponse(status=304)
            response['ETag'] = etag
            response['Cache-Control'] = 'no-cache'
            response['Vary'] = 'Accept-Encoding'
            response['X-Lab-Uncompressed-Bytes'] = str(len(raw))
            response['X-Lab-Encoded-Bytes'] = '0'
            response['X-Lab-Dataset-Rows'] = str(count)
            response['X-Lab-Cache-Status'] = 'HIT-304'
            return response
        response = HttpResponse(body, content_type=content_type)
        response['Content-Length'] = str(len(body))
        response['ETag'] = etag
        response['Cache-Control'] = 'no-cache'
        response['X-Lab-Uncompressed-Bytes'] = str(len(raw))
        response['X-Lab-Encoded-Bytes'] = str(len(body))
        response['X-Lab-Dataset-Rows'] = str(count)
        response['X-Lab-Cache-Status'] = 'MISS-200'
        response['Vary'] = 'Accept-Encoding'
        if encoding == 'gzip':
            response['Content-Encoding'] = 'gzip'
        return response


class Identity:
    def __init__(self, name, scheme='Bearer', decoded=''):
        self.name = name
        self.scheme = scheme
        self.decoded = decoded
        self.is_authenticated = True


class TestAuthentication:
    def authenticate(self, request):
        header = request.headers.get('Authorization', '').strip()
        if not header:
            return None
        # Public test identities, deliberately contain no real account credentials.
        bearer_identities = {'Bearer lab-reader': 'reader', 'Bearer lab-writer': 'writer'}
        if header in bearer_identities:
            return Identity(bearer_identities[header], 'Bearer'), None
        if header.startswith('Basic '):
            token = header[6:].strip()
            try:
                decoded = base64.b64decode(token, validate=True).decode('utf-8')
            except (binascii.Error, ValueError, UnicodeDecodeError):
                from rest_framework.exceptions import AuthenticationFailed
                raise AuthenticationFailed('Invalid synthetic Basic Auth encoding.')
            basic_identities = {'lab-reader:demo': 'reader', 'lab-writer:demo': 'writer'}
            if decoded in basic_identities:
                return Identity(basic_identities[decoded], 'Basic', decoded), None
        from rest_framework.exceptions import AuthenticationFailed
        raise AuthenticationFailed('Invalid synthetic identity.')

    def authenticate_header(self, request):
        return 'Bearer realm="synthetic-local-lab", Basic realm="synthetic-local-lab"'


class Probe(APIView):
    authentication_classes = [TestAuthentication]

    def get(self, request):
        if request.user is None:
            return Response({'detail': 'Synthetic identity required.'}, status=401,
                            headers={'WWW-Authenticate': 'Bearer realm="synthetic-local-lab", Basic realm="synthetic-local-lab"'})
        if request.user.name != 'writer':
            payload = {'detail': 'Writer test identity required.', 'scheme': request.user.scheme}
            if request.user.scheme == 'Basic':
                payload['decoded_basic'] = request.user.decoded
                payload['security_note'] = 'Base64 chỉ là mã hóa biểu diễn (có thể giải mã ngược ngay), không phải mã hóa bảo mật.'
            return Response(payload, status=403)
        payload = {'identity': 'writer', 'scheme': request.user.scheme, 'detail': 'Synthetic access granted; no account data.'}
        if request.user.scheme == 'Basic':
            payload['decoded_basic'] = request.user.decoded
            payload['security_note'] = 'Base64 chỉ là mã hóa biểu diễn (có thể giải mã ngược ngay), không phải mã hóa bảo mật.'
        return Response(payload)


class Rate(APIView):
    authentication_classes = [TestAuthentication]

    def get(self, request):
        if request.user is None:
            return Response(
                {'detail': 'Synthetic identity required.'},
                status=401,
                headers={'WWW-Authenticate': 'Bearer realm="synthetic-local-lab", Basic realm="synthetic-local-lab"'},
            )
        key = f'research-rate:{request.user.name}'
        exp_key = f'research-rate-exp:{request.user.name}'
        now = time.monotonic()
        if cache.add(key, 0, 60):
            cache.set(exp_key, now + 60, 65)
        try:
            count = cache.incr(key)
        except ValueError:
            cache.set(key, 1, 60)
            cache.set(exp_key, now + 60, 65)
            count = 1
        if count > 5:
            exp = cache.get(exp_key)
            retry_after = max(1, min(60, math.ceil(exp - now))) if exp else 60
            return Response({'detail': '5/minute per test identity.'}, status=429, headers={'Retry-After': str(retry_after)})
        return Response({'request': count, 'limit': 5})


PAYLOAD = '<script>document.body.dataset.executed="yes";parent.postMessage({lab:"stored-xss",executed:true},"*")</script>'


class StoreXSS(APIView):
    """Legacy V1 fixed-fixture Stored XSS endpoint preserved for regression compatibility."""
    parser_classes = [JSONParser]

    def post(self, request):
        # Do not accept arbitrary executable content.
        if not isinstance(request.data, dict) or request.data.get('fixture') != 'synthetic' or set(request.data) - {'fixture', 'message'} or not isinstance(request.data.get('message', ''), str) or len(request.data.get('message', '')) > 200:
            return Response({'detail': 'Only the fixed synthetic fixture is accepted.'}, status=400)
        _, created = StoredDemo.objects.update_or_create(pk=1, defaults={'marker': 'synthetic', 'payload': PAYLOAD + escape(request.data.get('message', ''))})
        return Response({'stored': True, 'id': 1}, status=201 if created else 200)


def render_xss(request):
    if request.method != 'GET':
        response = JsonResponse({'detail': 'Chỉ hỗ trợ GET.'}, status=405)
        response['Allow'] = 'GET'
        return response
    stored = StoredDemo.objects.filter(pk=1, marker='synthetic').first()
    if not stored or not stored.payload:
        return JsonResponse({'detail': 'Store the fixed fixture first.'}, status=404)
    mode = request.GET.get('mode', 'escaped')
    if mode not in ('escaped', 'vulnerable'):
        return JsonResponse({'detail': 'mode phải là escaped hoặc vulnerable.'}, status=400)
    nonce = token_urlsafe(18)
    data = stored.payload.replace('<script>', f'<script nonce="{nonce}">') if mode == 'vulnerable' else '<pre>' + escape(stored.payload) + '</pre>'
    report = f'<script nonce="{nonce}">parent.postMessage({{lab:"stored-xss",executed:document.body.dataset.executed==="yes"}},"*")</script>'
    response = HttpResponse('<!doctype html><meta charset="utf-8"><body><p>Dữ liệu giả đã lưu</p>' + data + report)
    response['Content-Security-Policy'] = f"sandbox allow-scripts; default-src 'none'; script-src 'nonce-{nonce}'; connect-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors 'self'"
    response['Referrer-Policy'] = 'no-referrer'
    return response


class Events(APIView):
    def get(self, request):
        rows = list(Event.objects.order_by('-id')[:500].values('created_at', 'method', 'path', 'status', 'latency_ms', 'size_bytes'))
        if request.query_params.get('export') == 'csv':
            stream = io.StringIO(newline='')
            writer = csv.DictWriter(stream, fieldnames=['created_at', 'method', 'path', 'status', 'latency_ms', 'size_bytes'])
            writer.writeheader()
            writer.writerows(rows)
            response = HttpResponse('\ufeff' + stream.getvalue(), content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = 'attachment; filename="http-events.csv"'
            return response
        return Response(rows)


