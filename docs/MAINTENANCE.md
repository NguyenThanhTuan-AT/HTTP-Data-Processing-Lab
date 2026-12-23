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

## Đặt lại Stored XSS

```powershell
python manage.py lab xss reset
```

Khôi phục Laptop (ID 1, số lượng 10), Bàn phím (ID 2, số lượng 20), Màn hình (ID 3, số lượng 15); xóa toàn bộ payload đã lưu (kể cả payload kiểu cũ). ID sản phẩm tiếp theo là 4 và ID payload tiếp theo là 1. Giữ nguyên Item của CRUD và Event. Khởi động lại server và tải lại trang để xóa kết quả cũ của phiên trình duyệt.

Nhập `YES` để xác nhận. Thêm `--yes` vào cuối lệnh nếu cần chạy không hỏi lại.

## Bình luận và phiên đăng nhập

| Lệnh | Thao tác |
| --- | --- |
| `python manage.py lab community reset` | Xóa bình luận, bản sao thực nghiệm và kết quả quan sát cookie; giữ tài khoản và phiên đăng nhập |
| `python manage.py lab community show` | Hiện mục bình luận mở rộng trên menu |
| `python manage.py lab community hide` | Ẩn mục bình luận mở rộng trên menu |
| `python manage.py lab community status` | Xem cấu hình hiển thị và trạng thái hiệu lực |

Chỉ `reset` yêu cầu xác nhận. Ba lệnh quản lý menu không xóa dữ liệu và có hiệu lực khi tải lại trang. Cấu hình được lưu trong `.verification/community-ui.txt`, mặc định ẩn. Nếu trước đó đã đặt biến `LAB_SHOW_COMMUNITY_XSS`, bỏ biến bằng `Remove-Item Env:LAB_SHOW_COMMUNITY_XSS` trong PowerShell và khởi động lại server để dùng cấu hình lưu.

## Tra cứu lệnh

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
