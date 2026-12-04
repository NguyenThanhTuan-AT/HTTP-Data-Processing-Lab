# HTTP Data Processing Lab

Tên đề tài: **Ứng dụng xử lý dữ liệu trong giao thức HTTP**.

Bộ khởi tạo mới ngày 04/12/2026, dựa trên hội thoại và 12 mục checklist ảnh. **Chưa tìm thấy V1**, chưa xác nhận tương thích với V1, chưa phải sản phẩm MVP hoàn chỉnh. Xem `docs/INITIALIZATION_STATUS.md` để biết kết quả thực tế.

## Chạy trên Windows (Python 3.12, Git)

Repo private: https://github.com/NguyenThanhTuan-AT/HTTP-Data-Processing-Lab . Thành viên phải chấp nhận lời mời trước khi clone. Đã có main, develop và 4 nhánh feature trên remote; chưa xác nhận cả 4 người có quyền/chạy thành công.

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

## Thử API

```powershell
$body = @{username='student01'; email='student01@example.com'; fullname='Sinh viên'; password='Lab-Example-9274!'} | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/api/user/ -Method Post -ContentType application/json -Body $body
$login = @{username='student01'; password='Lab-Example-9274!'} | ConvertTo-Json
$tokens = Invoke-RestMethod http://127.0.0.1:8000/api/login/ -Method Post -ContentType application/json -Body $login
$headers = @{Authorization="Bearer $($tokens.access)"}
Invoke-RestMethod http://127.0.0.1:8000/api/update-profile/ -Headers $headers
```

Đây là dữ liệu minh họa cho máy cục bộ, không phải kết quả thực nghiệm. Lần đăng ký thứ hai cùng dữ liệu phải trả 400.

## Phạm vi hiện tại

Có: API tài khoản, JWT, nhật ký metadata và thống kê cho admin, trang khởi tạo, migrations và kiểm thử tích hợp.

Chưa có: giao diện nghiệp vụ hoàn chỉnh, HTTP Inspector, Dashboard trực quan, thực nghiệm XSS. `/lab/` trả 501 cho admin để thể hiện rõ chưa triển khai. Chỉ chạy local; chưa kiểm chứng triển khai production.

Đọc theo thứ tự: `PROJECT_CONTEXT`, `ARCHITECTURE`, `API_CONTRACT`, `DATABASE_SCHEMA`, `OWNERSHIP`, `AI_RULES`, `TASKS` trong `docs/`. Xác nhận từng người theo `docs/MEMBER_CONFIRMATION.md`.
