# API Contract

MVP v0.5.0 cục bộ bổ sung `/api/practice/`: [hợp đồng, ví dụ, quyền và giới hạn](MVP_PRACTICE.md). Các API tài khoản/xác thực bên dưới giữ thiết kế v0.4.1.

Phiên bản hiện tại: `v0.4.1` (bản sửa cục bộ, chưa commit), JSON UTF-8, trailing slash bắt buộc; base local `http://127.0.0.1:8000`. ID là integer, thời gian ISO 8601 UTC, `duration_ms` là số không âm.

Xác thực REST API: JWT `Authorization: Bearer <access>` cho Inspector/Postman, hoặc BrowserIdentity cookie + Django CSRF cho web. Header Authorization có mặt thì không fallback cookie khi JWT không hợp lệ. Xem [v0.4.1](V0_4_1_SECURITY.md). JWT mặc định SimpleJWT: access 5 phút, refresh 1 ngày; hỗ trợ thu hồi refresh token qua `POST /api/logout/` (token blacklist). `POST /api/login/` áp dụng `ScopedRateThrottle` (`login`, mặc định `30/min`) trả `429 Too Many Requests` kèm `Retry-After`. User inactive không đăng nhập và không làm mới token được. Admin là `is_staff=true`, Super Admin là `is_staff=true` và `is_superuser=true`; không có API tự nâng quyền. Phiên trình duyệt SSO giữa ứng dụng chính và Django Admin được quản lý qua `/api/browser-session/` bằng cookie HttpOnly `http_lab_browser` + CSRF + Django Session (không chấp nhận Bearer token trên `/admin/`).

| Method | Endpoint | Quyền | Input | Thành công |
|---|---|---|---|---|
| POST | /api/user/ | Public | username, email, password; fullname tùy chọn | 201: id, username, email, fullname |
| GET | /api/user/?page=1&search=&is_staff= | Admin | page dương, search/is_staff tùy chọn | 200: phân trang User |
| POST | /api/login/ | Public | username, password | 200: access, refresh (429 nếu quá tần suất) |
| POST | /api/token/refresh/ | Refresh JWT hợp lệ | refresh | 200: access (401 nếu đã blacklist hoặc user inactive) |
| POST | /api/logout/ | User | refresh | 200: blacklist refresh cùng chủ sở hữu; không đổi phiên web/admin |
| GET | /api/browser-session/ | Public (cookie) | — | 200: `{user, version}` (cấp/đọc `BrowserIdentity` + CSRF cookie) |
| POST | /api/browser-session/ | Public (CSRF + cookie, throttle login) | username, password, version, next (tùy chọn) | 200: `{user, version, next}` (tạo/rotate phiên web; SSO `/admin/` cho Owner/Super Admin) |
| DELETE | /api/browser-session/ | Public (CSRF + cookie) | version | 200: `{detail, version}` (thu hồi phiên trình duyệt & xóa Django session liên kết; JWT độc lập không đổi) |
| GET | /api/update-profile/ | User | — | 200: User hiện tại |
| PUT | /api/update-profile/ | User | email bắt buộc; fullname/avatar/cover_image tùy chọn | 200: User hiện tại |
| PATCH | /api/update-profile/ | User | một phần email/fullname/avatar/cover_image | 200: User hiện tại |
| DELETE | /api/user/{id}/ | Admin | id user thường | 204: không body (403 nếu tự xóa chính mình hoặc xóa admin/superuser) |
| GET | /api/monitoring/logs/?page=1&method=&status_code=&route= | Admin | page, bộ lọc tùy chọn | 200: phân trang HttpLog |
| GET | /api/monitoring/logs/export/ | Admin | bộ lọc method/status_code/route tùy chọn | 200: `text/csv` (Content-Disposition) |
| GET | /api/monitoring/stats/ | Admin | — | 200: thống kê |
| POST | /api/monitoring/prune/ | Admin | max_rows, max_age_days tùy chọn | 200: deleted, remaining |
| GET | /lab/ | Admin | — | 200: trạng thái Security Lab |
| GET/POST | /lab/entries/ | Admin | author_alias, content | 200/201: danh sách hoặc tạo bản ghi giả |
| POST | /lab/reset/ | Admin | — | 200: khôi phục dữ liệu mẫu |
| GET | /lab/render/ | Admin (Session/Bearer) + Local | mode=safe (mặc định) hoặc mode=unsafe&confirm=local; theme=light\|dark | 200 HTML (`Cache-Control: no-store`); 403 nếu chưa xác thực admin hoặc gọi unsafe từ ngoài loopback |

User response: `{id, username, email, fullname, avatar, cover_image, is_staff, is_superuser, is_active, is_owner}`. Không trả password. Profile không cho sửa `id`, `username`, `is_staff`, `is_superuser`, `is_active`, `is_owner`; DRF bỏ qua read-only và trường lạ, không dùng chúng để đổi quyền. Email unique theo giá trị SQLite (không cam kết unique không phân biệt hoa/thường). Username theo validator mặc định Django; fullname ≤100, URL ≤200 ký tự. Password tối thiểu 8 ký tự, qua validator Django, chỉ lưu hash.

