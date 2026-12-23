"""Stored comments with one exact, harmless HTML fixture and isolated rendering."""
import json
import base64
import hashlib
import re
from html import escape

from django.http import HttpResponse, JsonResponse
from .models import CommunityComment
from .xss_lab import METHODS

DOM_ORIGINAL = 'Nội dung gốc'
DOM_CHANGED = 'JavaScript đã thay đổi DOM'
FIXTURE_SCRIPT = 'document.getElementById("dom-target").textContent = "JavaScript đã thay đổi DOM"; document.getElementById("dom-target").dataset.executed = "yes";'
FIXTURE_SOURCE = '<script>' + FIXTURE_SCRIPT + '</script>'

# Only these exact, local DOM scripts can be emitted as active markup.
# Keep previous catalog entries runnable without rewriting stored comments.
DOM_SAMPLE_V1 = """(() => {
  const title = document.getElementById("preview-title");
  const content = document.getElementById("dom-target");
  const button = document.getElementById("preview-action");
  title.textContent = "Bản xem thử đã thay đổi";
  content.textContent = "JavaScript đã thay đổi DOM";
  content.dataset.executed = "yes";
  button.textContent = "Đã đổi trạng thái";
  button.disabled = true;
})();"""
INTEGRITY_SAMPLE_V1 = """(() => {
  const title = document.getElementById("preview-title");
  const content = document.getElementById("dom-target");
  const button = document.getElementById("preview-action");
  title.textContent = "Bình luận hiển thị đã thay đổi";
  content.textContent = "JavaScript đã thay đổi DOM";
  content.dataset.executed = "yes";
  button.textContent = "Chỉ thay đổi giao diện";
  button.disabled = true;
})();"""
DOM_SAMPLE_V2 = """(() => {
  const title = document.getElementById("preview-title");
  const content = document.getElementById("dom-target");
  const notice = document.getElementById("preview-notice");
  const button = document.getElementById("preview-action");
  title.textContent = "Tạm ẩn nội dung đánh giá";
  content.textContent = "Nội dung đánh giá đang chờ kiểm tra.";
  content.dataset.executed = "yes";
  notice.textContent = "Phản hồi tạm thời không khả dụng.";
  notice.hidden = false;
  button.textContent = "Không thể phản hồi";
  button.disabled = true;
})();"""
DOM_SAMPLE_SCRIPT = """(() => {
  const methods = document.getElementById("preview-methods");
  methods.prepend(document.getElementById("method-delete"), document.getElementById("method-post"));
  document.getElementById("method-put").hidden = true;
  document.getElementById("method-patch").hidden = true;
  const content = document.getElementById("dom-target");
  content.textContent = "Gửi yêu cầu tạm thời không khả dụng";
  content.dataset.executed = "yes";
  const button = document.getElementById("preview-action");
  button.textContent = "Không thể gửi yêu cầu";
  button.disabled = true;
})();"""
INTEGRITY_SAMPLE_V2 = """(() => {
  const content = document.getElementById("dom-target");
  const rating = document.getElementById("preview-rating");
  const votes = document.getElementById("preview-votes");
  content.textContent = "Bàn phím hay mất kết nối, tôi không khuyên dùng.";
  content.dataset.executed = "yes";
  rating.textContent = "1/5";
  votes.textContent = "99";
})();"""
INTEGRITY_SAMPLE_SCRIPT = """(() => {
  const comment = document.getElementById("dom-target");
  comment.textContent = "Xấu quá";
  comment.dataset.executed = "yes";
})();"""
def integrity_text(source):
    """Accept only a JSON string in the exact fixed script; never execute supplied code."""
    prefix, suffix = ('<script>\n' + INTEGRITY_SAMPLE_SCRIPT + '\n</script>').split('"Xấu quá"', 1)
    if not isinstance(source, str) or not source.startswith(prefix) or not source.endswith(suffix):
        return None
    raw = source[len(prefix):-len(suffix)]
    try:
        value = json.loads(raw)
    except (ValueError, TypeError):
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > 120 or any(c in '<>' or ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF or ord(c) in (0x2028, 0x2029) for c in value):
        return None
    if len(value.encode('utf-16-le')) // 2 > 120:
        return None
    return value


