# HTTP Data Processing Lab — phiên bản đầy đủ lưu trữ

Đề tài: **Ứng dụng xử lý dữ liệu trong giao thức HTTP** · Nhóm 04 thành viên · 2026.

Nhánh `archive/full-lab` bảo toàn phiên bản đầy đủ trước khi chuyển sang Lab nghiên cứu HTTP. Mã nguồn chức năng đã được lưu tại commit `b469479`; nhánh này dùng để đọc, khôi phục và phát triển tiếp về sau. Bản nghiên cứu được triển khai riêng, không thay thế tính năng của bản lưu trữ.

## Chức năng thực tế

- REST API Django/DRF, SQLite; GET, POST, PUT, PATCH, DELETE; JSON parsing, validation, query, tìm kiếm/lọc, phân trang, xuất CSV và GZip tại endpoint hỗ trợ.
- Authentication: đăng ký/đăng nhập; JWT access/refresh, thu hồi refresh token; phiên web BrowserIdentity với cookie HttpOnly và CSRF. JWT trong Inspector độc lập với phiên web.
- SSO nội bộ giữa giao diện và Django Admin: đồng bộ danh tính/đăng xuất; chỉ cấp phù hợp truy cập Admin. Đây không phải tích hợp nhà cung cấp OAuth bên ngoài.
- Năm mức truy cập: Guest, User, Admin, Super Admin, System Owner. Backend kiểm tra chính sách cấp bậc; không tự hạ quyền/vô hiệu hóa bản thân, không quản lý người cùng hoặc cao cấp; chỉ Owner cấp/thu hồi Super Admin.
- Playground `/playground/`: dữ liệu giả riêng cho người dùng, CRUD, query/header/body và kết quả HTTP. Các phép gọi thực hành nội bộ dùng DRF APIRequestFactory; không coi đó là số đo độ trễ mạng.
- Inspector `/inspector/`: gửi yêu cầu API nội bộ được cho phép, xem status/body/headers/thời gian/kích thước; che thông tin xác thực trong bản trình bày request.
- Learning: hướng dẫn, API reference và các bài thực hành cố định; fuzzing 6 ca, rate suite tối đa 8 request, xác thực/quyền, lịch sử cá nhân.
- Stored/Reflected XSS demo với dữ liệu giả cố định trong iframe sandbox, CSP hạn chế mạng/form; so sánh trước/sau escape. Stored demo thực hành dùng marker trong session; Security Lab có endpoint riêng. Không dùng dữ liệu thật.
- Monitoring: metadata HTTP, thống kê method/status, log request và audit bảo mật. Không chia sẻ log/token/credentials.

## Kiến trúc và cấu trúc

`config/` cấu hình/URL; `accounts/` user, policy, audit; `authentication/` JWT/phiên/SSO;
`security_lab/` Security Lab và practice; `monitoring/` log/thống kê;
`webui/`, `templates/`, `static/` giao diện; `scripts/` kiểm chứng/backup;
`tests/`, các module `test_*.py` kiểm thử; `docs/` tài liệu.

Client → Django middleware → DRF view/parser/serializer/permission → SQLite → response.
Django Admin dùng chung danh tính web theo chính sách backend.

## Cài đặt trên Windows

Python 3 phù hợp Django 5.2; dùng môi trường ảo và các phiên bản trong `requirements.txt`.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate --plan
.\.venv\Scripts\python.exe manage.py migrate --noinput
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Mở http://127.0.0.1:8000/. Với môi trường dùng chung ở thư mục cha, thay interpreter bằng `..\.venv\Scripts\python.exe`.
Cổng bận: dùng 8001 và URL tương ứng. Không dừng tiến trình chưa xác định chủ sở hữu.

Cấu hình đọc từ biến môi trường trong `config/settings.py`; tham khảo `.env.example`.
Không giả định file `.env` được tự nạp. `DJANGO_DB_PATH` chọn database; mặc định `db.sqlite3`.
Khóa bootstrap riêng được tạo trong `.local-secret` khi chưa có `DJANGO_SECRET_KEY`. Không commit khóa, database, mật khẩu hoặc token.

## Database và nâng cấp

Trước khi migrate database đã có dữ liệu:

```powershell
New-Item -ItemType Directory -Force .verification
.\.venv\Scripts\python.exe scripts/backup_sqlite.py --output .verification/before-upgrade.sqlite3
.\.venv\Scripts\python.exe manage.py migrate --plan
.\.venv\Scripts\python.exe manage.py migrate --noinput
```

Dùng tên backup mới; công cụ từ chối ghi đè và dùng SQLite online backup để gồm dữ liệu WAL đã commit.
Database mới không cần bước backup. Đọc [hướng dẫn nâng cấp/Owner](docs/V0_4_1_SECURITY.md) trước khi cấp quyền; không tự chọn Owner cho tài khoản cũ.
Lệnh `provision_owner` có tùy chọn trong `manage.py help provision_owner`; không đưa mật khẩu thật vào Git hoặc ảnh chụp.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
node scripts/test_login_ui.cjs
node scripts/test_auth_ui.cjs
```

Các lệnh trên là hướng dẫn, không khẳng định đã chạy trong phiên lưu trữ này.
Biên bản các đợt kiểm chứng trước nằm tại [MVP](docs/MVP_VERIFICATION.md), [bảo mật](docs/V0_4_1_VERIFICATION.md), [ma trận trình duyệt](docs/BROWSER_ROLE_VERIFICATION.md) và [Mức 1/2](docs/LEVEL2_VERIFICATION.md). Kết quả lịch sử chỉ áp dụng cho môi trường/thời điểm được ghi trong từng tài liệu.
Hướng dẫn sử dụng: [USER_GUIDE](docs/USER_GUIDE.md); API: [API_CONTRACT](docs/API_CONTRACT.md); kiến trúc: [ARCHITECTURE](docs/ARCHITECTURE.md).

## Giới hạn và phát triển tiếp

Chỉ chạy trên localhost, dữ liệu giả; không triển khai Internet, không thử mục tiêu ngoài.
Cache/rate limit local có phạm vi tiến trình; không phải chống tải phân tán. Số đo trình duyệt và nội bộ phụ thuộc công cụ, không phải benchmark hệ thống sản xuất.
Không hạ CSP/CSRF/chính sách xác thực của ứng dụng chính để thực hiện XSS demo.
Bản sao toàn bộ local có thể gồm database/config bí mật; giữ riêng trên máy, không upload.
Để phát triển tiếp, tạo nhánh mới từ nhánh lưu trữ và dùng database thử riêng sau khi backup.
