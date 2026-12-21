"""Stored XSS lab with a bounded script grammar and separate synthetic data."""
import json
import re
from html import escape
from secrets import token_urlsafe

from django.db import transaction
from django.http import HttpResponse, JsonResponse
from rest_framework.parsers import JSONParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import XssItem, XssPayload

METHODS = ('GET', 'POST', 'PUT', 'PATCH', 'DELETE')
SEED = [('Laptop', 10), ('Bàn phím', 20), ('Màn hình', 15)]
MAX_ITEMS = 500
MAX_PAYLOADS = 200
MAX_SOURCE = 8000


def valid_id(value):
    return type(value) is int and 0 < value <= 2**53 - 1


def valid_name(value):
    return isinstance(value, str) and 0 < len(value.strip()) <= len(value) <= 80 and not any(
        ord(char) < 32 or 0xD800 <= ord(char) <= 0xDFFF for char in value)


def valid_qty(value):
    return type(value) is int and 0 <= value <= 1000


def validate_operation(method, p):
    if method not in METHODS or not isinstance(p, dict):
        raise ValueError('Method hoặc tham số không hợp lệ.')
    keys = set(p)
    if method == 'GET':
        valid = not keys or keys == {'id'} and valid_id(p['id'])
    elif method == 'POST':
        valid = keys == {'name', 'quantity'} and valid_name(p['name']) and valid_qty(p['quantity'])
    elif method == 'PUT':
        valid = keys == {'id', 'name', 'quantity'} and valid_id(p['id']) and valid_name(p['name']) and valid_qty(p['quantity'])
    elif method == 'PATCH':
        valid = ('id' in keys and valid_id(p['id']) and bool(keys - {'id'}) and keys <= {'id', 'name', 'quantity'}
                 and ('name' not in p or valid_name(p['name'])) and ('quantity' not in p or valid_qty(p['quantity'])))
    else:
        valid = (keys == {'id'} and valid_id(p['id']) or
                 keys == {'ids'} and isinstance(p['ids'], list) and 0 < len(p['ids']) <= MAX_ITEMS and all(map(valid_id, p['ids'])) or
                 keys == {'all'} and p['all'] is True)
    if not valid:
        raise ValueError(f'Tham số {method} không hợp lệ.')


