# Triển khai giao diện và hướng dẫn HTTP Lab

Ngày: 10/12/2026 (Asia/Saigon).

## Trạng thái repo và bảo toàn công việc hiện có

Repo Windows: `~/Documents/ChatGPT/Lập trình KB/HTTP-Data-Processing-Lab`.
Worktree hiện hữu, branch `develop`, HEAD lúc bắt đầu `749bde7`. Có 43 file tracked đã thay đổi cùng nhiều file untracked của các đợt trước. Không reset, checkout, stash, commit, push hoặc tạo PR. Đã đọc các phần UI và backend liên quan trước khi chỉnh; các thay đổi được bổ sung trên working tree đó.

Không sửa engine API practice, models, migration, policy/RBAC, authentication API, JWT/session implementation, monitoring backend hay cấu hình sandbox. `authentication/browser.py` chỉ bổ sung **các URL UI cố định** vào safe_next để đăng nhập quay lại đúng bài; kiểm tra chặn URL ngoài vẫn PASS. Không chạy migrate trên DB đang dùng. UI browser chạy với DB fixture riêng `.verification/ui-redesign/browser-test.sqlite3`; không tạo User/Owner hoặc dữ liệu thực hành vào db.sqlite3 chính.

## Thay đổi

1. Sidebar: Trang chủ, Hướng dẫn; menu cha Giao thức HTTP/Bảo mật HTTP/Quản trị; tài khoản theo danh tính đã xác minh bằng engine phiên hiện hữu. details/summary hỗ trợ bàn phím; mobile toggle, Escape và click ngoài; skip link; active và menu cha mở theo route; breadcrumb theo tiêu đề trang.
2. Trang chủ: giới thiệu, bắt đầu, thẻ công cụ và lộ trình. Danh mục API chuyển sang Inspector, không nằm trên Trang chủ.
3. Hướng dẫn tiếng Việt: HTTP/client/server, request/response, API/endpoint, method/header/query/body/JSON, xử lý dữ liệu/CRUD, mã trạng thái, cookie/session/JWT/RBAC, XSS, rate limiting. Mỗi chương có khái niệm, nguyên lý, ví dụ, thao tác và giải thích.
4. Playground: giải thích method, mẫu theo method/endpoint thật, status/headers/body/time. GET/DELETE để body trống, PATCH mẫu một trường. Không thay đổi allowlist API.
5. Inspector: tổng quan, hướng dẫn, giải thích và danh mục API; native select cho bàn phím, mô tả endpoint hiện rõ. Mặc định GET hồ sơ thay vì POST đăng ký. Giữ engine gửi request hiện có, JWT thử nghiệm tách biệt với phiên UI.
6. Các route bài học riêng dùng chung practice.js/template, chỉ hiện panel tương ứng: Fuzzing, Rate Limiting, Stored XSS, Reflected XSS, Xác thực/quyền, Lịch sử. Không mở tab trình duyệt khi điều hướng.
7. Fuzzing/rate/security hiển thị bảng Expected/Actual/PASS/FAIL bằng textContent, JSON nằm trong details. Lịch sử có bảng và bộ lọc loại/kết quả; chưa đánh giá không coi là FAIL. Không bổ sung body hoặc credentials vào lịch sử.
8. Request Logs tái sử dụng Dashboard, giám sát bảo mật tái sử dụng API monitoring practice có sẵn; audit thực và status giả được giải thích riêng.

## File chỉnh trong đợt này

- `templates/base.html`, `templates/home.html`
- `templates/webui/dashboard.html`, `templates/webui/inspector.html`, `templates/webui/practice.html`
- `static/css/app.css`, `static/js/inspector.js`, `static/js/practice.js`
- `webui/urls.py`, `authentication/browser.py` (chỉ safe_next)
- `README.md`

File mới:

- `templates/webui/api_reference.html`, `templates/webui/guide.html`, `templates/webui/practice_help.html`
- `static/js/navigation.js`
- `webui/learning.py`, `webui/test_learning.py`
- `docs/USER_GUIDE.md`, `docs/UI_REDESIGN_VERIFICATION.md`

Các file practice vốn đã untracked trước đợt này tiếp tục ở trạng thái đó; không được coi là toàn bộ do lần triển khai này tạo.

## Kiểm tra Django và dữ liệu

