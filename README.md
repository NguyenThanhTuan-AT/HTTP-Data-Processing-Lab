# HTTP Data Processing Lab

Đề tài: **Ứng dụng xử lý dữ liệu trong giao thức HTTP**.

Dự án được nhóm 4 sinh viên xây dựng mới trong năm 2026, nhằm tìm hiểu xử lý JSON, HTTP Request–Response, xác thực và quan sát luồng dữ liệu. Quản lý tài khoản là nghiệp vụ minh họa. Báo cáo năm 2025 chỉ dùng làm tài liệu tham khảo.

## Trạng thái và mục tiêu

Đây là bộ khung khởi tạo, chưa phải MVP hoàn chỉnh. Quy ước phiên bản khởi tạo là `v0.1.0`; thông tin này không xác nhận đã tạo release hoặc tag.

Đã có trong mã nguồn: API đăng ký, đăng nhập và refresh JWT; xem/cập nhật hồ sơ; quản trị danh sách và xóa tài khoản thường; nhật ký metadata HTTP và API thống kê dành cho admin; trang khởi tạo; migrations và kiểm thử tích hợp.

Chưa triển khai: giao diện nghiệp vụ hoàn chỉnh, HTTP Inspector, Dashboard trực quan, thực nghiệm XSS và chính sách xóa nhật ký định kỳ. `/lab/` hiện trả 501 cho admin. Chưa xác minh triển khai production hoặc khả năng chịu tải.

## Công nghệ

Python 3.12, Django, Django REST Framework, SimpleJWT, SQLite và HTML/CSS/JavaScript; kiến trúc Modular Monolith. Phiên bản thư viện được ghim trong `requirements.txt`.

## Cài đặt trên Windows

Cần Python 3.12, Git và quyền truy cập repository private.

```powershell
git clone https://github.com/NguyenThanhTuan-AT/HTTP-Data-Processing-Lab.git
cd HTTP-Data-Processing-Lab
git switch develop
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Nếu dùng bản thư mục hiện tại, bỏ bước clone/switch. Mở http://127.0.0.1:8000/ để xem trang khởi tạo; `/admin/` dùng tài khoản quản trị vừa tạo. Không có mật khẩu/tài khoản mẫu dùng chung. `.env.example` là hướng dẫn, không tự đọc vào môi trường. Khóa cục bộ tự tạo trong `.local-secret`, không commit. Không cần kích hoạt môi trường bằng Activate.ps1.


## Tài liệu

- [Phạm vi dự án](docs/PROJECT_CONTEXT.md)
- [Kiến trúc](docs/ARCHITECTURE.md)
- [API và hướng dẫn thử cục bộ](docs/API_CONTRACT.md)
- [Cơ sở dữ liệu](docs/DATABASE_SCHEMA.md)
- [Kế hoạch kiểm thử](docs/TEST_PLAN.md)
- [Trạng thái khởi tạo](docs/INITIALIZATION_STATUS.md)
- [Lịch sử thay đổi](docs/CHANGELOG.md)

Quy trình phát triển và kế hoạch nhóm được tách tại [tài liệu nội bộ](docs/internal/README.md).