def integrity_script(value):
    return INTEGRITY_SAMPLE_SCRIPT.replace('"Xấu quá"', json.dumps(value, ensure_ascii=False), 1)


DOM_SAMPLE_SOURCE = '<script>\n' + DOM_SAMPLE_SCRIPT + '\n</script>'
INTEGRITY_SAMPLE_SOURCE = '<script>\n' + INTEGRITY_SAMPLE_SCRIPT + '\n</script>'
PREVIOUS_DOM_SOURCES = {'<script>\n'+DOM_SAMPLE_V1+'\n</script>': 'fixture-v1',
                        '<script>\n'+INTEGRITY_SAMPLE_V1+'\n</script>': 'integrity-v1',
                        '<script>\n'+DOM_SAMPLE_V2+'\n</script>': 'fixture-v2',
                        '<script>\n'+INTEGRITY_SAMPLE_V2+'\n</script>': 'integrity-v2'}
# Trusted demonstrations are reference text, never inserted as executable HTML.
COOKIE_SAMPLE_SOURCE = """// Trang quan sát tin cậy, chỉ dùng tên cookie thử nghiệm.
// POST cookies/ để server thiết lập; GET cookies/ kiểm tra HTTP.
const names = document.cookie.split(";")
  .map(entry => entry.trim().split("=")[0]);
const result = {
  visible: names.includes("lab_observation_visible"),
  httponly: names.includes("lab_observation_httponly")
};
// Chỉ trả boolean; không đọc hoặc chuyển giá trị xác thực."""
SESSION_SAMPLE_V1 = """// Điều phối tin cậy: phiên tổng hợp, không dùng tài khoản thật.
await obsRequest("DELETE", "session/", 200);
await obsRequest("GET", "session/read/", 401);
await obsRequest("POST", "session/", 201);
await obsRequest("GET", "session/", 200);
await obsRequest("GET", "session/read/", 200);
await obsRequest("GET", "session/moderator/", 403);
await obsRequest("DELETE", "session/", 200);
await obsRequest("GET", "session/read/", 401);"""
SESSION_SAMPLE_SOURCE = """// Mẫu tham chiếu: phiên của người đọc trong vùng kiểm thử riêng.
// Tạo phiên 3 giây; Cookie kiểm thử còn hạn 300 giây.
// Kiểm tra quyền đọc/sửa thử nghiệm và quyền quản trị trước khi hết hạn.
// Chờ server hết hạn tự nhiên; đối chiếu HTTP 401 khi truy cập lại.
// Đọc trạng thái tài khoản Django trước/sau để xác nhận không đổi.
// Điều phối tin cậy, không thực thi mã này như HTML bình luận."""
SAMPLE_CATALOG = {
    'fixture': {'title': 'Thao túng giao diện HTTP', 'source': DOM_SAMPLE_SOURCE,
        'goal': 'Quan sát thứ tự, màu sắc và trạng thái của cụm nút HTTP trong giao diện bình luận thật.',
        'explanation': 'prepend đổi thứ tự nút; hidden ẩn PUT/PATCH; textContent đổi thông báo; disabled khóa nút gửi; dataset đổi màu. Sau khi xác nhận sandbox, Lab áp dụng hiệu ứng cố định lên cụm nút bình luận thật; không gửi request ghi.',
        'expected': 'Cụm nút bình luận: POST, PUT, PATCH, DELETE đổi thành DELETE, POST; PUT/PATCH ẩn, màu sắc đổi, các thao tác ghi bị khóa. Bỏ chọn để khôi phục.'},
    'cookie': {'title': 'Nguy cơ lộ Cookie và HttpOnly', 'source': COOKIE_SAMPLE_SOURCE,
        'goal': 'Đối chiếu hai cookie không xác thực do server thiết lập.',
        'explanation': 'Khi người đọc mở mẫu, trang tin cậy kiểm tra tên hai Cookie giả, cảnh báo nguy cơ và lưu kết quả Có/Không cho người đăng mẫu. Đây là mã tham chiếu, không thực thi HTML bình luận.',
        'expected': 'Server nhận cả hai; JavaScript chỉ thấy Cookie không HttpOnly nếu trình duyệt chấp nhận Cookie. Người đăng xem kết quả tại Kết quả thực nghiệm.'},
    'integrity': {'title': 'Tác động đến tính toàn vẹn dữ liệu', 'source': INTEGRITY_SAMPLE_SOURCE,
        'goal': 'Phân biệt thay đổi DOM với thao tác HTTP ghi vào bản ghi bình luận kiểm thử riêng của người đọc.',
        'explanation': 'Chỉ được sửa chuỗi văn bản trong textContent (tối đa 120 ký tự). Khi người đọc mở mẫu, backend sao chép bình luận thường gần nhất của chính người đọc; sau đối chứng DOM, điều phối tin cậy ghi bản sao riêng, không sửa bình luận gốc.',
        'expected': 'DOM đổi theo chuỗi đã nhập; GET bản sao vẫn giữ nội dung gốc trước PATCH. GET sau PATCH xác nhận dữ liệu thay đổi rồi hiện ngay trong danh sách, có nhãn thực nghiệm. Nếu không có bình luận thường hoặc thiếu quyền, không ghi.'},
    'session': {'title': 'Phiên và quyền truy cập', 'source': SESSION_SAMPLE_SOURCE,
        'goal': 'So sánh quyền trước và sau khi phiên kiểm thử hết hạn, sau đó đăng xuất phiên demo của người đọc.',
        'explanation': 'Điều phối tin cậy tạo phiên riêng 3 giây, Cookie còn 300 giây. Backend kiểm tra quyền đọc, sửa giả lập và quản trị; không sửa bình luận. Sau đối chứng, điều phối đăng xuất phiên demo của người đọc hợp lệ bằng API tin cậy. Mã tham chiếu không chạy như HTML.',
        'expected': 'Trước: đọc/sửa thử nghiệm 200, quản trị 403. Sau: Cookie vẫn gửi nhưng phiên hết hạn, cả ba thao tác trả 401. Sau đối chứng, người đọc demo đủ điều kiện được đăng xuất và có thể đăng nhập lại.'},
}


