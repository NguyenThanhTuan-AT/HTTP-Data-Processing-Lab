# Trạng thái dự án

Ngày cập nhật: 04/12/2026. Phiên bản tích hợp MVP: `v0.2.0`.

## Hiện trạng mã nguồn

Đã hoàn thiện và tích hợp đầy đủ các module MVP:
- `accounts/` & `authentication/`: Custom `User`, đăng ký/validation, JWT login/refresh, hồ sơ `GET/PUT/PATCH`, phân quyền Admin, lệnh `ensure_local_admin` và script `scripts/run_local.ps1`.
- `webui/`, `templates/`, `static/`: Bảng API (`/`), HTTP Inspector kiểu Postman (allowlist nội bộ), Dashboard Monitoring, Security Lab UI, Hồ sơ, Quản lý người dùng, Đăng nhập/Đăng ký, trang Cài đặt (Sáng/Tối/Hệ thống) và phục vụ tệp tĩnh an toàn khi `DEBUG=false`.
- `security_lab/`: Model `LabEntry` tách biệt khỏi tài khoản thật, API `/lab/`, `/lab/entries/`, `/lab/reset/`, và `/lab/render/` (mặc định đã vá + CSP; chế độ mô phỏng trước vá chỉ chạy cục bộ loopback khi có xác nhận tường minh).
- `monitoring/` & `postman/`: `HttpLogMiddleware` chịu lỗi DB, chính sách retention (`prune_old_logs`, `POST /api/monitoring/prune/`, `manage.py prune_http_logs`), Postman Collection & Environment cục bộ (không chứa secret).

## Kết quả kiểm thử tự động

- `manage.py check`: `0 issues`.
- `manage.py makemigrations --check --dry-run`: `No changes detected`.
- `manage.py test --verbosity 2`: **27/27 tests PASS**.
- `scripts/verify_clean_start.py`: **PASS** (bản sao sạch, database mới, migrate/check, chạy HTTP server cục bộ thật).
- Kiểm tra cú pháp JSON (`postman/*.json`) và JavaScript (`static/js/*.js`): **OK**.

## Phạm vi còn lại (ngoài mã nguồn)

- Xác nhận chạy cục bộ trên máy các thành viên còn lại theo [mẫu nội bộ](internal/MEMBER_CONFIRMATION.md).
- Thu thập ảnh minh chứng thực tế, biên soạn báo cáo Word và Slide thuyết trình.
- Không lưu `db.sqlite3`, `.env`, `.local-secret` hoặc dữ liệu tài khoản thật trong repository.
