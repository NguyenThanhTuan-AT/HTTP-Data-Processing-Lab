# Biên bản triển khai MVP ngày 10/12/2026

## Audit trước triển khai

Truy cập trực tiếp repo Windows `~/Documents/ChatGPT/Lập trình KB/HTTP-Data-Processing-Lab`, branch `develop`, HEAD `749bde72d5a921107b59dcc3313112ff111e2f49`. Local main/origin-main tại `e3b1610`, local develop/origin-develop tại `749bde7`; develop có 3 commit hơn main. Đây là refs đã có local, không fetch/không xác nhận remote mới nhất. Không pull, checkout/reset, commit, push hoặc PR.

Working tree ban đầu đã có 35 file tracked sửa và 11 file untracked liên quan v0.4.1 (auth/RBAC/Owner/session/tài liệu/script). Không coi chúng là thay đổi của lượt này; giữ nguyên. Chỉ thêm nội dung có mục tiêu vào README/các docs đang sửa, không thay lại mã xác thực, account policy, script hoặc JS cũ của teammate.

Đã đọc mã routes/settings, account model/policy liên quan, BrowserOrJWTAuthentication/page_access, Inspector UI, Security Lab và monitoring. Có sẵn auth/RBAC năm cấp, đồng bộ web/admin, Inspector API nội bộ, Dashboard method/status/latency/logs, LabEntry synthetic và XSS preview Admin. Khoảng thiếu: User chưa có luồng CRUD giả cách ly, fuzzing/security/rate suite, lịch sử lưu riêng và giám sát suite. Tận dụng những phần đã có, không viết lại ứng dụng.

## File sửa trong lượt này

| File | Thay đổi |
|---|---|
| `security_lab/practice.py` (mới) | CRUD dữ liệu giả, validation, dispatch allowlist, suite, budget, history, monitoring, XSS cố định và page view |
| `security_lab/practice_models.py` (mới) | PracticeData và PracticeEvent |
| `security_lab/models.py` | Import đăng ký hai model mới, giữ LabEntry |
| `security_lab/migrations/0002_practicedata_practiceevent.py` (mới) | Migration chỉ thêm hai bảng |
| `security_lab/practice_urls.py` (mới) | Chín endpoint API thực hành |
| `config/urls.py` | Mount `/api/practice/` |
| `webui/urls.py` | Mount `/playground/` |
| `templates/base.html` | Link Playground cho User đã xác thực |
| `templates/webui/practice.html` (mới) | Form, hướng dẫn tích hợp, response, suites, XSS, history và admin monitoring |
| `static/js/practice.js` (mới) | Dùng HttpLab.apiRequest hiện có với cookie/CSRF, render textContent, iframe scriptless và khóa thao tác đồng thời |
| `security_lab/test_practice.py` (mới) | 9 test hồi quy thực hành và cách ly/quyền/CSRF |
| `scripts/verify_practice_migration.py` (mới) | Online copy DB nguồn, migrate copy, so sánh dữ liệu cũ, integrity và SHA-256 nguồn |
| `scripts/verify_practice_http.py` (mới) | Server loopback/cổng tạm, DB/tài khoản giả, HTTP thực tế; dừng đúng process do script tạo |
| `README.md` | Chức năng MVP, link hướng dẫn/biên bản, lệnh Windows chạy local |
| `docs/API_CONTRACT.md` | Dẫn hợp đồng API thực hành |
| `docs/ARCHITECTURE.md` | Luồng dispatch, metadata và giới hạn |
| `docs/DATABASE_SCHEMA.md` | Hai bảng mới và retention |
| `docs/TEST_PLAN.md` | Kết quả mới và liên kết kiểm chứng |
| `docs/CHANGELOG.md` | Mục MVP v0.5.0 local |
| `docs/MVP_PRACTICE.md` (mới) | Chức năng, thực hành, API, migration và hạn chế |
| `docs/MVP_VERIFICATION.md` (mới) | Biên bản này |

## Kiểm thử mã nguồn

| Kiểm tra | Kết quả |
|---|---|
| Baseline `manage.py test --noinput` trước sửa | **75/75 PASS**, 177.148s |
| `manage.py test security_lab.test_practice --noinput` | **9/9 PASS**, 3.193s |
| Full `manage.py test --noinput` sau triển khai | **84/84 PASS**, 176.791s, DB test riêng |
| `manage.py check` | PASS, 0 issues |
| `manage.py makemigrations --check --dry-run` | PASS, No changes detected |
| `node scripts/test_auth_ui.cjs` | PASS, cookie/CSRF, memory-only test JWT, không refresh/revoke web ngầm |
| `node --check static/js/practice.js` | PASS |
| `git diff --check` | PASS |

