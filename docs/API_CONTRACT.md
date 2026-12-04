# API Contract — baseline mới, chờ đối chiếu V1

Phiên bản 0.1, JSON UTF-8, trailing slash bắt buộc; base local `http://127.0.0.1:8000`. ID là integer, thời gian ISO 8601 UTC, duration_ms là số không âm. Chưa tuyên bố tương thích V1.

Xác thực: `Authorization: Bearer <access>`. JWT mặc định SimpleJWT: access 5 phút, refresh 1 ngày; chưa có logout/blacklist/rotation. User inactive không đăng nhập được. Admin là `is_staff=true`; không có API tự nâng quyền.

| Method | Endpoint | Quyền | Input | Thành công |
|---|---|---|---|---|
| POST | /api/user/ | Public | username, email, password; fullname tùy chọn | 201: id, username, email, fullname |
| GET | /api/user/?page=1 | Admin | page dương | 200: phân trang User |
| POST | /api/login/ | Public | username, password | 200: access, refresh |
| POST | /api/token/refresh/ | Refresh JWT hợp lệ | refresh | 200: access |
| GET | /api/update-profile/ | User | — | 200: User hiện tại |
| PUT | /api/update-profile/ | User | email bắt buộc; fullname/avatar/cover_image tùy chọn | 200: User hiện tại |
| PATCH | /api/update-profile/ | User | một phần email/fullname/avatar/cover_image | 200: User hiện tại |
| DELETE | /api/user/{id}/ | Admin | id user thường | 204: không body |
| GET | /api/monitoring/logs/?page=1 | Admin | page | 200: phân trang HttpLog |
| GET | /api/monitoring/stats/ | Admin | — | 200: thống kê |
| GET | /lab/ | Admin | — | Hiện 501 chưa triển khai |

User response: `{id, username, email, fullname, avatar, cover_image, is_staff, is_active}`. Không trả password. Profile không cho sửa username/is_staff/is_active/id; DRF bỏ qua read-only và trường lạ, không dùng chúng để đổi quyền. Email unique theo giá trị SQLite (không cam kết unique không phân biệt hoa/thường). Username theo validator mặc định Django; fullname ≤100, URL ≤200 ký tự. Password tối thiểu 8 ký tự, qua validator Django, chỉ lưu hash.

Phân trang: `{count: 1, next: null, previous: null, results: [...]}`; 20 dòng/trang. HttpLog: `{id, created_at, method, route, status_code, duration_ms}`. route là pattern URL, không phải URL thô/query. Monitoring tự loại request `/api/monitoring/` khỏi log. Chưa có retention, TV4 phải xử lý trước demo dài.

Stats ví dụ hình dạng, không phải số liệu đã đo: `{count: 2, average_duration_ms: 4.5, by_method: [{method: 'GET', count: 2}], by_status: [{status_code: 200, count: 2}]}`. Khi rỗng: count=0, average=0, hai mảng rỗng.

## Lỗi

- 400: JSON sai hoặc validation; dạng `{field: [message]}` hoặc `{detail: message}`. Password validator có thể trả `non_field_errors`. Không phụ thuộc chuỗi thông báo dịch.
- 401: thiếu/sai/hết hạn JWT, login sai, refresh sai. Dạng `{detail: message}`; JWT có thể thêm code/messages.
- 403: user không có quyền admin; admin xóa admin/superuser.
- 404: id không tồn tại, trang không tồn tại; route ngoài API có thể trả HTML 404 mặc định Django.
- 405: method không hỗ trợ (sau kiểm tra auth/permission).
- 500: lỗi ngoài dự kiến, không phải thành công.
- 429 chưa cấu hình trong baseline; TV3 phải đề xuất throttling trước khi công khai.

## Ma trận quyền và tích hợp

Khách: đăng ký/login/refresh bằng refresh token hợp lệ. User: hồ sơ cá nhân; mục tiêu Inspector chỉ API nội bộ phù hợp quyền của chính user. Admin: list/delete user thường, logs/stats, lab. Backend luôn kiểm tra quyền. Inspector và Dashboard UI chưa triển khai, không coi API sẵn có là đã hoàn thành UI.

Nếu thêm trường/endpoint, đổi kiểu/schema/status/quyền: cập nhật tài liệu này + test liên quan + review owner trước merge.
