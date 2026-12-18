# Bảo trì dữ liệu và nhật ký

Database của Lab: research.sqlite3. Không xóa file migrations hoặc database của bản archive.

## Trước khi thao tác

Dừng server bằng Ctrl+C. Sử dụng Python của dự án, tại thư mục chứa manage.py. Xuất CSV qua giao diện nếu cần giữ kết quả. Sao lưu khi cần khôi phục; chỉ sao lưu/đổi tên riêng file SQLite sau khi không còn tiến trình sử dụng DB và không còn file -wal/-shm/-journal.

```powershell
Copy-Item -LiteralPath .\research.sqlite3 -Destination ('.\research-backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.sqlite3')
```

## Lệnh quản trị

```powershell
python manage.py lab --help
python manage.py lab logs all
python manage.py lab logs 7
python manage.py lab logs 2
python manage.py lab crud clear
python manage.py lab crud id
python manage.py lab crud reset
```

Mỗi lệnh thay đổi dữ liệu yêu cầu nhập YES. Dùng --yes ở cuối khi đã xác nhận. Không chạy cả danh sách nếu chỉ muốn thực hiện một thao tác.

- logs all xóa toàn bộ Event; logs N xóa Event có created_at nhỏ hơn thời điểm chạy lệnh trừ N × 24 giờ. N là số nguyên dương; giữ log bằng/mới hơn mốc.
- crud clear xóa toàn bộ Item, giữ bộ đếm SQLite.
- crud id reset ID kế tiếp về 1; từ chối nếu Item còn bản ghi.
- crud reset kết hợp xóa Item và reset sequence trong giao dịch.
- Lệnh logs giữ CRUD; lệnh crud giữ Event; cả hai giữ XssItem, XssPayload và StoredDemo. Không xóa file CSV/console.
- Không reset ID của bản ghi tồn tại. ID tiếp theo là 1 nếu không có tiến trình khác tạo bản ghi trước.

## Chỉ khởi tạo lại dữ liệu Stored XSS

Trong tab Stored XSS, menu ⋯ → Khởi tạo lại dữ liệu mẫu → xác nhận. Dữ liệu XssItem trở lại ba bản ghi Laptop, Bàn phím, Màn hình; payload, Item và Event cũ được giữ. Request reset tự tạo Event mới; ID tự tăng về sau không nhất thiết bắt đầu ở 4.

## Bắt đầu toàn bộ Lab từ DB mới

Đây là thao tác khác với lệnh crud reset. DB hiện tại được giữ làm backup, dữ liệu đang dùng sẽ mới hoàn toàn.

```powershell
$backup = '.\research-backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.sqlite3'
Move-Item -LiteralPath .\research.sqlite3 -Destination $backup -ErrorAction Stop
python manage.py migrate
```

Chỉ khi đổi tên và migrate thành công, chạy server. DB mới có Item/payload/Event trống và ba XssItem mẫu. Nếu migrate lỗi, giữ bản sao lưu và xử lý lỗi trước khi chạy server. Không dùng flush để mong seed migration tự thực hiện lại.