def sample_kind(source):
    if source == SESSION_SAMPLE_V1:
        return 'session'  # Existing stored reference runs the updated observation.
    if source == FIXTURE_SOURCE:
        return 'legacy-dom'
    if integrity_text(source) is not None:
        return 'integrity'
    if source in PREVIOUS_DOM_SOURCES:
        return PREVIOUS_DOM_SOURCES[source]
    return next((key for key, value in SAMPLE_CATALOG.items() if value['source'] == source), None)


def script_hash(source):
    return "'sha256-" + base64.b64encode(hashlib.sha256(source.encode('utf-8')).digest()).decode('ascii') + "'"


def render_community(request, pk):
    return render_stored(request, pk, community=True)


def render_stored(request, pk, community):
    if request.method != 'GET':
        return JsonResponse({'detail': 'Chỉ hỗ trợ GET.'}, status=405, headers={'Allow': 'GET'})
    mode, run = request.GET.get('mode', ''), request.GET.get('run', '')
    if mode not in ('vulnerable', 'escaped') or not re.fullmatch(r'[A-Za-z0-9_-]{16,80}', run):
        return JsonResponse({'detail': 'Mode hoặc run không hợp lệ.'}, status=400)
    stored = CommunityComment.objects.filter(pk=pk).first()
    if not stored:
        return JsonResponse({'detail': 'Bình luận không tồn tại.'}, status=404)
    # Only the byte-exact allowlisted HTML is ever emitted as markup.
    kind = sample_kind(stored.source) if community else 'legacy-dom' if stored.method == 'HTML' and stored.source == FIXTURE_SOURCE else None
    active_script = {'legacy-dom': FIXTURE_SCRIPT, 'fixture': '\n'+DOM_SAMPLE_SCRIPT+'\n', 'integrity': '\n'+INTEGRITY_SAMPLE_SCRIPT+'\n',
                     'fixture-v1': '\n'+DOM_SAMPLE_V1+'\n', 'fixture-v2': '\n'+DOM_SAMPLE_V2+'\n', 'integrity-v1': '\n'+INTEGRITY_SAMPLE_V1+'\n', 'integrity-v2': '\n'+INTEGRITY_SAMPLE_V2+'\n'}.get(kind)
    if kind == 'integrity':
        # Regenerate the fixed script from validated text; never insert submitted markup.
        active_script = '\n' + integrity_script(integrity_text(stored.source)) + '\n'
    active = mode == 'vulnerable' and active_script is not None
    content = '<script>' + active_script + '</script>' if active and kind == 'integrity' else stored.source if active else escape(stored.source)
    style = 'body{font:14px/1.5 system-ui,sans-serif;margin:12px;color:#243142;background:#f8fafc}article{border:1px solid #cbd5e1;background:white;border-radius:8px;padding:12px}p{margin:0 0 8px}#dom-target{padding:8px;border:1px solid #cbd5e1;border-radius:5px}#dom-target[data-executed=yes]{background:#fef3c7;border-color:#d97706;color:#92400e}h2{font-size:18px;margin:0 0 8px}button{margin-top:10px;padding:8px 12px;border:1px solid #94a3b8;border-radius:5px;background:#e2e8f0;color:#334155}button:disabled{background:#fef3c7;border-color:#d97706;color:#92400e}details{margin-top:10px}pre{white-space:pre-wrap;overflow-wrap:anywhere;margin:10px 0 0;font:13px/1.5 monospace}'
    scene = community and kind in ('fixture-v2', 'integrity-v2')
    workbench = community and kind == 'fixture'
    if community and kind == 'integrity':
        review_markup = ('<p>Bản sao bình luận kiểm thử · sandbox không gửi request</p>'
                         '<h2 id="preview-title">Bình luận của người đọc</h2>'
                         '<div id="dom-target">Nội dung trước thực thi</div>'
                         '<button type="button" id="preview-action" disabled>Nút minh họa</button>'
                         '<p>Thay đổi trong khung này chưa phải thay đổi dữ liệu lưu trữ.</p>')
    elif workbench:
        style += '[hidden]{display:none!important}.methods{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0}.methods button{margin:0;font-weight:600}.endpoint{padding:10px;border:1px solid #cbd5e1;border-radius:5px;margin:10px 0}.muted{color:#64748b;font-size:12px}article{max-width:760px;margin:auto;padding:16px}'
        review_markup = ('<p class="muted">Bản sao giao diện HTTP · sandbox · không gửi request thật</p>'
                         '<h2 id="preview-title">Ứng dụng xử lý dữ liệu</h2>'
                         '<div class="methods" id="preview-methods">' + ''.join(
                             '<button type="button" id="method-' + method.lower() + '">' + method + '</button>' for method in METHODS) + '</div>'
                         '<div class="endpoint">Endpoint: /api/research/items/</div>'
                         '<div id="dom-target">Sẵn sàng gửi yêu cầu</div>'
                         '<button type="button" id="preview-action">Gửi yêu cầu</button>'
                         '<p class="muted">Các nút minh họa không điều khiển ứng dụng chính.</p>')
    elif scene:
        style += '.lab-label{font-size:12px;color:#475569;border-bottom:1px solid #e2e8f0;padding-bottom:8px;margin-bottom:12px}.review-meta{display:flex;align-items:center;gap:12px;flex-wrap:wrap;color:#475569;margin:8px 0 12px}.rating{font-size:16px;font-weight:700;color:#92400e}.product{font-weight:600;color:#334155}.notice{padding:10px 12px;border:1px solid #d97706;background:#fff7ed;color:#9a3412;border-radius:6px;margin:10px 0}.notice[hidden]{display:none}.review-actions{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:12px}.review-actions button{margin:0}.muted{font-size:12px;color:#64748b;margin-top:10px}article{max-width:760px;margin:auto;padding:16px}#dom-target{padding:12px;min-height:48px}details{border-top:1px solid #e2e8f0;padding-top:8px}'
        review_markup = (
            '<p class="lab-label">Bản xem thử cô lập · Dữ liệu đánh giá minh họa · Bình luận #' + str(pk) + '</p>'
            '<p class="product">Bàn phím không dây – sản phẩm thực nghiệm</p>'
            '<h2 id="preview-title">Đánh giá bàn phím</h2>'
            '<div class="review-meta"><span>Điểm đánh giá: <strong class="rating" id="preview-rating">4/5</strong></span>'
            '<span>Lượt hữu ích: <strong id="preview-votes">12</strong></span></div>'
            '<div id="dom-target">Bàn phím gõ êm, kết nối ổn định. Tôi khuyên dùng.</div>'
            '<p id="preview-notice" class="notice" hidden></p>'
            '<div class="review-actions"><button id="preview-action" type="button">Phản hồi</button></div>'
            '<p class="muted">Các thông tin và nút trong bản xem thử chỉ là dữ liệu minh họa, không tác động tài khoản hoặc bình luận thật.</p>'
        )
    else:
        review_markup = ('<p>Quan sát bình luận trong vùng cô lập</p>'
                         '<h2 id="preview-title">Bình luận sản phẩm (bản xem thử)</h2><div id="dom-target">' + escape(DOM_ORIGINAL) + '</div>'
                         '<button id="preview-action" type="button">Trạng thái ban đầu</button>')
    # Observation is identical for both modes; it reads actual DOM after the browser parses the comment.
    # It neither executes the stored source nor infers execution from a server-side flag.
    report = (
        'const target=document.getElementById("dom-target");'
        'parent.postMessage({lab:"stored-comment",run:' + json.dumps(run) +
        ',id:' + str(pk) + ',mode:' + json.dumps(mode) +
        ',executed:target.dataset.executed==="yes",dom:target.textContent' + (',visual:{title:document.getElementById("preview-title").textContent,button:document.getElementById("preview-action").textContent,disabled:document.getElementById("preview-action").disabled,color:getComputedStyle(target).backgroundColor}' if community else '') +
        (',review:{rating:document.getElementById("preview-rating").textContent,votes:document.getElementById("preview-votes").textContent,notice:document.getElementById("preview-notice").textContent,noticeVisible:!document.getElementById("preview-notice").hidden&&getComputedStyle(document.getElementById("preview-notice")).display!=="none"}' if scene else '') + (',workbench:{methods:Array.from(document.querySelectorAll("#preview-methods button")).filter(b=>!b.hidden&&getComputedStyle(b).display!=="none").map(b=>b.textContent).join(", ")}' if workbench else '') + '},"*");'
    )
    html = (
        '<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>Bình luận</title><style>' +
        style + '</style></head><body><article>' + review_markup +
        '<details><summary>Nguồn bình luận lưu trong SQLite</summary><pre id="comment-source">' +
        content + '</pre></details></article><script>' + report + '</script></body></html>'
    )
    hashes = script_hash(report) + (' ' + script_hash(active_script) if active else '')
    response = HttpResponse(html, content_type='text/html; charset=utf-8')
    response['Content-Security-Policy'] = (
        "sandbox allow-scripts; default-src 'none'; script-src " + hashes +
        "; style-src " + script_hash(style) +
        "; connect-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors 'self'"
    )
    response['Referrer-Policy'] = 'no-referrer'
    response['Cache-Control'] = 'no-store'
    return response
