"""Stored XSS lab with a bounded script grammar and separate synthetic data."""
import json
import re
from html import escape
from secrets import token_urlsafe
from types import SimpleNamespace

from django.db import transaction
from django.http import HttpResponse, JsonResponse
from rest_framework.parsers import JSONParser
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import XssItem, XssPayload

METHODS = ('GET', 'POST', 'PUT', 'PATCH', 'DELETE')
LOCAL_ACTIONS = ('DOM', 'COOKIE')
DOM_ORIGINAL = 'Nội dung bình luận gốc'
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


def validate_payload_operation(op):
    if not isinstance(op, dict):
        raise ValueError('Mỗi thao tác phải là một object.')
    if set(op) == {'method', 'params'}:
        validate_operation(op['method'], op['params'])
        return
    if set(op) != {'action', 'params'} or op['action'] not in LOCAL_ACTIONS:
        raise ValueError('Dùng method/params cho HTTP hoặc action/params cho DOM, COOKIE.')
    action, params = op['action'], op['params']
    if not isinstance(params, dict):
        raise ValueError('params phải là object.')
    if action == 'DOM':
        if set(params) != {'text'} or not isinstance(params['text'], str) or not 1 <= len(params['text']) <= 200:
            raise ValueError('DOM cần text từ 1 đến 200 ký tự.')
        if any(ord(ch) < 32 or 0xD800 <= ord(ch) <= 0xDFFF for ch in params['text']):
            raise ValueError('DOM text không hợp lệ.')
    elif params:
        raise ValueError('COOKIE chỉ nhận params rỗng; không có địa chỉ nhận hoặc tên cookie tùy chọn.')


def unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('JSON không được lặp khóa.')
        result[key] = value
    return result


def parse_payload(source):
    if not isinstance(source, str) or len(source) > MAX_SOURCE or len(source.encode('utf-8', errors='replace')) > MAX_SOURCE:
        raise ValueError('Payload phải là văn bản tối đa 8000 byte.')
    # Only this grammar is accepted; no eval, free-form JavaScript, or arbitrary HTML.
    match = re.fullmatch(r'\s*<script>\s*lab\.demo\("(GET|POST|PUT|PATCH|DELETE|DOM|COOKIE)",\s*(\{[\s\S]*\})\);\s*</script>\s*', source)
    try:
        if match:
            method = match[1]
            ops = [{'action' if method in LOCAL_ACTIONS else 'method': method,
                    'params': json.loads(match[2], object_pairs_hook=unique_json_object)}]
        else:
            match = re.fullmatch(r'\s*<script>\s*lab\.sequence\((\[[\s\S]*\])\);\s*</script>\s*', source)
            if not match:
                raise ValueError('Chỉ hỗ trợ lab.demo hoặc lab.sequence.')
            method = 'CUSTOM'
            ops = json.loads(match[1], object_pairs_hook=unique_json_object)
        if not isinstance(ops, list) or not 1 <= len(ops) <= 20:
            raise ValueError('CUSTOM hỗ trợ 1–20 thao tác.')
        for op in ops:
            validate_payload_operation(op)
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

# Public, synthetic credentials restricted to the XSS data API. Not account sessions.
XSS_IDENTITIES = {'Bearer xss-user-demo': 'victim_demo', 'Bearer xss-admin-demo': 'lab_admin'}
XSS_PERMISSIONS = {
    'guest': {'GET', 'HEAD', 'OPTIONS'},
    'victim_demo': {'GET', 'HEAD', 'OPTIONS', 'POST', 'PUT', 'PATCH'},
    'lab_admin': {'GET', 'HEAD', 'OPTIONS', 'POST', 'PUT', 'PATCH', 'DELETE'},
}


class XssDemoAuthentication(BaseAuthentication):
    def authenticate(self, request):
        header = request.headers.get('Authorization', '').strip()
        if not header:
            return None
        viewer = XSS_IDENTITIES.get(header)
        if not viewer:
            raise AuthenticationFailed('Invalid XSS demo identity.')
        return SimpleNamespace(name=viewer, is_authenticated=True), None

    def authenticate_header(self, request):
        return 'Bearer realm="synthetic-xss-lab"'


class XssDemoPermission(BasePermission):
    message = 'This XSS demo identity is not allowed to perform this method.'

    def has_permission(self, request, view):
        viewer = getattr(request.user, 'name', 'guest')
        return request.method in XSS_PERMISSIONS.get(viewer, set())


