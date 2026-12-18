# Quản trị SQLite

Database của ứng dụng là `research.sqlite3`. Dừng server bằng Ctrl+C trước khi bảo trì; chạy lệnh tại thư mục chứa manage.py với môi trường Python đã kích hoạt.

## Xóa nhật ký HTTP

| Lệnh | Thao tác |
| --- | --- |
| `python manage.py lab logs all` | Xóa toàn bộ Event |
| `python manage.py lab logs 7` | Xóa Event cũ hơn 7 ngày |
| `python manage.py lab logs 2` | Xóa Event cũ hơn 2 ngày |

Số ngày là số nguyên dương, mỗi ngày tính 24 giờ từ thời điểm chạy lệnh. Không xóa dữ liệu CRUD hoặc Stored XSS.

## Xóa dữ liệu CRUD

| Lệnh | Thao tác |
| --- | --- |
| `python manage.py lab crud clear` | Xóa Item, giữ bộ đếm ID |
| `python manage.py lab crud id` | Đặt ID tiếp theo về 1 khi Item trống |
| `python manage.py lab crud reset` | Xóa Item và đặt lại ID |

Các lệnh trên giữ nguyên Event, XssItem và payload. ID hiện có không bị đánh số lại.

Nhập `YES` để xác nhận. Thêm `--yes` vào cuối lệnh nếu cần chạy không hỏi lại.

```powershell
python manage.py lab --help
```

## Sao lưu

Sau khi dừng server và bảo đảm không còn tiến trình sử dụng SQLite:

```powershell
Copy-Item -LiteralPath .\research.sqlite3 -Destination ('.\research-backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.sqlite3')
```

Nếu còn tệp phụ -wal, -shm hoặc -journal, không sao chép hay đổi tên riêng file chính.

## Khởi tạo database mới

Đổi tên database để giữ bản sao lưu, sau đó chạy migration.

```powershell
$backup = '.\research-backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.sqlite3'
Move-Item -LiteralPath .\research.sqlite3 -Destination $backup -ErrorAction Stop
python manage.py migrate
```

Chỉ chạy server khi đổi tên và migration đều thành công. Database mới chứa ba sản phẩm mẫu Stored XSS; bảng CRUD, payload và nhật ký trống. Không xóa thư mục migrations.
