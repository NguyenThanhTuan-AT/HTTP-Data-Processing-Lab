# Kiến trúc

Modular Monolith: browser/Postman → Django URL → DRF JWT/permission → serializer validation → ORM → SQLite → JSON. Monitoring middleware chỉ ghi metadata sau response. Templates dùng Django escaping mặc định.

| Thư mục | Vai trò |
|---|---|
| config | settings, root URLs, WSGI/ASGI |
| accounts | custom User, đăng ký, hồ sơ, admin CRUD |
| authentication | JWT login/refresh; tách khỏi tài khoản |
| security_lab | Lab thực nghiệm Stored-XSS dữ liệu giả độc lập (`LabEntry`), mặc định chế độ đã vá |
| monitoring | HttpLog, middleware chịu lỗi DB, retention `prune_old_logs`, admin logs/stats/prune |
| webui, templates, static | giao diện đăng ký/đăng nhập/hồ sơ/quản trị user/HTTP Inspector/Dashboard/Security Lab |
| tests, postman | kiểm thử tích hợp + full coverage và Postman collection |
| docs | hợp đồng chung và bàn giao |

Frontend gọi cùng origin. API dùng Bearer JWT; Django admin dùng session + CSRF. Không tắt CSRF cho admin. SQLite cục bộ mỗi người riêng, chia sẻ migrations thay vì file database. Tệp tĩnh `static/` được phục vụ qua route fallback an toàn trong `webui` khi chạy cục bộ với `DEBUG=false`.

Thay đổi hợp đồng phải cập nhật docs và được người phụ trách liên quan review trước khi merge.
