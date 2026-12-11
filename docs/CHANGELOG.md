# Changelog

## v0.5.0 MVP — User Playground & Learning Lab (10/12/2026, local/uncommitted)

- Thêm Playground dữ liệu giả riêng User, semantics CRUD, query/header/body/JSON và lịch sử metadata không chứa secrets.
- Thêm suite fuzzing/security/rate có expected/actual và giới hạn cứng; XSS reflected/stored minh họa an toàn bằng payload cố định, iframe sandbox scriptless.
- Thêm giám sát kết quả thực hành cho Admin, tái sử dụng auth/RBAC/session/Dashboard hiện có.
- Migration hai bảng mới, backup trước áp dụng; dữ liệu cũ được đối chiếu bảo toàn. Full 84 test PASS; xem [biên bản](MVP_VERIFICATION.md).

## v0.4.1 — Unified Authentication & Hierarchical RBAC (06/12/2026, local/uncommitted)

- Tách BrowserIdentity server-side (user, expiry, hash/quyền, HttpOnly + CSRF) khỏi JWT Inspector/Postman; web không dùng token localStorage, JWT test không gửi cookie/refresh/revoke web ngầm.
- Cookie web hoạt động giữa cổng cùng hostname, Django Admin SSO thống nhất; bảo vệ stale version, rotation, inactive/đổi password/quyền; từ chối fallback JWT sai.
- Thêm System Owner singleton + DB constraints, provisioning/transfer/recovery local atomic; không chọn tài khoản tự động, migration giữ dữ liệu thật và buộc login web lại.
- Strict hierarchy tại UserAdmin/API, bảo vệ password/direct POST/mixed bulk/self và đường vòng groups/permissions/session; audit chỉ đọc không ghi secrets. API Admin không mở rộng quyền.
- Giữ hardening self-protection và CSP sandbox Security Lab, chức năng UI và Monitoring. Cập nhật UI vai trò/cookie session, backup script và tài liệu vận hành.
- Baseline độc lập: 58/58 PASS; kiểm chứng v0.4.1 chi tiết trong [biên bản](V0_4_1_VERIFICATION.md), không suy luận thành benchmark hoặc kết quả trên máy thành viên.


## v0.4.0 — Xác thực thống nhất (SSO), RBAC, Django Admin & Gia cố bảo mật (05–06/12/2026)

- Bổ sung cơ chế xác thực trình duyệt thống nhất (SSO) giữa ứng dụng chính và Django Admin qua model `BrowserIdentity` (`authentication/migrations/0001_initial.py`), endpoint `/api/browser-session/` (cookie HttpOnly `http_lab_browser`, CSRF, compare-and-swap `version`) và `BrowserAdminMiddleware`.
- Phân tách rõ 4 vai trò (Guest, User, Admin, Super Admin): chỉ Super Admin mới truy cập được `/admin/`, tắt luồng đăng nhập Django Admin độc lập, đồng bộ đăng xuất/chuyển tài khoản giữa các tab (`app.js`, `admin-session.js`), và bảo vệ route trang Web bằng `page_access` ở Backend.
- Gia cố Django Admin & quản lý tài khoản:
  - Chặn Superuser tự xóa chính mình (cả trang sửa, trang xóa lẻ, bulk action `delete_selected` và `delete_model`/`delete_queryset`) và chặn tự khóa/tự hạ quyền (`is_active`, `is_staff`, `is_superuser` chỉ đọc khi sửa chính mình) trong `LabUserAdmin`, đồng thời bổ sung kiểm tra tự xóa tường minh ở `DeleteUserView`.
  - Khóa chỉnh sửa/xóa bản ghi `HttpLog` trong `HttpLogAdmin` ngay cả với Superuser và ẩn `OutstandingToken`/`BlacklistedToken` khỏi Django Admin.
  - Bổ sung giao diện Django Admin đồng bộ thương hiệu (`admin.css`, `templates/admin/`) và phục vụ tài nguyên tĩnh Django Admin an toàn khi `DEBUG=false`.
- Đồng bộ giao diện & header bảo mật: hiển thị đúng vai trò `Super Admin` trên `/users/` và `/profile/`, bảo vệ nút thao tác trên dòng tài khoản quản trị ở `/users/`, tối ưu nút xóa token cục bộ trên `/login/`, chuyển hướng tab `/admin/` về `/profile/` khi đổi sang user thường, bổ sung `Cache-Control: no-store` cho mọi nhánh `/lab/render/` và xử lý an toàn `user_id` trong `ActiveTokenRefreshSerializer`.
- Mở rộng bộ kiểm thử lên **58 Django tests** (gồm `accounts/test_admin.py`, `authentication/test_browser.py`, `authentication/test_sso.py`) cùng kịch bản UI JS `scripts/test_auth_ui.cjs`.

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