class XssResetPermission(BasePermission):
    message = 'Admin demo identity required to reset XSS data.'

    def has_permission(self, request, view):
        return getattr(request.user, 'name', 'guest') == 'lab_admin'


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
    cookie_requested = mode == 'vulnerable' and any(op.get('action') == 'COOKIE' for op in ops)
    # Only supply the synthetic cookie fixture if the stored action explicitly requests it.
    cookie_context = None
    if cookie_requested:
        cookie_context = {'hasSession': bool(profile['cookie']), 'httpOnly': httponly,
                          'value': profile['cookie'] if profile['cookie'] and not httponly else ''}
    style = (
        f'<style nonce="{nonce}">'
        '*{box-sizing:border-box}body{margin:0;padding:12px 14px;font:13px/1.5 "Segoe UI",Arial,sans-serif;background:#fafafa;color:#111827}'
        '.bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:space-between;padding-bottom:8px;margin-bottom:10px;border-bottom:1px solid #e4e4e7;font-size:12px;color:#52525b}'
        '.bar strong{color:#111827}'
        '.badges{display:flex;gap:5px;flex-wrap:wrap}'
        '.pill{padding:2px 7px;border-radius:4px;font-weight:500;font-size:11px;border:1px solid #e4e4e7;background:#fff;color:#52525b}'
        '.pill-warn{color:#a16207;border-color:#d4d4d8}'
        '.pill-ok{color:#15803d;border-color:#d4d4d8}'
        '.pill-bad{color:#b91c1c;border-color:#d4d4d8}'
        '.post-card{background:#fff;border:1px solid #e4e4e7;border-radius:6px;padding:10px 12px;margin-bottom:10px}'
        '.post-head{display:flex;align-items:center;justify-content:space-between;font-size:11.5px;color:#71717a;margin-bottom:5px}'
        '.post-head strong{color:#111827;font-size:12.5px}'
        '.comment{background:#fff;border:1px solid #e4e4e7;border-radius:6px;padding:10px 12px}'
        '.author{font-size:12px;color:#52525b;margin:0 0 6px}'
        '.author strong{color:#111827}'
        'pre{margin:0;padding:8px;background:#f4f4f5;border:1px solid #e4e4e7;border-radius:5px;font:12px/1.45 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;color:#111827}'
        '.banner{margin-top:8px;padding:8px 10px;border-radius:4px;font-size:12px;background:#fafafa;border:1px solid #e4e4e7}'
        '.banner-safe{border-left:3px solid #15803d;color:#111827}'
        '.banner-vuln{border-left:3px solid #b91c1c;color:#111827}'
        '.banner-vuln code{background:#f4f4f5;padding:1px 5px;border-radius:4px;font-family:Consolas,monospace}'
        '.dom-target{padding:8px 10px;border:1px solid #e4e4e7;border-radius:5px;background:#fafafa;color:#111827;overflow-wrap:anywhere}'
        '.dom-changed{border-left:3px solid #b91c1c;background:#fafafa;color:#b91c1c;font-weight:600}'
        '.local-report{font-size:12px;margin-top:4px;color:#3f3f46;overflow-wrap:anywhere}'
        '</style>'
    )
    mode_badge = '<span class="pill pill-bad">Không escape</span>' if mode == 'vulnerable' else '<span class="pill pill-ok">Có escape</span>'
    http_badge = '<span class="pill pill-ok">HttpOnly: Bật</span>' if httponly else '<span class="pill pill-warn">HttpOnly: Tắt</span>'
    header_html = (
        '<div class="bar">'
        f'<span><strong>Phiên:</strong> {escape(profile["label"])}</span>'
        f'<span class="badges">{http_badge}{mode_badge}</span>'
        '</div>'
    )
    bootstrap = (
        f'<script nonce="{nonce}">'
        'let operations=null;'
        f'const cookieContext={js_literal(cookie_context)};'
        f'const httpOnlyOn={js_literal(httponly)};'
        f'const viewerName={js_literal(viewer)};'
        'const lab=Object.freeze({demo(kind,params){operations=[["DOM","COOKIE"].includes(kind)?{action:kind,params}:{method:kind,params}]},sequence(value){operations=value}});'
        '</script>'
    )
    target_html = (
        '<div class="post-card">'
        '<div class="post-head"><strong>Thông báo ghim của cửa hàng</strong><span>Bài viết công khai</span></div>'
        '<div id="dom-target" class="dom-target">' + escape(DOM_ORIGINAL) + '</div>'
        '</div>'
    )
    if mode == 'vulnerable':
        call = f'lab.sequence({js_literal(ops)});' if method == 'CUSTOM' else f'lab.demo({js_literal(method)},{js_literal(ops[0]["params"])});'
        # Vulnerable mode deliberately omits Output Encoding and does NOT attach a server CSP nonce to injected script.
        comment_body = (
            target_html
            + '<div class="comment">'
            '<p class="author"><strong>attacker_demo</strong> bình luận (không escape HTML):</p>'
            '<div id="xss-visual" class="banner banner-vuln">Đang thực thi kịch bản nhúng...</div>'
            f'<script>{call}</script>'
            '</div>'
        )
    else:
        comment_body = (
            target_html
            + '<div class="comment">'
            '<p class="author"><strong>attacker_demo</strong> bình luận (đã escape HTML):</p>'
            '<pre>' + escape(stored.source) + '</pre>'
            '<div class="banner banner-safe">Chuỗi &lt;script&gt; được hiển thị như văn bản thuần. Không thực thi mã.</div>'
            '</div>'
        )
    report = (
        f'<script nonce="{nonce}">'
        'const local=[];'
        'if(operations!==null){'
        '  const box=document.getElementById("xss-visual"), target=document.getElementById("dom-target");'
        '  box.textContent="Script đã thực thi. Hành vi cục bộ trong iframe; HTTP do Lab xử lý riêng.";'
        '  function line(text){const el=document.createElement("div");el.className="local-report";el.textContent=text;box.appendChild(el);}'
        '  operations.forEach((op,index)=>{'
        '    if(op.action==="DOM"){'
        '      const before=target.textContent;target.textContent=op.params.text;'
        '      const text=target.textContent,result=before!==text?"changed":"unchanged";'
        '      if(result==="changed")target.classList.add("dom-changed");'
        '      local.push({index,action:"DOM",result,text});line("DOM: "+(result==="changed"?"Đã thay đổi":"Không đổi")+" — "+text);'
        '    }else if(op.action==="COOKIE"){'
        '      const result=!cookieContext.hasSession?"absent":cookieContext.httpOnly?"blocked":"readable";'
        '      local.push({index,action:"COOKIE",result});'
        '      line("Cookie phiên giả lập: "+(result==="readable"?cookieContext.value:result==="blocked"?"Bị chặn bởi HttpOnly mô phỏng":"Không có (Guest)"));'
        '    }else{line("HTTP "+op.method+": chờ bridge của Lab.");}'
        '  });'
        '}'
        f'parent.postMessage({{lab:"stored-xss-v2",run:{js_literal(run)},executed:operations!==null,ops:operations,viewer:viewerName,httponly:httpOnlyOn,local}},"*")'
        '</script>'
    )
    html_doc = '<!doctype html><meta charset="utf-8">' + style + '<body>' + header_html + bootstrap + comment_body + report
    response = HttpResponse(html_doc)
    script_policy = "'unsafe-inline'" if mode == 'vulnerable' else f"'nonce-{nonce}'"
    response['Content-Security-Policy'] = (
        f"sandbox allow-scripts; default-src 'none'; script-src {script_policy}; "
        f"style-src 'nonce-{nonce}'; connect-src 'none'; form-action 'none'; "
        "base-uri 'none'; frame-ancestors 'self'"
    )
    response['Referrer-Policy'] = 'no-referrer'
    if profile['cookie']:
        cookie_val = profile['cookie'].split('=', 1)[-1]
        response.set_cookie(
            'lab_xss_session',
            cookie_val,
            httponly=httponly,
            samesite='Strict',
            path='/api/research/xss/render/',
        )
    else:
        response.delete_cookie('lab_xss_session', path='/api/research/xss/render/')
    return response


class XssData(APIView):
    parser_classes = [JSONParser]
    authentication_classes = [XssDemoAuthentication]
    permission_classes = [XssDemoPermission]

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
    authentication_classes = [XssDemoAuthentication]
    permission_classes = [XssResetPermission]

    @transaction.atomic
    def post(self, request):
        if request.data != {'confirm': True}:
            return Response({'detail': 'Cần xác nhận khởi tạo dữ liệu giả.'}, status=400)
        XssItem.objects.all().delete()
        XssItem.objects.bulk_create([XssItem(id=i, name=name, quantity=quantity) for i, (name, quantity) in enumerate(SEED, 1)])
        return Response({'items': rows()})
