# Kiểm chứng Mức 1/2 — 10/12/2026

> Lượt kiểm thử UI tiếp nối: xem [biên bản năm role](BROWSER_ROLE_VERIFICATION.md). Phần hạn chế browser dưới đây là trạng thái của lượt trước; đã được bổ sung kết quả trong biên bản mới.

## Repo và bảo toàn công việc

Checkout trực tiếp: `C:\Users\LENOVO\Documents\ChatGPT\Lập trình KB\HTTP-Data-Processing-Lab`. Branch `develop`, HEAD `749bde7` (`749bde72d5a921107b59dcc3313112ff111e2f49` theo biên bản trước). Một worktree local. Origin cấu hình `https://github.com/NguyenThanhTuan-AT/HTTP-Data-Processing-Lab.git`; không fetch nên không xác nhận trạng thái GitHub hiện tại.

Working tree có nhiều thay đổi auth/RBAC/MVP chưa commit từ trước. Đã giữ chúng, tiếp tục sửa có mục tiêu. Không checkout/reset/stash/commit/push/PR. Biên bản MVP_VERIFICATION là kết quả lượt trước, không thay thế kết quả lần này.

## Kiểm tra server và template

Đã đọc tiến trình Windows (cần quyền đọc ngoài môi trường hạn chế): có nhiều tiến trình runserver/reloader cổng 8000, socket thực tế thuộc PID 17080 ở thời điểm kiểm tra. Không dừng tiến trình nào của người dùng. Command line dùng `manage.py` tương đối nên riêng command line chưa chứng minh được working directory.

Kiểm chứng trực tiếp `http://127.0.0.1:8000/` trả 200 và có giới thiệu Mức 1/2; SHA-256 nội dung `/static/js/practice.js` và `/static/js/login.js` khớp file checkout này. Django shell xác nhận BASE_DIR đúng repo local và template lấy từ `templates/home.html`, `templates/webui/practice.html` của repo. Đây là bằng chứng server đang phục vụ nội dung mới, không suy từ GitHub. Chưa kiểm tra mọi trang đăng nhập trên server dữ liệu thật.

## Checklist trước/sau

| Mức | Hạng mục | Trước lượt này | Sau và bằng chứng |
|---|---|---|---|
| 1 | Authentication, JWT riêng/browser CSRF, 5 role | Đã có trong working tree | Giữ thiết kế, full suite PASS |
| 1 | Ngang cấp, Owner, backend permissions | Đã có policy/test | Full suite PASS, không mở quyền mới |
| 1 | User Playground và CRUD theo owner | Đã có MVP | Test CRUD/isolation PASS, HTTP thật PASS |
| 1 | Inspector status/headers/body/latency | Có nhưng response token chưa che | Che access/refresh/password/token/cookie/secret và body JSON request; JS regression PASS |
| 1 | Monitoring dashboard/log metadata | Đã có | Giữ dashboard; practice monitoring có status mục tiêu riêng wrapper HTTP |
| 1 | Fuzzing allowlist có expected/actual | Đã có 6 ca validation | Suite bounded, không ngoài mạng; tests/HTTP PASS |
| 1 | Stored XSS/phòng vệ cô lập | Chỉ marker và scriptless render | Marker session riêng, đọc lại payload cố định; hai khung trước/sau và kiểm chứng DOM thực tế PASS |
| 1 | Kiểm thử hệ thống | Biên bản cũ 84 test | Lần này 87/87 backend PASS, 195.123s |
| 2 | Reflected XSS | Minh họa scriptless | Phản hồi payload cố định, trước chạy/sau escape không chạy; Edge PASS |
| 2 | Rate limiting riêng | 5/min/User, suite 8 | Tests/HTTP PASS, budget không cho tải lớn |
| 2 | Lịch sử cá nhân/OAC | Đã có, retention 200 | Owner scope và không lộ body/header kiểm thử PASS |
| 2 | Hướng dẫn trong lab, Guest/sidebar | Guest chủ yếu bảng API | Thêm giới thiệu, hướng dẫn công khai, link role vào từng phần lab/lịch sử |
| 2 | Security events | Chỉ gộp kind/status | Đếm SecurityAudit.action riêng; by_status không suy diễn tấn công; simulated_security_statuses tách riêng |
| UX | Sai tên/sai mật khẩu | Invalid credentials; password còn khi lỗi | Cùng thông báo tiếng Việt; giữ username, xóa password, khôi phục nút; test sai username/sai password/đúng đều PASS |

Stored demo lưu marker trong session, không tạo bảng payload tùy ý. Đọc lại marker sinh lại đúng payload giả; kết thúc phiên sẽ hết stored demo. Đây là minh họa có chủ đích cho môi trường local, không kho HTML của người dùng.

## Ma trận quyền

| Chức năng | Guest | User | Admin | Super Admin | Owner |
|---|---|---|---|---|---|
| Giới thiệu/hướng dẫn cơ bản | Có | Có | Có | Có | Có |
| Playground, fuzzing, XSS, rate | Đăng nhập | Có | Có | Có | Có |
| CRUD/lịch sử | Không | Chỉ của mình | Chỉ của mình | Chỉ của mình | Chỉ của mình |
| Dashboard/practice monitoring | Không | Không | Có | Có | Có |
| Danh sách User/API xóa | Không | Không | User cấp dưới | User cấp dưới | User cấp dưới |
| Django Admin | Không | Không | Không | Có | Có |
| Quản trị bằng Django Admin | Không | Không | Không | Cấp dưới, không cấp Super Admin | Cấp dưới gồm Super Admin |
| Tự đổi cấp/vô hiệu hóa mình hoặc quản trị ngang cấp | Không | Không | Không | Không | Không |

