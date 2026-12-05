# HTTP Data Processing Lab

Đề tài: **Ứng dụng xử lý dữ liệu trong giao thức HTTP**.

Dự án được nhóm 4 sinh viên xây dựng trong năm 2026 nhằm tìm hiểu xử lý JSON, HTTP Request–Response, xác thực JWT, giám sát metadata HTTP và thực nghiệm bảo mật Stored-XSS. Quản lý tài khoản là nghiệp vụ minh họa.

## Tính năng đã triển khai (`v0.3.0`)

- **Xác thực & Bảo mật HTTP/JWT**: Đăng ký (`POST /api/user/`), đăng nhập (`POST /api/login/` có `ScopedRateThrottle` chống brute-force trả `429`), làm mới token (`POST /api/token/refresh/`), đăng xuất thu hồi Refresh Token (`POST /api/logout/` qua JWT Blacklist), xem/cập nhật hồ sơ (`GET/PUT/PATCH /api/update-profile/`), danh sách phân trang có lọc `?search=&is_staff=` và xóa tài khoản thường cho Admin (`GET /api/user/`, `DELETE /api/user/{id}/`), kèm header `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin` và nén `GZipMiddleware`.
- **Giao diện Lab trực quan (HTML/CSS/JS thuần)**:
  - Bảng danh mục API (`/`) bấm nhảy trực tiếp vào kiểm thử.
  - **HTTP Inspector** (`/inspector/`): thanh Request hợp nhất kiểu Postman với allowlist API nội bộ, dropdown Method phân màu, thử JSON lỗi cú pháp (`400`), thử thiếu/sai token (`401`), hiển thị Status/Time/Size và tự động che `Authorization` ở Raw Request.
  - **Dashboard Monitoring** (`/dashboard/`): thống kê số lượng request, latency trung bình, biểu đồ phân bố theo Method/Status Code, bảng nhật ký metadata hỗ trợ lọc `Query String` (`?method=&status_code=`) và nút **Xuất CSV** (`text/csv`).
  - **Security Lab** (`/security-lab/`): thực nghiệm Stored-XSS cục bộ trên dữ liệu giả tách biệt (`LabEntry`), mặc định chạy chế độ **Đã vá** (Django auto-escaping + `CSP: script-src 'none'`) kèm tab so sánh **Trước khi vá** (`local-only` loopback).
  - **Hồ sơ**, **Quản lý người dùng**, **Đăng nhập / Đăng ký** và trang **Cài đặt** (`/settings/`) chuyển đổi giao diện **Sáng / Tối / Hệ thống**.
- **Giám sát, Retention & Đo hiệu suất**: `HttpLogMiddleware` chỉ lưu metadata (không lưu body, query, header hay token), chịu lỗi DB, tự động cắt gọn định kỳ, xuất CSV (`GET /api/monitoring/logs/export/`), dọn log thủ công (`POST /api/monitoring/prune/`, `manage.py prune_http_logs`), và script đo hiệu suất thực nghiệm `scripts/benchmark_local.py` (`min/median/p95/max`).
- **Kiểm thử & Postman**: 31 ca kiểm thử tự động (`accounts`, `authentication`, `monitoring`, `security_lab`, `webui`, `tests`), script `scripts/verify_clean_start.py` và bộ Postman Collection tại `postman/`.

> *Phạm vi:* Hệ thống phục vụ học tập và thực nghiệm cục bộ (SQLite, `127.0.0.1`), không nhằm triển khai công khai production.

## Công nghệ

Python 3.12+, Django 5.2, Django REST Framework, SimpleJWT, SQLite và HTML/CSS/JavaScript thuần theo kiến trúc Modular Monolith. Phiên bản thư viện được ghim trong `requirements.txt`.

## Cài đặt và chạy trên Windows

```powershell
git clone https://github.com/NguyenThanhTuan-AT/HTTP-Data-Processing-Lab.git
cd HTTP-Data-Processing-Lab
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

### Khởi chạy nhanh 1 lệnh (tùy chọn với `.env` cục bộ)

Sao chép `.env.example` thành `.env` (tệp `.env` đã nằm trong `.gitignore`), điền `LOCAL_ADMIN_USERNAME`, `LOCAL_ADMIN_EMAIL`, `LOCAL_ADMIN_PASSWORD`, sau đó chạy:

```powershell
.\scripts\run_local.ps1
```

Mở `http://127.0.0.1:8000/` trên trình duyệt. Đăng nhập tại `/login/`; chỉ tài khoản active + staff + superuser mới được vào `/admin/` mà không nhập lại mật khẩu. `/admin/login/` không có luồng đăng nhập độc lập. Khóa cục bộ tự tạo trong `.local-secret` và không commit lên Git.

### Nâng cấp phiên SSO

Trước khi chạy phiên bản SSO, cần áp dụng migration `authentication/0001_initial` bằng `manage.py migrate` trong môi trường triển khai được cho phép. Migration chỉ thêm bảng trạng thái phiên `BrowserIdentity`, không tạo tài khoản hay tự cấp quyền. Phiên cookie từ phiên bản trước không được kế thừa; người dùng đăng nhập lại tại ứng dụng.

Server quản lý danh tính, phiên bản, refresh token và liên kết Django session. Đổi tài khoản/đăng xuất xoay cookie bí mật, thu hồi refresh token cũ và xóa session Admin cũ; yêu cầu ghi có phiên bản cũ bị từ chối. Admin kiểm tra danh tính, hạn token, trạng thái và quyền mỗi request, đồng thời tuần tự hóa thao tác với đổi tài khoản/đăng xuất. Mất quyền, inactive hoặc đổi mật khẩu buộc đăng nhập lại. API Bearer/Postman vẫn độc lập; Admin không nhận Bearer token.

Cookie xác thực là HttpOnly, SameSite=Strict, Secure trên HTTPS trực tiếp. Nếu đặt sau reverse proxy HTTPS, phải cấu hình nguồn proxy tin cậy để Django nhận biết HTTPS; không tin header chuyển tiếp từ nguồn bất kỳ. POST/DELETE cầu nối và POST Admin yêu cầu CSRF; `next` chỉ nhận các đường dẫn nội bộ trong allowlist.

Các tab kiểm tra server khi focus/pageshow và mỗi 10 giây, kết hợp BroadcastChannel/storage. Kiểm tra quyền server có hiệu lực ngay ở request tiếp theo; giao diện tab nền có thể chậm hơn do trình duyệt hạn chế timer. Không bổ sung bước xác nhận mật khẩu riêng cho thay đổi quyền trong Admin ở đợt này; chính sách step-up cho thao tác nhạy cảm cần thiết kế thêm nếu triển khai ngoài phạm vi lab.

Kiểm thử không dùng dữ liệu thật: `manage.py test --noinput`, `node scripts/test_auth_ui.cjs`. Django tạo và hủy DB test riêng.

## Tài liệu

- [Phạm vi dự án](docs/PROJECT_CONTEXT.md)
- [Kiến trúc](docs/ARCHITECTURE.md)
- [API và hướng dẫn thử cục bộ](docs/API_CONTRACT.md)
- [Cơ sở dữ liệu](docs/DATABASE_SCHEMA.md)
- [Kế hoạch kiểm thử](docs/TEST_PLAN.md)
- [Trạng thái dự án](docs/INITIALIZATION_STATUS.md)
- [Lịch sử thay đổi](docs/CHANGELOG.md)

Quy trình phát triển và kế hoạch nhóm được lưu tại [tài liệu nội bộ](docs/internal/README.md).
