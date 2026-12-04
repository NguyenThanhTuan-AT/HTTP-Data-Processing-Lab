# Kiến trúc

Modular Monolith: browser/Postman → Django URL → DRF JWT/permission → serializer validation → ORM → SQLite → JSON. Monitoring middleware chỉ ghi metadata sau response. Templates dùng Django escaping mặc định.

| Thư mục | Vai trò |
|---|---|
| config | settings, root URLs, WSGI/ASGI |
| accounts | custom User, đăng ký, hồ sơ, admin CRUD |
| authentication | JWT login/refresh; tách khỏi tài khoản |
| security_lab | điểm tích hợp lab, hiện 501; dữ liệu giả độc lập khi xây dựng |
| monitoring | HttpLog, middleware, admin logs/stats |
| webui, templates, static | frontend; hiện mới có trang khởi tạo |
| tests, postman | kiểm thử và collection |
| docs | hợp đồng chung và bàn giao |

Frontend gọi cùng origin. API dùng Bearer JWT; Django admin dùng session + CSRF. Không tắt CSRF cho admin. SQLite cục bộ mỗi người riêng, chia sẻ migrations thay vì file database.

Các trang login/register/profile/users/inspector/dashboard/security_lab là việc TV2 cần xây dựng; chưa tạo trang giả tuyên bố đã chạy. Security Lab chưa có payload hoặc chức năng cố ý có lỗ hổng.

Thay đổi hợp đồng phải cập nhật docs và được người phụ trách liên quan review trước khi merge. Nếu V1 được cung cấp sau, so sánh model/endpoints/migrations trước khi thay thế; không tự áp migrations mới lên database V1.
