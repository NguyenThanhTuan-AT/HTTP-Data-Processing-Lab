# Changelog

## v0.3.0 — Nâng cấp xử lý dữ liệu HTTP, Bảo mật & Đo hiệu suất (04/12/2026)

- Bổ sung lọc Query String cho `GET /api/user/` (`?search=`, `?is_staff=`) và `GET /api/monitoring/logs/` (`?method=`, `?status_code=`, `?route=`).
- Bổ sung xuất dữ liệu đa định dạng `text/csv` tại `GET /api/monitoring/logs/export/` (có nút **Xuất CSV** và bộ lọc trên Dashboard) và bật `GZipMiddleware` (`Content-Encoding: gzip`).
- Bổ sung bảo mật HTTP & JWT: `POST /api/logout/` thu hồi Refresh Token qua JWT Blacklist, chống brute-force `POST /api/login/` (`429 Too Many Requests` + `Retry-After`), và các header `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`.
- Thêm script đo hiệu suất thực nghiệm cục bộ `scripts/benchmark_local.py` (min/median/p95/max) và nâng bộ kiểm thử lên 31 tests tự động.

## v0.2.0 — Hoàn thiện MVP hệ thống trên develop (04/12/2026)

- `feature/frontend`: Hoàn thiện giao diện Tổng quan, Đăng ký, Đăng nhập/JWT, Hồ sơ (PUT/PATCH), Quản trị User, HTTP Inspector allowlist, Dashboard Monitoring, Security Lab UI và phục vụ static khi `DEBUG=false`.
- `feature/security`: Triển khai `security_lab` với model `LabEntry` độc lập, chế độ mặc định đã vá (Django auto-escaping + CSP) và chế độ so sánh cục bộ trước vá (`mode=unsafe&confirm=local` loopback-only), cùng kiểm thử JWT/phân quyền/XSS.
- `feature/monitoring`: Gia cố `HttpLogMiddleware` chống lỗi DB, bổ sung retention (`prune_old_logs`, `/api/monitoring/prune/`, `manage.py prune_http_logs`), Postman collection và bộ kiểm thử tự động mở rộng.

## v0.1.0 — Khởi tạo dự án (04/12/2026)

Quy ước phiên bản cho bộ khung ban đầu; không xác nhận release/tag đã được tạo.

- Khởi tạo các module Django, custom User, migrations, JWT, API tài khoản và monitoring metadata.
- Chuẩn bị hợp đồng API, schema và kiểm thử tích hợp.
- Chuẩn hóa README, tách ví dụ thử API vào API Contract và tài liệu quản lý vào `internal/`.
- Phân biệt rõ chức năng hiện có và phần chưa triển khai; xem INITIALIZATION_STATUS.md.