- `manage.py check`: PASS, 0 issues.
- `manage.py migrate --plan`: No planned migration operations.
- `manage.py makemigrations --check --dry-run`: No changes detected.
- `manage.py test --noinput`: **93 tests PASS**, 246.595 giây; DB test được tạo/hủy tự động.
- Sau chỉnh bảng và native select: `manage.py test webui --noinput`: **8 tests PASS**, 1.264 giây.
- `node scripts/test_auth_ui.cjs`: PASS cookie/CSRF, JWT thử nghiệm trong bộ nhớ, polling, chuyển tài khoản/đăng xuất.
- `node scripts/test_login_ui.cjs`: PASS thành công/thất bại, xóa password, giữ username và phục hồi nút.
- Kiểm tra cú pháp practice.js/navigation.js/inspector.js: PASS. `git diff --check`: PASS.
- Lần chạy đầu 90 test có một lỗi do assertion nội dung Guest ở Trang chủ sau khi viết lại. Đã giữ lại lời giải thích Guest và chạy lại toàn bộ thành 93 PASS; không bỏ test cũ.

## Quyền, route và hồi quy backend

Test mới kiểm tra Guest bị chuyển đăng nhập trên tất cả route protected; User nhận 403 tại route quản trị; Admin/Super Admin/Owner truy cập đúng; active duy nhất/breadcrumb; khóa User thu hồi truy cập; safe_next từ chối URL ngoài. Test hiện có tiếp tục bao phủ CRUD, dữ liệu/lịch sử riêng, allowlist, giới hạn request, CSRF, JWT, phiên, RBAC thứ bậc, sandbox và monitoring.

## Kiểm tra trực tiếp trình duyệt

Server thử riêng tại localhost:8766, DB fixture riêng. Đã kiểm tra:

- Guest chỉ thấy điều hướng công khai; User không thấy nhóm Quản trị; Admin thấy nhóm Quản trị, không thấy Django Admin dành Super/Owner.
- POST Playground: actual 201 với bản ghi giả; body/headers/time hiện đúng.
- Fuzzing: 6 ca PASS; 5 mã 400 và 1 mã 415; bảng so sánh và JSON chi tiết.
- Rate: 8 request PASS; 5 mã 200 rồi 3 mã 429 khi ngân sách mới.
- Stored XSS: lưu và đọc marker; reflected: phản hồi ngay; cả hai xác minh trước chạy/sau escape không chạy → PASS từ postMessage sandbox thực tế.
- Lịch sử: lọc fuzzing + FAIL trả không có kết quả; tài khoản Admin khác không nhận metadata của User trong lịch sử riêng.
- Inspector: native select chọn GET hồ sơ, 401 khi chưa có JWT thử nghiệm (đúng thiết kế), không lấy phiên UI làm JWT.
- Giám sát bảo mật Admin: tải audit thật và simulated status thành công.
- Light/dark; viewport 390×844; menu mở/đóng, Escape cập nhật aria-expanded=false. Menu cha tự mở đúng route con.

Ảnh viewport lưu ở `.verification/ui-redesign/`: home-light.jpg, home-dark.jpg, fuzzing-dark.jpg, mobile-menu.jpg. Full-page screenshot bị timeout ở công cụ trình duyệt nên dùng viewport screenshot. Đây là dữ liệu fixture, không chứa token hay mật khẩu thật.

## Giới hạn và lựa chọn giữ nguyên

- Super Admin/Owner đã kiểm tra bằng Django test client và bộ hồi quy; chưa thao tác tay riêng từng vai trò trên trình duyệt. Chưa có kiểm thử bằng screen reader thật hoặc thiết bị di động vật lý.
- Request Logs dùng lại dashboard engine và màn hình thống kê/log hiện hữu thay vì phát triển thêm backend. Giám sát bảo mật hiện vẫn có JSON chi tiết.
- Stored XSS minh họa bằng marker session và payload cố định, không phải trình soạn/lưu payload tùy ý; giữ đúng giới hạn an toàn hiện có.
- Ngưỡng rate theo mã hiện tại: budget rate-target 5/60 giây; suite 3/60 giây; execute 30/60 giây. Cache local theo tiến trình; không đổi sang distributed throttle.
- Danh mục Inspector có API thay đổi dữ liệu thật; chỉ gửi khi hiểu mô tả. Thực hành dữ liệu giả nên bắt đầu ở Playground.
- Không đối chiếu chính xác từng pixel ảnh nguyên mẫu cũ; triển khai theo cấu trúc, hành vi và nội dung đã duyệt trong yêu cầu và lịch sử tham chiếu.

## Chạy trên Windows

Tại repo:

```powershell
..\.venv\Scripts\python.exe manage.py check
..\.venv\Scripts\python.exe manage.py migrate --plan
..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Mở http://127.0.0.1:8000/ rồi chọn Hướng dẫn sử dụng. Nếu cổng bận, dùng 8001 và giữ nguyên hostname. Khởi động lại server của bạn nếu template cũ đang được cache. Không cần migration mới từ đợt sửa giao diện này.
