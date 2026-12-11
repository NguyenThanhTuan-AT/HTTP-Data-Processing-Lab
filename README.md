# HTTP Data Processing Lab

**Đề tài: Ứng dụng xử lý dữ liệu trong giao thức HTTP**

**Phiên bản mã nguồn cục bộ:** Mức 1/2 (local, chưa commit) — v0.5.0 MVP — User Playground & Learning Lab, kế thừa Unified Authentication & Hierarchical RBAC

**Năm thực hiện:** 2026

**Nhóm phát triển:** 04 thành viên

**Kiểm thử trình duyệt năm role:** xem [ma trận UI, lỗi đã sửa và giới hạn xác nhận](docs/BROWSER_ROLE_VERIFICATION.md). Sau cập nhật hãy khởi động lại server đang quản lý và Ctrl+F5 để tránh cache template cũ.

**Kiểm chứng bổ sung Mức 1/2:** xem [checklist trước/sau, ma trận quyền, file thay đổi và kết quả thực tế](docs/LEVEL2_VERIFICATION.md). Guest có giới thiệu/hướng dẫn; XSS có kiểm chứng trước/sau trong iframe cô lập; audit bảo mật tách khỏi status HTTP; Inspector che bí mật.

**MVP thực hành mới:** đăng nhập rồi mở `/playground/`. User và các cấp quản trị dùng dữ liệu giả riêng, GET/POST/PUT/PATCH/DELETE, JSON/query/header/body, response status/headers/body/time, lịch sử metadata cá nhân, fuzzing 6 ca, security 4 ca và tải nhỏ 8 request. Admin có giám sát kết quả ngay trong trang; Dashboard hiện tại vẫn thống kê request tổng thể. Không có URL ngoài hoặc LMS riêng. Đọc [chức năng, giới hạn và migration](docs/MVP_PRACTICE.md) cùng [biên bản kiểm thử và danh sách file sửa](docs/MVP_VERIFICATION.md).

Chạy trên Windows từ thư mục repo (Python/dependencies đã có ở `../.venv`):

