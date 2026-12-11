# Trạng thái dự án

Cập nhật v0.4.1 cục bộ: [thiết kế và nâng cấp](V0_4_1_SECURITY.md), [kiểm chứng thực tế](V0_4_1_VERIFICATION.md). Đây là bản sửa chưa commit/push; các mốc v0.4.0/58 test bên dưới ghi nhận baseline lịch sử.

Ngày cập nhật: 06/12/2026. Phiên bản tích hợp hiện tại trên `develop`: `v0.4.0` (đã bao gồm các bản vá gia cố bảo mật và giao diện).

## Hiện trạng mã nguồn

Đã hoàn thiện và tích hợp đầy đủ các module hệ thống Lab (vượt phạm vi MVP ban đầu):
- `accounts/`: Custom `User`, đăng ký/validation, hồ sơ `GET/PUT/PATCH`, tìm kiếm/lọc người dùng (`?search=`, `?is_staff=`), phân quyền xóa user thường, `LabUserAdmin` chặn Superuser tự xóa/tự khóa/tự hạ quyền chính mình, ẩn JWT token models khỏi Admin, lệnh `ensure_local_admin` và script `scripts/run_local.ps1`.
- `authentication/`: JWT login (rate-limit `429 + Retry-After`), refresh token kiểm tra user active, `POST /api/logout/` (JWT blacklist), `BrowserIdentity` SSO (`/api/browser-session/`), `BrowserAdminMiddleware` chỉ cho Super Admin truy cập `/admin/` và đồng bộ đăng xuất/chuyển tài khoản giữa các tab.
- `webui/`, `templates/`, `static/`: Bảng API (`/`), HTTP Inspector kiểu Postman (allowlist nội bộ), Dashboard Monitoring (lọc + xuất CSV), Security Lab UI, Hồ sơ, Quản lý người dùng (phân biệt `Super Admin` / `Admin` / `User`), Đăng nhập/Đăng ký, trang Cài đặt (Sáng/Tối/Hệ thống), giao diện Django Admin và phục vụ tệp tĩnh an toàn khi `DEBUG=false`.
- `security_lab/`: Model `LabEntry` tách biệt khỏi tài khoản thật, API `/lab/`, `/lab/entries/`, `/lab/reset/`, và `/lab/render/` (yêu cầu quyền Admin, mặc định đã vá + CSP + `Cache-Control: no-store`; chế độ mô phỏng trước vá chỉ chạy cục bộ loopback khi có xác nhận tường minh).
- `monitoring/`, `postman/` & `scripts/`: `HttpLogMiddleware` chịu lỗi DB, `HttpLogAdmin` chỉ đọc, chính sách retention (`prune_old_logs`, `POST /api/monitoring/prune/`, `manage.py prune_http_logs`), xuất CSV (`GET /api/monitoring/logs/export/`), Postman Collection & Environment cục bộ (không chứa secret), script đo hiệu suất `scripts/benchmark_local.py`.

## Kết quả kiểm thử tự động

- `python manage.py check`: `0 issues`.
- `python manage.py makemigrations --check --dry-run`: `No changes detected`.
- `python manage.py test --noinput`: **58/58 tests PASS**.
- `node scripts/test_auth_ui.cjs`: **PASS** (kiểm thử đồng bộ phiên, refresh concurrency, đăng xuất & chuyển tài khoản giữa các tab).
- `python scripts/verify_clean_start.py`: **PASS** (bản sao sạch, database mới, migrate/check, chạy HTTP server cục bộ thật).

## Phạm vi còn lại

- Họp nhóm rà soát, chạy thử đồng bộ trên máy cả 4 thành viên theo [mẫu nội bộ](internal/MEMBER_CONFIRMATION.md) và merge `develop` vào `main`.
- Chạy thực nghiệm lấy số liệu thật (`scripts/benchmark_local.py`, Postman 22 TC) và chụp bộ ảnh minh chứng thực tế.
- Biên soạn báo cáo Word/PDF và Slide thuyết trình (~23 slide) theo [kế hoạch báo cáo](internal/REPORT_PLAN.md).
- Không lưu `db.sqlite3`, `.env`, `.local-secret` hoặc dữ liệu tài khoản thật trong repository.