def parse_payload(source):
    if not isinstance(source, str) or len(source) > MAX_SOURCE or len(source.encode('utf-8', errors='replace')) > MAX_SOURCE:
        raise ValueError('Payload phải là văn bản tối đa 8000 byte.')
    # Only this grammar is accepted; no eval, free-form JavaScript, or arbitrary HTML.
    match = re.fullmatch(r'\s*<script>\s*lab\.demo\("(GET|POST|PUT|PATCH|DELETE)",\s*(\{[\s\S]*\})\);\s*</script>\s*', source)
    try:
        if match:
            method = match[1]
            ops = [{'method': method, 'params': json.loads(match[2])}]
        else:
            match = re.fullmatch(r'\s*<script>\s*lab\.sequence\((\[[\s\S]*\])\);\s*</script>\s*', source)
            if not match:
                raise ValueError('Chỉ hỗ trợ lab.demo hoặc lab.sequence.')
            method = 'CUSTOM'
            ops = json.loads(match[1])
        if not isinstance(ops, list) or not 1 <= len(ops) <= 20:
            raise ValueError('CUSTOM hỗ trợ 1–20 thao tác.')
        for op in ops:
            if not isinstance(op, dict) or set(op) != {'method', 'params'}:
                raise ValueError('Mỗi thao tác cần method và params.')
            validate_operation(op['method'], op['params'])
        # A source with invalid Unicode cannot be stored in SQLite.
        source.encode('utf-8')
    except (TypeError, RecursionError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError('JSON hoặc Unicode trong payload không hợp lệ.') from exc
    return method, ops


def rows():
    return list(XssItem.objects.order_by('id').values('id', 'name', 'quantity'))


def payload_row(obj):
    method, ops = parse_payload(obj.source)
    return {'id': obj.pk, 'method': method, 'source': obj.source, 'ops': ops}


class Payloads(APIView):
    parser_classes = [JSONParser]

    def get(self, request):
        return Response({'payloads': [payload_row(p) for p in XssPayload.objects.order_by('id')], 'items': rows()})

    def post(self, request):
        try:
            if not isinstance(request.data, dict) or set(request.data) != {'source'}:
                raise ValueError('Yêu cầu cần trường source.')
            source = request.data['source']
            method, _ = parse_payload(source)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
        with transaction.atomic():
            if XssPayload.objects.count() >= MAX_PAYLOADS:
                return Response({'detail': 'Đã đạt giới hạn 200 payload.'}, status=409)
            payload = XssPayload.objects.create(method=method, source=source)
        return Response(payload_row(payload), status=201)


VIEWER_PROFILES = {
    'victim_demo': {
        'label': 'victim_demo (Người dùng đã đăng nhập)',
        'cookie': 'sessionid=victim_demo_7f9a2c4e',
    },
    'lab_admin': {
        'label': 'lab_admin (Quản trị viên đã đăng nhập)',
        'cookie': 'sessionid=lab_admin_9b1e4d08',
    },
    'guest': {
        'label': 'Khách vãng lai (chưa đăng nhập)',
        'cookie': '',
    },
}


def render_payload(request, pk):
    if request.method != 'GET':
        response = JsonResponse({'detail': 'Chỉ hỗ trợ GET.'}, status=405)
        response['Allow'] = 'GET'
        return response
    mode, run = request.GET.get('mode', ''), request.GET.get('run', '')
    viewer = request.GET.get('viewer', 'victim_demo')
    httponly_raw = request.GET.get('httponly', '0')
    if (mode not in ('vulnerable', 'escaped')
            or not re.fullmatch(r'[A-Za-z0-9_-]{16,80}', run)
            or viewer not in VIEWER_PROFILES
            or httponly_raw not in ('0', '1')):
        return JsonResponse({'detail': 'Mode, run, viewer hoặc httponly không hợp lệ.'}, status=400)
    stored = XssPayload.objects.filter(pk=pk).first()
    if not stored:
        return JsonResponse({'detail': 'Payload không tồn tại.'}, status=404)
    try:
        method, ops = parse_payload(stored.source)
    except ValueError:
        return JsonResponse({'detail': 'Payload không hợp lệ.'}, status=400)
    nonce = token_urlsafe(18)
    httponly = httponly_raw == '1'
    profile = VIEWER_PROFILES[viewer]
    # Render a canonical script from the validated stored syntax, never arbitrary source.
    # JSON escapes HTML-sensitive characters even inside a string value.
    def js_literal(value):
        return json.dumps(value, ensure_ascii=True).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    simulated_cookie = '' if (httponly or not profile['cookie']) else profile['cookie']
    style = (
        f'<style nonce="{nonce}">'
        '*{box-sizing:border-box}body{margin:0;padding:10px 12px;font:13px/1.45 "Segoe UI",Arial,sans-serif;background:#f8fafc;color:#1e293b}'
        '.bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:space-between;padding-bottom:8px;margin-bottom:8px;border-bottom:1px solid #cbd5e1;font-size:12px}'
        '.badges{display:flex;gap:5px;flex-wrap:wrap}'
        '.pill{padding:2px 7px;border-radius:999px;font-weight:600;font-size:11px;border:1px solid #cbd5e1;background:#fff}'
        '.pill-warn{background:#fef3c7;border-color:#f59e0b;color:#92400e}'
        '.pill-ok{background:#dcfce7;border-color:#22c55e;color:#166534}'
        '.pill-bad{background:#fee2e2;border-color:#ef4444;color:#991b1b}'
        '.comment{background:#fff;border:1px solid #cbd5e1;border-radius:8px;padding:9px 11px}'
        '.author{font-size:12px;color:#475569;margin:0 0 6px}'
        '.author strong{color:#0f172a}'
        'pre{margin:0;padding:8px;background:#f1f5f9;border:1px solid #cbd5e1;border-radius:6px;font:12px/1.45 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}'
        '.banner{margin-top:8px;padding:8px 10px;border-radius:6px;font-size:12px}'
        '.banner-safe{background:#ecfdf5;border:1px solid #10b981;color:#065f46}'
        '.banner-vuln{background:#fef2f2;border:1px solid #ef4444;color:#7f1d1d}'
        '.banner-vuln code{background:#fee2e2;padding:1px 5px;border-radius:4px;font-family:Consolas,monospace}'
        '.cookie-blocked{color:#0f766e;font-weight:600}'
        '</style>'
    )
    mode_badge = '<span class="pill pill-bad">Không escape (Lỗ hổng)</span>' if mode == 'vulnerable' else '<span class="pill pill-ok">Có escape (An toàn)</span>'
    http_badge = '<span class="pill pill-ok">HttpOnly: BẬT</span>' if httponly else '<span class="pill pill-warn">HttpOnly: TẮT</span>'
    header_html = (
        '<div class="bar">'
        f'<span><strong>Người xem (Victim):</strong> {escape(profile["label"])}</span>'
        f'<span class="badges">{http_badge}{mode_badge}</span>'
        '</div>'
    )
    bootstrap = (
        f'<script nonce="{nonce}">'
        'let operations=null;'
        f'const simulatedCookie={js_literal(simulated_cookie)};'
        f'const hasSession={js_literal(bool(profile["cookie"]))};'
        f'const httpOnlyOn={js_literal(httponly)};'
        f'const viewerName={js_literal(viewer)};'
        'const lab=Object.freeze({demo(method,params){operations=[{method,params}]},sequence(value){operations=value}});'
        '</script>'
    )
    if mode == 'vulnerable':
        call = f'lab.sequence({js_literal(ops)});' if method == 'CUSTOM' else f'lab.demo({js_literal(method)},{js_literal(ops[0]["params"])});'
        comment_body = (
            '<div class="comment">'
            '<p class="author"><strong>attacker_demo</strong> đã đăng bình luận chứa payload (không qua Output Encoding):</p>'
            f'<div id="xss-visual" class="banner banner-vuln">Đang thực thi script...</div>'
            f'<script nonce="{nonce}">{call}</script>'
            '</div>'
        )
    else:
        comment_body = (
            '<div class="comment">'
            '<p class="author"><strong>attacker_demo</strong> đã đăng bình luận (đã áp dụng Output Encoding):</p>'
            '<pre>' + escape(stored.source) + '</pre>'
            '<div class="banner banner-safe">✓ Chuỗi &lt;script&gt; được hiển thị dưới dạng văn bản thuần. Không thực thi mã và không lộ cookie phiên.</div>'
            '</div>'
        )
    report = (
        f'<script nonce="{nonce}">'
        'let cookieLeak="Không";'
        'if(operations!==null){'
        '  const box=document.getElementById("xss-visual");'
        '  if(!hasSession){cookieLeak="Không có cookie (khách chưa đăng nhập)";}'
        '  else if(httpOnlyOn){cookieLeak="Bị chặn bởi cờ HttpOnly";}'
        '  else{cookieLeak="Lộ "+simulatedCookie;}'
        '  if(box){'
        '    box.textContent="";'
        '    const title=document.createElement("div");'
        '    const strong=document.createElement("strong");'
        '    strong.textContent="⚠ STORED XSS ĐÃ THỰC THI trong ngữ cảnh của "+viewerName+" ("+operations.length+" thao tác API)";'
        '    title.appendChild(strong);'
        '    const line=document.createElement("div");'
        '    line.textContent="Đọc document.cookie (mô phỏng): ";'
        '    const val=document.createElement("code");'
        '    if(httpOnlyOn&&hasSession)val.className="cookie-blocked";'
        '    val.textContent=hasSession?(httpOnlyOn?"[Bị chặn bởi HttpOnly — JS không đọc được sessionid]":simulatedCookie):"(trống — chưa đăng nhập)";'
        '    line.appendChild(val);'
        '    box.appendChild(title);'
        '    box.appendChild(line);'
        '  }'
        '}'
        f'parent.postMessage({{lab:"stored-xss-v2",run:{js_literal(run)},executed:operations!==null,ops:operations,viewer:viewerName,httponly:httpOnlyOn,cookieLeak}},"*")'
        '</script>'
    )
    html_doc = '<!doctype html><meta charset="utf-8">' + style + '<body>' + header_html + bootstrap + comment_body + report
    response = HttpResponse(html_doc)
    response['Content-Security-Policy'] = (
        f"sandbox allow-scripts; default-src 'none'; script-src 'nonce-{nonce}'; "
        f"style-src 'nonce-{nonce}'; connect-src 'none'; form-action 'none'; "
        "base-uri 'none'; frame-ancestors 'self'"
    )
    response['Referrer-Policy'] = 'no-referrer'
    return response


class XssData(APIView):
    parser_classes = [JSONParser]

    def get(self, request):
        if not request.query_params:
            return Response({'items': rows()})
        try:
            p = {'id': int(request.query_params['id'])}
            if set(request.query_params) != {'id'}:
                raise ValueError()
            validate_operation('GET', p)
        except (ValueError, KeyError):
            return Response({'detail': 'ID không hợp lệ.'}, status=400)
        item = XssItem.objects.filter(pk=p['id']).values('id', 'name', 'quantity').first()
        return Response(item) if item else Response({'detail': 'Bản ghi không tồn tại.'}, status=404)

    @transaction.atomic
    def post(self, request):
        try:
            validate_operation('POST', request.data)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
        if XssItem.objects.count() >= MAX_ITEMS:
            return Response({'detail': 'Đã đạt giới hạn 500 bản ghi.'}, status=409)
        item = XssItem.objects.create(**request.data)
        return Response({'id': item.pk, 'name': item.name, 'quantity': item.quantity}, status=201)

    def update(self, request, method):
        try:
            p = request.data
            validate_operation(method, p)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
        values = {key: p[key] for key in ('name', 'quantity') if key in p}
        with transaction.atomic():
            if not XssItem.objects.filter(pk=p['id']).update(**values):
                return Response({'detail': 'Bản ghi không tồn tại.'}, status=404)
            return Response(XssItem.objects.values('id', 'name', 'quantity').get(pk=p['id']))

    def put(self, request):
        return self.update(request, 'PUT')

    def patch(self, request):
        return self.update(request, 'PATCH')

    @transaction.atomic
    def delete(self, request):
        q = request.query_params
        try:
            if set(q) == {'id'}:
                p = {'id': int(q['id'])}
            elif set(q) == {'ids'}:
                p = {'ids': [int(v) for v in q['ids'].split(',')]}
            elif set(q) == {'all'} and q['all'] == 'true':
                p = {'all': True}
            else:
                raise ValueError('Chọn id, ids hoặc all=true.')
            validate_operation('DELETE', p)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
        target = XssItem.objects.all() if p.get('all') else XssItem.objects.filter(pk__in=p.get('ids', [p.get('id')]))
        count, _ = target.delete()
        if 'id' in p and not count:
            return Response({'detail': 'Bản ghi không tồn tại.'}, status=404)
        return Response({'deleted': count})


class ResetXssData(APIView):
    parser_classes = [JSONParser]

    @transaction.atomic
    def post(self, request):
        if request.data != {'confirm': True}:
            return Response({'detail': 'Cần xác nhận khởi tạo dữ liệu giả.'}, status=400)
        XssItem.objects.all().delete()
        XssItem.objects.bulk_create([XssItem(id=i, name=name, quantity=quantity) for i, (name, quantity) in enumerate(SEED, 1)])
        return Response({'items': rows()})
