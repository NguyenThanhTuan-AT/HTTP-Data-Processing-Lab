# HTTP Data Processing Lab

Hệ thống thực nghiệm xử lý dữ liệu và bảo mật giao thức HTTP phục vụ học tập. Ứng dụng sử dụng Django, Django REST Framework, SQLite và JavaScript, hoạt động trên localhost với dữ liệu giả.

## Chức năng

| Nội dung | Thực nghiệm |
| --- | --- |
| Xử lý dữ liệu | GET, POST, PUT, PATCH, DELETE; tìm kiếm và lọc dữ liệu |
| Kiểm tra JSON | Phân tích cú pháp, kiểm tra kiểu và trường dữ liệu |
| Định dạng và nén | So sánh JSON, CSV và GZip |
| Bảo mật HTTP | Xác thực và phân quyền, giới hạn yêu cầu, Stored XSS trong môi trường sandbox |

Thực nghiệm Stored XSS sử dụng hai vùng sandbox để so sánh cách hiển thị dữ liệu có và không có escape. Các hành vi liên quan đến cookie và phiên sử dụng dữ liệu giả lập. Phần bình luận mở rộng sử dụng tài khoản Django thử nghiệm và mặc định không xuất hiện trong menu.

HTTP Inspector hiển thị request, response, mã trạng thái, thời gian xử lý và kích thước dữ liệu. Người dùng có thể điều chỉnh chiều rộng vùng thao tác và Inspector, xem JSON nguyên văn hoặc định dạng, xuất kết quả thực nghiệm và nhật ký HTTP dưới dạng CSV.

## Cài đặt và chạy

Yêu cầu Python 3.12. Tại thư mục dự án:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

Truy cập http://127.0.0.1:8000/. Nếu đã có môi trường ảo, sử dụng môi trường đó thay vì tạo lại.

Database được lưu trong `research.sqlite3`. Chỉ chạy ứng dụng trên localhost; không sử dụng thông tin xác thực hoặc dữ liệu cá nhân thật.

## Cấu trúc dự án

```
config/           Cấu hình Django
research/         Mô hình dữ liệu, API, middleware và giao diện
docs/             Tài liệu kỹ thuật và hướng dẫn
scripts/          Công cụ chạy và kiểm thử
manage.py         Lệnh quản lý Django
requirements.txt  Thư viện Python
```

## Chạy kịch bản thực nghiệm Python tự động

Dự án cung cấp bộ kịch bản Python chuẩn (chỉ dùng thư viện chuẩn `urllib`, `gzip`, `csv`, `sqlite3`) để tái lập và kiểm chứng toàn bộ 4 nhóm thực nghiệm trên cơ sở dữ liệu cô lập:

```powershell
# Terminal 1: Khởi chạy server với DB cô lập trong .verification/
.\.venv\Scripts\python.exe scripts/run_isolated_lab.py --port 8133

# Terminal 2: Chạy kịch bản tự động (thay tên file isolated-*.sqlite3 do Terminal 1 in ra)
.\.venv\Scripts\python.exe scripts/run_experiments.py --port 8133 --isolated-db .verification\isolated-<ten-file>.sqlite3
```

## Quản trị dữ liệu

Dừng server trước khi bảo trì. Các lệnh dưới đây yêu cầu nhập `YES` để xác nhận.

```powershell
python manage.py lab logs all
python manage.py lab logs 7
python manage.py lab crud clear
python manage.py lab crud reset
python manage.py lab crud id
python manage.py lab xss reset
python manage.py lab community reset
python manage.py lab --help
```

Thêm `--yes` khi cần chạy không hỏi lại. Xem [hướng dẫn quản trị](docs/MAINTENANCE.md) để biết phạm vi và cách sao lưu dữ liệu.

## Thực nghiệm bình luận mở rộng

```powershell
python manage.py lab community show
python manage.py lab community status
python manage.py lab community hide
```

Tải lại trang sau khi hiện hoặc ẩn. Cấu hình lưu trên máy, không thay đổi API hay dữ liệu. Nếu đã đặt biến môi trường `LAB_SHOW_COMMUNITY_XSS`, biến này được ưu tiên. Xem [hướng dẫn bình luận](docs/COMMUNITY_XSS.md) để tạo tài khoản demo và thực hiện các tình huống quan sát.

## Tài liệu

- [Hướng dẫn sử dụng](docs/USAGE.md)
- [Thiết kế và API](docs/API.md)
- [Thực nghiệm Stored XSS](docs/STORED_XSS.md)
- [Quản trị SQLite](docs/MAINTENANCE.md)
- [Kiểm thử ứng dụng](docs/TESTING.md)
