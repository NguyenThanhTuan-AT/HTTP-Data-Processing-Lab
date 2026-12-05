# Database Schema — SQLite

User kế thừa Django AbstractUser (`accounts_user`), khóa BigAutoField id. Migration thực tế là nguồn đối chiếu: `accounts/migrations/0001_initial.py`.

| Trường | Kiểu / ràng buộc |
|---|---|
| id | integer PK auto |
| username | varchar(150), unique, validator Django |
| email | varchar(254), unique, bắt buộc khi đăng ký API |
| password | varchar(128), hash Django; không trả qua API |
| fullname | varchar(100), blank, mặc định chuỗi rỗng |
| avatar, cover_image | URL varchar(200), blank |
| is_staff | bool false; quản trị API |
| is_superuser | bool false; quyền Django |
| is_active | bool true |
| first_name, last_name | varchar(150), kế thừa; không expose trong API baseline |
| date_joined | datetime, now |
| last_login | datetime nullable |

Quan hệ kế thừa: User ↔ Group và User ↔ Permission qua bảng many-to-many. Không dùng bảng role riêng. Các bảng `auth_permission`, `auth_group`, `django_content_type`, `django_session`, `django_admin_log` do Django quản lý; các bảng `token_blacklist_outstandingtoken` và `token_blacklist_blacklistedtoken` do `rest_framework_simplejwt.token_blacklist` quản lý (đã ẩn khỏi Django Admin để tránh lộ bearer credential sống).

`authentication_browseridentity` (`authentication/migrations/0001_initial.py`): lưu danh tính trình duyệt phía máy chủ dùng chung cho ứng dụng chính và Django Admin SSO:

| Trường | Kiểu / ràng buộc |
|---|---|
| id | UUID PK (`default=uuid4`, `editable=False`) |
| secret | UUID (`default=uuid4`, `editable=False`); đối chiếu cùng `id` trong cookie HttpOnly `http_lab_browser` |
| version | PositiveBigInteger (`default=0`); kiểm soát đồng bộ compare-and-swap, chặn tab cũ thu hồi/ghi đè phiên mới |
| refresh | text, blank; Refresh JWT gắn với phiên trình duyệt hiện tại |
| auth_hash | varchar(128), blank; đối chiếu `user.get_session_auth_hash()` để tự thu hồi khi đổi mật khẩu |
| privileges | varchar(16), blank; snapshot `is_staff:is_superuser` để tự thu hồi khi thay đổi quyền |
| admin_session | varchar(40), blank; `session_key` của phiên Django Admin tương ứng để đồng bộ đăng xuất |

`monitoring_httplog`: id BigAutoField PK; created_at datetime auto_now_add có index; method varchar(16); route varchar(200); status_code positive small int; duration_ms float ≥0 do middleware tạo. Không có FK tới User, không ghi IP/header/query/body/token. Hỗ trợ retention qua `monitoring.services.prune_old_logs` (mặc định 5000 dòng / 30 ngày) và chỉ đọc trong Django Admin.

`security_lab_labentry` (`security_lab/migrations/0001_initial.py`): id BigAutoField PK; author_alias varchar(60); content text (tối đa 1000); is_seed bool; created_at datetime auto_now_add. Bảng dữ liệu giả lập độc lập cho thực nghiệm XSS, không liên kết tới `accounts_user`. Không đưa db.sqlite3 hoặc dữ liệu cá nhân lên GitHub/Drive. Migrations phải commit. Sau clone chạy migrate; không chia sẻ database nhị phân giữa thành viên.