User API đăng ký public luôn tạo tài khoản thường. Owner được bảo vệ bằng constraint và policy hiện tại, không tự cấp Owner trong lượt này. Frontend chỉ điều hướng; backend mới quyết định quyền.

## Kiểm thử thực tế

- `manage.py test --noinput`: 87 test, OK, 195.123s, database test riêng, không dùng dữ liệu SQLite thật.
- `manage.py test security_lab.test_practice --noinput -v 2`: 12 test, OK, 5.914s. Bao gồm CSRF, isolation, allowlist/SSRF, không log bí mật, rate, XSS cố định, security audit và hai lỗi đăng nhập cùng thông báo.
- `manage.py check`: 0 issues. `makemigrations --check --dry-run`: No changes detected. `migrate --plan`: No planned migration operations.
- `node scripts/test_auth_ui.cjs`: PASS; thêm kiểm tra che bí mật lồng nhau/mảng. `node scripts/test_login_ui.cjs`: PASS cho success/failure, giữ username/xóa password.
- `node --check static/js/practice.js`, `node --check static/js/inspector.js`: PASS. `git diff --check`: PASS.
- `scripts/verify_practice_http.py`: PASS sau khi cho phép loopback; DB/tài khoản giả, server cổng tạm, dừng đúng process do script tạo. Lần đầu trong môi trường hạn chế timeout chờ loopback, không phải kết quả PASS.
- Edge headless trên fixture sinh từ `xss_demo`: PASS `before executes; escaped after does not`, exit 0; bằng chứng `.verification/xss-browser-result2.html`. Hai iframe không có allow-same-origin, CSP chặn mạng/form/base; script chỉ đánh dấu DOM giả. Chưa chạy trọn luồng click UI bằng browser trên mọi role.
- SQLite nguồn: integrity_check OK. `scripts/verify_practice_migration.py`: PASS trên bản sao online; giữ nguyên hàng account/log/token/LabEntry và cả PracticeData/PracticeEvent hiện có; SHA-256 file nguồn không đổi trong lần kiểm chứng. Không áp dụng migration nào vào DB nguồn lần này.

## File thay đổi trong lượt tiếp nối này

`authentication/browser.py`: Việt hóa lỗi xác thực chung và throttle.
`static/js/login.js`: xóa password trong finally, giữ username.
`static/js/app.js`, `static/js/inspector.js`: lọc bí mật trong request/response hiển thị; token thực nghiệm vẫn chỉ trong memory theo thiết kế cũ.
`templates/home.html`, `templates/base.html`: Guest introduction/hướng dẫn và sidebar.
`security_lab/practice.py`: XSS tài liệu cố định trước/sau + nonce/CSP; thống kê audit thật riêng HTTP status.
`static/js/practice.js`, `templates/webui/practice.html`: hai khung XSS, kiểm message source/origin/challenge, PASS/FAIL theo kết quả quan sát; link từng lab.
`security_lab/test_practice.py`: thêm ba regression và điều chỉnh test payload có nonce.
`scripts/test_login_ui.cjs` (mới), `scripts/test_auth_ui.cjs`: regression giao diện/che bí mật.
`scripts/verify_practice_http.py`: kiểm tra sandbox mới.
`scripts/verify_practice_migration.py`: chấp nhận và bảo toàn dữ liệu thực hành hiện có.
`README.md`, `docs/MVP_PRACTICE.md`, `docs/LEVEL2_VERIFICATION.md` (mới): hướng dẫn/trạng thái/kết quả.

Danh sách trên là phần tác động lượt này; `git status` còn nhiều file từ các lượt trước. Không gộp chúng thành thay đổi mới của riêng lượt này.

## Chạy đúng bản Windows

```powershell
Set-Location "$HOME\Documents\ChatGPT\Lập trình KB\HTTP-Data-Processing-Lab"
..\.venv\Scripts\python.exe -X utf8 manage.py check
..\.venv\Scripts\python.exe -X utf8 manage.py migrate --plan
# Nếu server 8000 vẫn chạy, dùng ngay http://127.0.0.1:8000/ và Ctrl+F5.
# Chỉ khởi động khi cần, không dừng tiến trình khác:
..\.venv\Scripts\python.exe -X utf8 manage.py runserver 127.0.0.1:8001
```

Mở `/` xem giới thiệu, đăng nhập tài khoản test do nhóm quản lý, rồi `/playground/`. User gửi request → backend xử lý dữ liệu riêng → xem response/lịch sử → Admin xem thống kê thực hành hoặc Dashboard. Không nhập token thật vào lab. Không cần migrate lại khi plan trống. Nếu plan có thay đổi ở checkout khác: backup tên mới, verify bản sao, xem plan trước khi migrate.

## Giới hạn và phần chưa kiểm chứng

Không có blocker đối với phạm vi Mức 1/2 local đã kiểm thử. Chưa kiểm thử toàn bộ thao tác bằng trình duyệt trên từng role hoặc giao diện responsive; không tuyên bố browser E2E toàn hệ thống. Đã có browser execution test XSS và HTTP smoke riêng. Rate cache LocMem chỉ đúng cho một process, reset khi restart; nhiều worker cần cache chung và thiết kế vận hành riêng. Dispatch mục tiêu là in-process DRF, latency không phải RTT; middleware ghi wrapper, PracticeEvent ghi status mục tiêu. SecurityAudit phản ánh hành động được audit, không tự phát hiện tấn công từ 4xx và không phải WAF.

Không triển khai Mức 3, LMS, thi/chấm điểm, AI, WAF hoặc scan bên ngoài. Chưa commit/push/PR.
