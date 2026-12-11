# API Contract

Bộ khung khởi tạo v0.1.0, JSON UTF-8, trailing slash bắt buộc; base local `http://127.0.0.1:8000`. ID là integer, thời gian ISO 8601 UTC, duration_ms là số không âm.

Xác thực: `Authorization: Bearer <access>`. JWT mặc định SimpleJWT: access 5 phút, refresh 1 ngày; hỗ trợ thu hồi refresh token qua `POST /api/logout/` (token blacklist). `POST /api/login/` áp dụng `ScopedRateThrottle` (`login`, mặc định `30/min`) trả `429 Too Many Requests` kèm `Retry-After`. User inactive không đăng nhập được. Admin là `is_staff=true`; không có API tự nâng quyền.

| Method | Endpoint | Quyền | Input | Thành công |
|---|---|---|---|---|
| POST | /api/user/ | Public | username, email, password; fullname tùy chọn | 201: id, username, email, fullname |
| GET | /api/user/?page=1&search=&is_staff= | Admin | page dương, search/is_staff tùy chọn | 200: phân trang User |
| POST | /api/login/ | Public | username, password | 200: access, refresh (429 nếu quá tần suất) |
| POST | /api/token/refresh/ | Refresh JWT hợp lệ | refresh | 200: access (401 nếu đã blacklist) |
| POST | /api/logout/ | User | refresh | 200: thu hồi refresh token |
| GET | /api/update-profile/ | User | — | 200: User hiện tại |
| PUT | /api/update-profile/ | User | email bắt buộc; fullname/avatar/cover_image tùy chọn | 200: User hiện tại |
| PATCH | /api/update-profile/ | User | một phần email/fullname/avatar/cover_image | 200: User hiện tại |
| DELETE | /api/user/{id}/ | Admin | id user thường | 204: không body |
| GET | /api/monitoring/logs/?page=1&method=&status_code=&route= | Admin | page, bộ lọc tùy chọn | 200: phân trang HttpLog |
| GET | /api/monitoring/logs/export/ | Admin | bộ lọc method/status_code/route tùy chọn | 200: `text/csv` (Content-Disposition) |
| GET | /api/monitoring/stats/ | Admin | — | 200: thống kê |
| POST | /api/monitoring/prune/ | Admin | max_rows, max_age_days tùy chọn | 200: deleted, remaining |
| GET | /lab/ | Admin | — | 200: trạng thái Security Lab |
| GET/POST | /lab/entries/ | Admin | author_alias, content | 200/201: danh sách hoặc tạo bản ghi giả |
| POST | /lab/reset/ | Admin | — | 200: khôi phục dữ liệu mẫu |
| GET | /lab/render/ | Local | mode=safe (mặc định) hoặc mode=unsafe&confirm=local | 200 HTML; 403 nếu gọi unsafe từ ngoài loopback |

User response: `{id, username, email, fullname, avatar, cover_image, is_staff, is_active}`. Không trả password. Profile không cho sửa username/is_staff/is_active/id; DRF bỏ qua read-only và trường lạ, không dùng chúng để đổi quyền. Email unique theo giá trị SQLite (không cam kết unique không phân biệt hoa/thường). Username theo validator mặc định Django; fullname ≤100, URL ≤200 ký tự. Password tối thiểu 8 ký tự, qua validator Django, chỉ lưu hash.

Phân trang: `{count: 1, next: null, previous: null, results: [...]}`; 20 dòng/trang. HttpLog: `{id, created_at, method, route, status_code, duration_ms}`. route là pattern URL, không phải URL thô/query. Monitoring tự loại request `/api/monitoring/` khỏi log và áp dụng retention mặc định giữ tối đa 5000 bản ghi / 30 ngày (tự động cắt gọn mỗi 200 request, hoặc chạy thủ công qua `/api/monitoring/prune/` và `manage.py prune_http_logs`).

Stats ví dụ hình dạng, không phải số liệu đã đo: `{count: 2, average_duration_ms: 4.5, by_method: [{method: 'GET', count: 2}], by_status: [{status_code: 200, count: 2}]}`. Khi rỗng: count=0, average=0, hai mảng rỗng.

## Lỗi

- 400: JSON sai hoặc validation; dạng `{field: [message]}` hoặc `{detail: message}`. Password validator có thể trả `non_field_errors`. Không phụ thuộc chuỗi thông báo dịch.
- 401: thiếu/sai/hết hạn JWT, login sai, refresh sai. Dạng `{detail: message}`; JWT có thể thêm code/messages.
- 403: user không có quyền admin; admin xóa admin/superuser.
- 404: id không tồn tại, trang không tồn tại; route ngoài API có thể trả HTML 404 mặc định Django.
- 405: method không hỗ trợ (sau kiểm tra auth/permission).
- 500: lỗi ngoài dự kiến, không phải thành công.
- 429: vượt giới hạn tần suất `POST /api/login/` (`ScopedRateThrottle`, kèm header `Retry-After`).
- HTTP headers bổ sung: `GZipMiddleware` (`Content-Encoding: gzip` khi client gửi `Accept-Encoding: gzip`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`.

## Ma trận quyền và tích hợp

Khách: đăng ký/login/refresh bằng refresh token hợp lệ. User: hồ sơ cá nhân; mục tiêu Inspector chỉ API nội bộ phù hợp quyền của chính user. Admin: list/delete user thường, logs/stats, lab. Backend luôn kiểm tra quyền. Inspector và Dashboard UI chưa triển khai, không coi API sẵn có là đã hoàn thành UI.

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