Chín test mới bao phủ CRUD đúng semantics; User không xem/sửa/xóa tài nguyên người khác; validation/malformed JSON/Content-Type; block URL ngoài/account/reset, header credential và CRLF; expected/actual suites, giới hạn số lượng/budget và 429; log không có body/header bí mật; history owner scope/retention; guest/JWT sai/monitoring permission; XSS payload cố định/session marker theo owner; cookie web+CSRF và thu hồi phiên khi inactive. Full suite giữ các kiểm thử Owner/ngang cấp/backend permission/session/admin hiện có.

## HTTP local thực tế

`python scripts/verify_practice_http.py` — **PASS**: database mới tạm, account giả, cookie+CSRF, GET template/JS asset, POST/PATCH/DELETE qua Execute, fuzzing/security/rate, lưu/đọc stored marker, User bị chặn monitoring, thay quyền làm mất hiệu lực cookie, đăng nhập lại với Admin xem được monitoring.

Lần chạy trong môi trường giới hạn bị timeout khi kết nối loopback; đã chạy lại với quyền cho phép và PASS. Không sửa policy ứng dụng để vượt giới hạn. Script dùng ProxyHandler rỗng cho loopback, giới hạn chờ sẵn sàng 20s, chỉ dừng server do chính nó tạo và đóng DB trước cleanup Windows. Không truy cập máy chủ ngoài, không dừng server của teammate. Chưa kiểm tra trang mới bằng trình duyệt thật hoặc benchmark tải sản xuất.

## Migration và dữ liệu

`python scripts/verify_practice_migration.py` — **PASS** trên bản sao online trước khi migrate nguồn: migration chạy, integrity_check OK, tài khoản/log/LabEntry/token cũ khớp từng giá trị, SHA-256 DB nguồn không đổi. Lượt đầu phát hiện kết nối sqlite chưa đóng làm cleanup Windows lỗi; đã sửa dùng contextlib.closing và chạy lại PASS.

Sau khi verify copy, tạo backup `.verification/pre-practice-20261210.sqlite3`, xác nhận integrity_check OK. Script backup cũ in đường dẫn Unicode bị lỗi console cp1252 sau khi đã backup xong; file backup được kiểm chứng độc lập trước khi dùng. Lệnh README dùng `-X utf8` để tránh lỗi in này; không sửa script backup đang thuộc công việc có trước.

Xem plan DB thật: chỉ `security_lab.0002` với CreateModel PracticeData/PracticeEvent. Đã chạy `manage.py migrate security_lab --noinput` **PASS** trên DB local. Đối chiếu backup: toàn bộ hàng/cột cũ của **15 bảng** còn nguyên. Django tự thêm **2 content type, 8 auth permission** cho model mới; đó là metadata mong đợi của post_migrate. DB integrity_check OK. Không tạo tài khoản hoặc Owner, không chạy reset, không xóa tài khoản/log/token hay thu hồi phiên cũ. Hash file DB thay đổi sau khi thêm schema đúng kế hoạch; không tuyên bố hash giữ nguyên sau migration thật.

## Chạy lại và giới hạn

Từ repo, dùng interpreter `../.venv/Scripts/python.exe` hiện có hoặc Python môi trường đã cài requirements. Chạy `manage.py runserver 127.0.0.1:8000` (chọn cổng khác nếu bận), đăng nhập qua UI rồi mở `/playground/`. DB checkout này đã migrate; backup được giữ trong `.verification/` ngoài Git.

MVP đã triển khai và kiểm chứng local, chưa commit/push/publish. Giới hạn: cache rate mặc định chỉ một process, suite cố định, query presets, UI JSON đơn giản; stored XSS chỉ marker phiên/payload cố định, không thực thi script. Dispatch nội bộ bỏ qua HTTP middleware vòng hai và time_ms không phải RTT mạng; dùng PracticeEvent để xem status mục tiêu. JWT/current identity không thay thế kiểm thử session/refresh/logout trong full suite. Xem [hướng dẫn chức năng và migration](MVP_PRACTICE.md) trước khi triển khai sang máy thành viên khác.
