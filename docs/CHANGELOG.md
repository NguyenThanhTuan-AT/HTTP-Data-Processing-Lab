# Changelog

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
