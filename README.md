# HTTP Data Processing Lab

Ứng dụng thực nghiệm xử lý dữ liệu và bảo mật giao thức HTTP bằng Django, Django REST Framework, SQLite và JavaScript. Lab dùng request HTTP thật, dữ liệu giả và chỉ phục vụ trên localhost, không phải hệ thống production hoặc ứng dụng có tài khoản thật.

## Khởi động trên Windows

Tại thư mục dự án, dùng Python 3.12 và môi trường ảo của nhóm:

```powershell
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\.venv\Scripts\python.exe manage.py check
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001
```

Mở http://127.0.0.1:8001/. Nếu máy mới chưa có môi trường ảo, tạo bằng `python -m venv .venv` và thay interpreter ở các lệnh bằng `.\.venv\Scripts\python.exe`. Khi đã kích hoạt môi trường, chỉ cần `python manage.py ...`. Dừng server bằng Ctrl+C tại đúng terminal; đổi cổng nếu bận. Không bind địa chỉ ngoài localhost.

Database hiện tại là **research.sqlite3**; migration 0003 tạo dữ liệu Stored XSS V2 với ba sản phẩm mẫu. Sao lưu DB trước khi nâng cấp. Không sử dụng db.sqlite3 của bản archive.

## Nội dung thực nghiệm

| Phần | Chức năng |
|---|---|
| Ứng dụng xử lý dữ liệu | GET, POST, PUT, PATCH, DELETE; query theo tên/số lượng; JSON headers và body chỉnh được |
| Kiểm tra dữ liệu JSON | Hợp lệ, sai cú pháp, sai kiểu, thiếu trường; POST nguyên văn và đối chiếu Item trước/sau |
| Định dạng và nén dữ liệu | Cùng dataset 1–500 hàng, JSON/CSV × identity/GZip; đo số byte và thời gian |
| Bảo mật HTTP: xác thực và phân quyền | Danh tính giả, bốn ca thiếu/sai xác thực, reader, writer: 401/401/403/200 |
| Bảo mật HTTP: giới hạn yêu cầu | 5 request trong 60 giây mỗi danh tính; 1–8 request tuần tự; 429 khi vượt giới hạn |
| Bảo mật HTTP: Stored XSS V2 | Lưu nhiều payload, so sánh Có escape/Không escape; GET/POST/PUT/PATCH/DELETE/CUSTOM trên bảng dữ liệu giả riêng |

Sáu vùng thao tác thuộc bốn nhóm nghiên cứu. Mỗi vùng dùng chung HTTP Inspector: kéo thanh dọc giữa hai cột (mặc định 59:41, giới hạn 35–65%); nhấp đúp khôi phục, bàn phím mũi tên điều chỉnh. Tỷ lệ ghi nhớ trong trình duyệt; màn hình hẹp tự xếp dọc. Các ô code cuộn và kéo giãn chiều cao; lựa chọn JSON dễ đọc có thể tắt để xem nguyên văn.

## Cơ chế HTTP và an toàn

- Chỉ root-relative path trong `/api/research/`, kể cả route không tồn tại. URL ngoài phạm vi, traversal và redirect bị chặn; không có proxy ra ngoài.
- Header editor không hợp lệ được gửi riêng đến API kiểm tra headers; API đích không chạy. Backend phân biệt parsing, validation, media type. DELETE CRUD thành công trả 200 với message và ID; ID không tồn tại trả 404.
- Inspector hiển thị request do Lab cấu hình, response thực nhận dưới dạng văn bản; một số trường request được che. Header tự sinh của browser không quan sát đầy đủ. JSON định dạng chỉ đổi khoảng trắng ngoài chuỗi.
- Thời gian browser gồm đọc body; server ms kết thúc trước ghi log. GZip: browser hiển thị byte sau giải nén; header X-Lab-Encoded-Bytes ghi byte entity. Tỷ lệ tiết kiệm = (1 − encoded/uncompressed) × 100%.
- Stored XSS V2 lưu source trong SQLite, chỉ nhận cú pháp Lab được cho phép. Một iframe ẩn sandbox/CSP chứng minh tín hiệu thực thi; trang chính kiểm tra tín hiệu rồi gọi API dữ liệu giả. Không chạy JavaScript tùy ý, không gửi dữ liệu ra ngoài. Có escape không hoàn tác dữ liệu từ lần Không escape.
- HTTP log lưu metadata tối đa 500 Event, UI hiển thị 30; không lưu query, headers, body. CSV log lấy từ SQLite; CSV kết quả thực nghiệm là dữ liệu phiên trang. Tải lại trang mất kết quả phiên, không xóa DB. Đặt lại form chỉ nạp đầu vào.

## Quản trị dữ liệu

Dừng server, xuất CSV/sao lưu nếu cần, rồi chạy trong terminal tại thư mục dự án với môi trường Python đã kích hoạt:

| Lệnh | Tác động |
|---|---|
| `python manage.py lab logs all` | Xóa toàn bộ Event |
| `python manage.py lab logs 7` | Xóa Event cũ hơn 7 × 24 giờ |
| `python manage.py lab logs 2` | Xóa Event cũ hơn 2 × 24 giờ |
| `python manage.py lab crud clear` | Xóa Item, giữ bộ đếm ID |
| `python manage.py lab crud id` | Đặt ID tiếp theo về 1, chỉ khi Item trống |
| `python manage.py lab crud reset` | Xóa Item và reset ID trong một giao dịch |
| `python manage.py lab --help` | Trợ giúp |

Mặc định yêu cầu nhập YES; thêm `--yes` nếu đã xác nhận thao tác. Các lệnh logs/crud không tác động XssItem hoặc XssPayload. Menu ⋯ trong Stored XSS có Khởi tạo lại dữ liệu mẫu, giữ payload và CRUD. Xem [quản trị đầy đủ](docs/MAINTENANCE.md).

## Kiểm thử

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --noinput
node --check research/static/research.js
node --check research/static/security.js
node scripts/test_research_ui.cjs
node scripts/test_security_ui.cjs
```

Kiểm thử HTTP thật trên DB riêng:

```powershell
python scripts/run_isolated_lab.py --port 8016
```

Trong terminal khác, thay đúng tên database mới được launcher in ra:

```powershell
python scripts/run_experiments.py --port 8016 --isolated-db .verification/isolated-YYYYMMDD-HHMMSS-xxxxxx.sqlite3 --output .verification/my-run.csv
```

Script kiểm tra marker DB và từ chối chạy trên DB thường. Chỉ dùng server cô lập. Xem [biên bản kiểm chứng](docs/VERIFICATION.md) để biết số liệu và giới hạn: HTTP, SQLite và kiểm tra JavaScript với DOM giả không thay thế kiểm chứng trình duyệt thực.

## Tài liệu

- [Mục lục tài liệu](docs/README.md) · [API](docs/API.md) · [Hướng dẫn thực hành](docs/HUONG_DAN_THUC_HANH_20261211.md).
- [Ba tab bảo mật](docs/BAO_MAT_BA_TAB_20261213.md) · [Stored XSS V2](docs/STORED_XSS_V2.md).
- [Quản trị SQLite](docs/MAINTENANCE.md) · [Kiểm chứng](docs/VERIFICATION.md) · [Hướng dẫn báo cáo](docs/REPORT_GUIDE.md).

Các file database, bản sao lưu, CSV và log nội bộ không đưa lên GitHub. Nhánh archive/full-lab chỉ giữ bản cũ; không trộn schema hay chạy chung database.
