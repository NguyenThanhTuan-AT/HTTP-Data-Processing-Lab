# Kiến trúc

Modular Monolith: browser/Postman → Django URL → DRF JWT/permission → serializer validation → ORM → SQLite → JSON. Monitoring middleware chỉ ghi metadata sau response. Templates dùng Django escaping mặc định.

| Thư mục | Vai trò |
|---|---|
| config | settings, root URLs, WSGI/ASGI, security headers và thứ tự middleware |
| accounts | custom User, đăng ký, hồ sơ, admin CRUD, `LabUserAdmin` chặn tự xóa/tự hạ quyền và ẩn JWT token models |
| authentication | JWT login/refresh/logout blacklist, rate-limit login (`429`), `BrowserIdentity` SSO và `BrowserAdminMiddleware` cho `/admin/` |
| security_lab | Lab thực nghiệm Stored-XSS dữ liệu giả độc lập (`LabEntry`), mặc định chế độ đã vá + CSP + `Cache-Control: no-store` |
| monitoring | HttpLog, middleware chịu lỗi DB, retention `prune_old_logs`, admin logs/stats/export CSV/prune, `HttpLogAdmin` chỉ đọc |
| webui, templates, static | giao diện đăng ký/đăng nhập/hồ sơ/quản trị user/HTTP Inspector/Dashboard/Security Lab/Cài đặt, bảo vệ route theo vai trò (`page_access`) và đồng bộ phiên giữa các tab (`admin-session.js`, `app.js`) |
| tests, postman, scripts | kiểm thử tích hợp + full coverage (58 Django tests + `test_auth_ui.cjs` + `verify_clean_start.py`), benchmark cục bộ và Postman collection |
| docs | hợp đồng chung, schema, kế hoạch kiểm thử và bàn giao |

Frontend gọi cùng origin. REST API dùng Bearer JWT; trình duyệt và Django Admin dùng cơ chế xác thực thống nhất qua cookie HttpOnly `http_lab_browser` (`SameSite=Strict`) kết hợp Django Session + CSRF (không mở luồng đăng nhập Django Admin độc lập, không chấp nhận Bearer token trên `/admin/`). SQLite cục bộ mỗi người riêng, chia sẻ migrations thay vì file database. Tệp tĩnh `static/` (gồm cả tài nguyên public của Django Admin) được phục vụ qua route fallback an toàn trong `webui` khi chạy cục bộ với `DEBUG=false`.

Thay đổi hợp đồng phải cập nhật docs và được người phụ trách liên quan review trước khi merge.