```powershell
..\.venv\Scripts\python.exe -X utf8 scripts/backup_sqlite.py --output .verification/pre-mvp-local.sqlite3
..\.venv\Scripts\python.exe manage.py migrate --plan
..\.venv\Scripts\python.exe manage.py migrate --noinput
..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Tạo thư mục `.verification` trước nếu chưa có. Backup dùng tên mới, không ghi đè bản có sẵn. Với database mới hoàn toàn, bỏ bước backup. Nếu dùng môi trường Python khác, thay đường dẫn interpreter và cài `requirements.txt`. Cổng 8000 đang bận thì chọn 8001; không dừng server của thành viên khác. Checkout này đã được backup và áp dụng migration thực hành ngày 10/12/2026; không tự tạo tài khoản/Owner hoặc xóa dữ liệu cũ.

**Nâng cấp từ v0.4.0:** đọc [hướng dẫn backup, migrate và chọn System Owner](docs/V0_4_1_SECURITY.md) trước khi chạy. Không tự chọn Owner cho tài khoản cũ. Web dùng cookie HttpOnly + CSRF; JWT Inspector/Postman là luồng riêng. [Kết quả kiểm chứng cục bộ](docs/V0_4_1_VERIFICATION.md).

---

## 1. Giới thiệu

HTTP Data Processing Lab là ứng dụng Web phục vụ nghiên cứu, thực hành và phân tích quá trình xử lý dữ liệu trong giao thức HTTP.

Hệ thống tập trung vào quá trình giao tiếp giữa Client và Server, bao gồm tiếp nhận yêu cầu, phân tích dữ liệu, xác thực, phân quyền, xử lý nghiệp vụ, tạo phản hồi và giám sát hoạt động HTTP.

Quản lý tài khoản người dùng được sử dụng làm nghiệp vụ minh họa cho quá trình xử lý dữ liệu thông qua REST API.

## 2. Mục tiêu

- Tìm hiểu cấu trúc HTTP Request và HTTP Response.
- Thực hành các phương thức GET, POST, PUT, PATCH và DELETE.
- Phân tích và kiểm tra dữ liệu JSON.
- Quan sát mã trạng thái, kích thước và thời gian phản hồi HTTP.
- Xây dựng cơ chế xác thực và phân quyền.
- Giám sát hoạt động xử lý HTTP.
- Thực nghiệm các vấn đề bảo mật trong môi trường cục bộ.

## 3. Chức năng hệ thống

### 3.1. HTTP API

- Xử lý dữ liệu thông qua REST API.
- Phân tích và kiểm tra dữ liệu JSON.
- Xử lý Query String.
- Phân trang, tìm kiếm và lọc dữ liệu.
- Trả về HTTP Status Code phù hợp.
- Hỗ trợ nén dữ liệu GZip và xuất CSV tại các API tương ứng.

### 3.2. HTTP Inspector

Công cụ hỗ trợ gửi yêu cầu và quan sát phản hồi HTTP từ các API nội bộ.

- Lựa chọn HTTP Method.
- Thiết lập Endpoint, Header và Request Body.
- Gửi và kiểm thử HTTP Request.
- Hiển thị Response Body.
- Hiển thị Status Code, Response Time và Response Size.
- Kiểm thử dữ liệu hợp lệ và không hợp lệ.
- Che thông tin Authorization khi hiển thị Raw Request.

### 3.3. Authentication & Authorization

- Đăng ký và đăng nhập tài khoản.
- Web xác thực bằng BrowserIdentity cookie HttpOnly + CSRF; Inspector/Postman dùng JWT độc lập.
- Làm mới và thu hồi Refresh Token.
- Phân quyền theo vai trò tài khoản.
- Kiểm tra quyền truy cập tại Backend.
- Đồng bộ trạng thái đăng nhập giữa các tab.
- Đồng bộ danh tính giữa ứng dụng và Django Admin.
- Giới hạn tần suất yêu cầu đăng nhập API.

### 3.4. Unified Authentication & Django Admin

Hệ thống sử dụng cơ chế xác thực trình duyệt thống nhất giữa ứng dụng chính và Django Admin.

- Super Admin có thể truy cập Django Admin mà không cần nhập lại mật khẩu khi phiên đăng nhập hợp lệ.
- User và Admin thông thường không có quyền truy cập Django Admin.
- Không duy trì luồng đăng nhập Django Admin độc lập.
- Đồng bộ đăng xuất giữa hai khu vực.
- Thu hồi phiên quản trị cũ khi chuyển đổi tài khoản.
- Kiểm tra trạng thái và quyền tài khoản tại máy chủ.
- Duy trì khả năng sử dụng Bearer Token cho REST API và Postman.

### 3.5. HTTP Monitoring

- Ghi nhận metadata của HTTP Request.
- Thống kê số lượng yêu cầu.
- Thống kê HTTP Method và Status Code.
- Theo dõi thời gian xử lý.
- Tìm kiếm và lọc nhật ký.
- Xuất dữ liệu thống kê dưới định dạng CSV.
- Quản lý thời gian và số lượng nhật ký lưu trữ.

Hệ thống không chủ đích lưu Request Body, mật khẩu hoặc Authorization Token trong nhật ký HTTP.

### 3.6. Security Lab

Môi trường thực nghiệm bảo mật phục vụ học tập.

- Thực nghiệm Stored XSS trên dữ liệu giả lập.
- So sánh chế độ trước và sau khi áp dụng biện pháp phòng chống.
- Sử dụng HTML escaping và Content Security Policy.
- Giới hạn môi trường thực nghiệm cục bộ.

Không sử dụng Security Lab để thử nghiệm trên hệ thống bên ngoài hoặc dữ liệu thực tế.

### 3.7. Giao diện người dùng

- Bảng danh mục API.
- HTTP Inspector.
- Dashboard Monitoring.
- Security Lab.
- Quản lý người dùng.
- Hồ sơ cá nhân.
- Cài đặt giao diện.
- Hỗ trợ chế độ Sáng, Tối và Hệ thống.
- Sidebar hiển thị theo trạng thái xác thực và quyền tài khoản.

## 4. Phân quyền hệ thống

| Chức năng | Guest | User | Admin | Super Admin  Owner |
|---|:---:|:---:|:---:|:---::---:|
| Bảng API | ✓ | ✓ | ✓ | ✓  ✓ |
| Cài đặt giao diện | ✓ | ✓ | ✓ | ✓  ✓ |
| HTTP Inspector | — | ✓ | ✓ | ✓  ✓ |
| Hồ sơ cá nhân | — | ✓ | ✓ | ✓  ✓ |
| Dashboard | — | — | ✓ | ✓  ✓ |
| Quản lý người dùng | — | — | ✓ | ✓  ✓ |
| Security Lab | — | — | ✓ | ✓  ✓ |
| Django Admin | — | — | — | ✓  ✓ |

Quản trị tài khoản khác yêu cầu actor cao hơn target và cấp gán mới thấp hơn actor. Chỉ Owner được cấp/thu hồi Super Admin. Không self-delete/disable/demote; API vẫn không xóa tài khoản quản trị.

Quyền truy cập phải được kiểm tra tại Backend, không chỉ dựa trên việc ẩn hoặc hiển thị thành phần giao diện.

## 5. Công nghệ sử dụng

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ Backend | Python 3.12+ |
| Web Framework | Django 5.2 |
| REST API | Django REST Framework |
| Authentication | Simple JWT, Django Session |
| Authorization | Role-Based Access Control |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite |
| API Testing | Postman |
| Version Control | Git, GitHub |
| Kiến trúc | Modular Monolith |

Phiên bản các thư viện được quản lý trong `requirements.txt`.

## 6. Kiến trúc và cấu trúc mã nguồn

| Thư mục | Chức năng |
|---|---|
| `accounts/` | Quản lý tài khoản và dữ liệu người dùng |
| `authentication/` | Xác thực JWT, phiên trình duyệt và SSO |
| `config/` | Cấu hình Django và định tuyến |
| `monitoring/` | Giám sát và thống kê HTTP |
| `security_lab/` | Thực nghiệm bảo mật |
| `webui/` | Điều hướng và giao diện Web |
| `static/` | CSS, JavaScript và tài nguyên tĩnh |
| `templates/` | Giao diện HTML |
| `scripts/` | Công cụ hỗ trợ chạy và kiểm thử |
| `postman/` | Bộ kiểm thử API |
| `docs/` | Tài liệu kỹ thuật |

Ứng dụng chính và Django Admin sử dụng chung cơ sở dữ liệu SQLite, hệ thống tài khoản và cơ chế xác thực trình duyệt.

## 7. Cài đặt và khởi chạy

### Yêu cầu môi trường

- Python 3.12 trở lên.
- Git.
- Node.js nếu chạy kiểm thử JavaScript.
- Trình duyệt Web hiện đại.

### Bước 1. Clone repository

```bash
git clone -b develop https://github.com/NguyenThanhTuan-AT/HTTP-Data-Processing-Lab.git
cd HTTP-Data-Processing-Lab
```

### Bước 2. Tạo môi trường ảo

```bash
python -m venv .venv
```

### Bước 3. Kích hoạt môi trường ảo

Windows — PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Windows — Git Bash:

```bash
source .venv/Scripts/activate
```

Linux / macOS:

```bash
source .venv/bin/activate
```

### Bước 4. Cài đặt thư viện

```bash
python -m pip install -r requirements.txt
```

### Bước 5. Cập nhật cơ sở dữ liệu

Với database đã có, dừng server rồi chạy `python scripts/backup_sqlite.py --output db.pre-v041.sqlite3` trước migration; script từ chối ghi đè backup.

```bash
python manage.py migrate
```

Migration được sử dụng để đồng bộ cấu trúc cơ sở dữ liệu với mã nguồn. Không cần xóa cơ sở dữ liệu hiện tại khi nâng cấp ứng dụng.

### Bước 6. Tạo tài khoản Super Admin

Chỉ thực hiện nếu chưa có tài khoản Superuser.

```bash
python manage.py createsuperuser
```

Chọn System Owner tường minh (thay `USERNAME` bằng tài khoản đích thật):

```bash
python manage.py provision_owner USERNAME --mode initial --confirm USERNAME
```

Không có Owner thì các Super Admin hiện có vẫn đăng nhập được nhưng không được quản trị ngang cấp/cấp Super Admin; dùng lệnh trên để provision. Chuyển giao/khôi phục qua lệnh local trong [hướng dẫn v0.4.1](docs/V0_4_1_SECURITY.md).

### Bước 7. Kiểm tra hệ thống

```bash
python manage.py check
```

### Bước 8. Khởi động máy chủ

```bash
python manage.py runserver 127.0.0.1:8000
```

Truy cập ứng dụng tại:

http://127.0.0.1:8000/

## 8. Đường dẫn ứng dụng

| Đường dẫn | Chức năng |
|---|---|
| `/` | Danh mục API |
| `/login/` | Đăng nhập |
| `/register/` | Đăng ký |
| `/inspector/` | HTTP Inspector |
| `/dashboard/` | Dashboard Monitoring |
| `/security-lab/` | Security Lab |
| `/users/` | Quản lý người dùng |
| `/profile/` | Hồ sơ cá nhân |
| `/settings/` | Cài đặt |
| `/admin/` | Django Admin |

## 9. REST API

| Method | Endpoint | Chức năng |
|---|---|---|
| POST | `/api/user/` | Đăng ký tài khoản |
| GET | `/api/user/` | Danh sách người dùng |
| DELETE | `/api/user/{id}/` | Xóa tài khoản theo quyền |
| POST | `/api/login/` | Đăng nhập |
| POST | `/api/token/refresh/` | Làm mới Access Token |
| POST | `/api/logout/` | Đăng xuất |
| GET | `/api/update-profile/` | Xem hồ sơ |
| PUT/PATCH | `/api/update-profile/` | Cập nhật hồ sơ |
| GET | `/api/browser-session/` | Kiểm tra phiên trình duyệt |
| GET | `/api/monitoring/logs/` | Nhật ký HTTP |
| GET | `/api/monitoring/logs/export/` | Xuất nhật ký CSV |

Các Endpoint được bảo vệ yêu cầu thông tin xác thực và quyền truy cập phù hợp.

Chi tiết tham khảo tại `docs/API_CONTRACT.md`.

## 10. Kiểm thử

Kiểm tra cấu hình Django:

```bash
python manage.py check
```

Kiểm tra tính đồng bộ của migration:

```bash
python manage.py makemigrations --check --dry-run
```

Chạy toàn bộ kiểm thử Backend:

```bash
python manage.py test --noinput
```

Kiểm thử logic xác thực giao diện:

```bash
node scripts/test_auth_ui.cjs
```

Kiểm thử API bằng bộ Postman Collection trong thư mục `postman/`.

Các nhóm kiểm thử bao gồm:

- Authentication.
- Authorization.
- Browser Session.
- Django Admin SSO.
- API Processing.
- HTTP Monitoring.
- Security Lab.
- Web UI.

## 11. Bảo mật và giới hạn triển khai

- Kiểm tra quyền truy cập tại máy chủ.
- Xác thực JWT và quản lý phiên đăng nhập.
- Bảo vệ yêu cầu thay đổi dữ liệu bằng CSRF đối với các luồng sử dụng cookie.
- Sử dụng cookie xác thực HttpOnly.
- Giới hạn tần suất yêu cầu đăng nhập API.
- Sử dụng HTTP Security Headers.
- Không lưu thông tin xác thực nhạy cảm trong nhật ký HTTP.
- Không đưa cơ sở dữ liệu, khóa bí mật hoặc mật khẩu lên repository.

Dự án được thiết kế phục vụ học tập và thực nghiệm cục bộ. Không sử dụng Django Development Server để triển khai production.

## 12. Quy trình phát triển

| Nhánh | Mục đích |
|---|---|
| `main` | Phiên bản ổn định |
| `develop` | Tích hợp và kiểm thử |
| `feature/backend` | Phát triển Backend |
| `feature/frontend` | Phát triển giao diện |
| `feature/security` | Xác thực và bảo mật |
| `feature/monitoring` | Giám sát và kiểm thử |

Các thay đổi cần được kiểm thử trước khi tích hợp vào nhánh `develop`.

Không commit các file:

- `.env`
- `.local-secret`
- `.venv/`
- `*.sqlite3`
- Các bản sao lưu cơ sở dữ liệu.
- Token, mật khẩu và khóa bí mật.

## 13. Tài liệu kỹ thuật

- [Phạm vi dự án](docs/PROJECT_CONTEXT.md)
- [Kiến trúc hệ thống](docs/ARCHITECTURE.md)
- [API Contract](docs/API_CONTRACT.md)
- [Cơ sở dữ liệu](docs/DATABASE_SCHEMA.md)
- [Kế hoạch kiểm thử](docs/TEST_PLAN.md)
- [Trạng thái dự án](docs/INITIALIZATION_STATUS.md)
- [Lịch sử thay đổi](docs/CHANGELOG.md)
- [Tài liệu nội bộ](docs/internal/README.md)

## 14. Lịch sử phát triển

| Phiên bản | Nội dung |
|---|---|
| v0.1.0 | Khởi tạo kiến trúc và mã nguồn |
| v0.2.0 | Tích hợp các chức năng MVP |
| v0.3.0 | Nâng cấp xử lý HTTP, Monitoring và Security Lab |
| v0.4.0 (đề xuất) | Hoàn thiện xác thực, phân quyền, SSO và Django Admin |

---

**HTTP Data Processing Lab**

Học viện Kỹ thuật Mật mã — 2026

Dự án phục vụ mục đích học tập, nghiên cứu và thực nghiệm giao thức HTTP.


## Giao diện và hướng dẫn sử dụng (10/12/2026)

- Bắt đầu tại `/`, sau đó đọc `/guide/`. Hướng dẫn chi tiết: [USER_GUIDE](docs/USER_GUIDE.md).
- Menu Giao thức HTTP: `/playground/`, `/inspector/`, `/fuzzing/`.
- Menu Bảo mật HTTP: `/xss/stored/`, `/xss/reflected/`, `/rate-limiting/`, `/access-control/`.
- Lịch sử metadata cá nhân: `/history/`, có bộ lọc loại và PASS/FAIL/HTTP 4xx.
- Quản trị theo quyền: Dashboard, `/monitoring/requests/`, `/monitoring/security/`, Người dùng; Django Admin tiếp tục theo RBAC hiện có.
- Trang chủ độc lập với danh mục API. Danh mục nằm trong Inspector; Inspector chỉ quan sát các request do công cụ gửi, không bắt toàn bộ lưu lượng mạng.
- Các trang bài học tái sử dụng engine thực hành hiện có, không bổ sung backend API hay migration. XSS tiếp tục dùng iframe sandbox, rate/fuzzing tiếp tục giới hạn hiện có.
- Nếu server đang chạy với template cache, khởi động lại **server của bạn** để tải template mới. Không dừng server của teammate.

Chạy Windows từ thư mục repo, dùng môi trường đã có ở thư mục cha:

```powershell
..\.venv\Scripts\python.exe manage.py check
..\.venv\Scripts\python.exe manage.py migrate --plan
..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Đọc [báo cáo triển khai và kiểm thử giao diện](docs/UI_REDESIGN_VERIFICATION.md) để biết file sửa, kết quả thực tế và giới hạn kiểm chứng. Không có commit, push hoặc PR tự động.