Phân trang: `{count: 1, next: null, previous: null, results: [...]}`; 20 dòng/trang. HttpLog: `{id, created_at, method, route, status_code, duration_ms}`. `route` là pattern URL, không phải URL thô/query. Monitoring tự loại request `/api/monitoring/` và `/api/browser-session/` khỏi log và áp dụng retention mặc định giữ tối đa 5000 bản ghi / 30 ngày (tự động cắt gọn mỗi 200 request, hoặc chạy thủ công qua `/api/monitoring/prune/` và `manage.py prune_http_logs`).

Stats ví dụ hình dạng, không phải số liệu đã đo: `{count: 2, average_duration_ms: 4.5, by_method: [{method: 'GET', count: 2}], by_status: [{status_code: 200, count: 2}]}`. Khi rỗng: count=0, average=0, hai mảng rỗng.

## Lỗi

- 400: JSON sai hoặc validation; dạng `{field: [message]}` hoặc `{detail: message}`. Password validator có thể trả `non_field_errors`. Không phụ thuộc chuỗi thông báo dịch.
- 401: thiếu/sai/hết hạn JWT, login sai, refresh sai, hoặc phiên web thiếu/hết hạn/bị thu hồi. Dạng `{detail: message}`; JWT có thể thêm code/messages.
- 403: user không có quyền admin; non-superuser truy cập `/admin/`; gửi Bearer token vào `/admin/`; admin tự xóa chính mình hoặc xóa admin/superuser; thiếu/sai CSRF cho endpoint dùng cookie; gọi `/lab/render/?mode=unsafe` từ ngoài loopback.
- 404: id không tồn tại, trang không tồn tại; route ngoài API có thể trả HTML 404 mặc định Django.
- 405: method không hỗ trợ (sau kiểm tra auth/permission; vd `POST /admin/login/`, `GET /admin/logout/`).
- 409: xung đột phiên bản phiên trình duyệt (`version` cũ hoặc thiếu `version` khi gọi `POST/DELETE /api/browser-session/`).
- 429: vượt giới hạn tần suất `POST /api/login/` (`ScopedRateThrottle`, kèm header `Retry-After`).
- 500: lỗi ngoài dự kiến, không phải thành công.
- 503: SSO chưa sẵn sàng do chưa chạy migration cho ứng dụng `authentication`.
- HTTP headers bổ sung: `GZipMiddleware` (`Content-Encoding: gzip` khi client gửi `Accept-Encoding: gzip`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, `Cache-Control: no-store` trên các trang/endpoint nhạy cảm có xác thực.

## Ma trận quyền và tích hợp

- **Guest:** xem Bảng API (`/`), Cài đặt giao diện (`/settings/`), đăng ký, đăng nhập và làm mới token bằng refresh token hợp lệ.
- **User:** truy cập Hồ sơ cá nhân (`/profile/`) và HTTP Inspector (`/inspector/`, allowlist nội bộ theo đúng quyền tài khoản).
- **Admin (`is_staff=true`):** toàn bộ quyền User + Dashboard Monitoring (`/dashboard/`), Quản lý người dùng (`/users/`, xóa user thường), Security Lab (`/security-lab/`, `/lab/*`).
- **Super Admin (`is_staff=true` & `is_superuser=true`):** toàn bộ quyền Admin + Django Admin (`/admin/`) qua SSO thống nhất; trong Django Admin không được tự xóa, tự khóa (`is_active`) hoặc tự hạ quyền (`is_staff`, `is_superuser`) chính mình và không được sửa/xóa bản ghi `HttpLog`.
- **System Owner (`is_owner=true`):** cấp cao nhất, tối đa một tài khoản; chỉ Owner được cấp/thu hồi Super Admin. Quản trị target yêu cầu actor cao hơn target và cấp mới thấp hơn actor; không tự xóa/khóa/hạ quyền. Không cấp Owner qua web.
- Backend luôn kiểm tra quyền độc lập, không phụ thuộc việc ẩn/hiện trên giao diện.

Nếu thêm trường/endpoint, đổi kiểu/schema/status/quyền: cập nhật tài liệu này + test liên quan + review owner trước merge.

## Thử API cục bộ bằng PowerShell

Chạy sau khi cài đặt và khởi động theo README. Các tài khoản dưới đây chỉ là dữ liệu giả minh họa, không phải thông tin đăng nhập dùng chung.

```powershell
$body = @{username='student01'; email='student01@example.com'; fullname='Sinh viên'; password='Lab-Example-9274!'} | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/api/user/ -Method Post -ContentType application/json -Body $body
$login = @{username='student01'; password='Lab-Example-9274!'} | ConvertTo-Json
$tokens = Invoke-RestMethod http://127.0.0.1:8000/api/login/ -Method Post -ContentType application/json -Body $login
$headers = @{Authorization="Bearer $($tokens.access)"}
Invoke-RestMethod http://127.0.0.1:8000/api/update-profile/ -Headers $headers
```

Đây là dữ liệu minh họa cho máy cục bộ, không phải kết quả thực nghiệm. Lần đăng ký thứ hai cùng dữ liệu phải trả 400.
