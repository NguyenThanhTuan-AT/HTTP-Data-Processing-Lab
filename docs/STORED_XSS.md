# Stored XSS

## Mục tiêu

Minh họa sự khác biệt giữa lưu dữ liệu và xử lý dữ liệu khi xuất HTML. Cùng một nội dung đã lưu có thể được diễn giải thành script hoặc hiển thị thành văn bản tùy cách xử lý đầu ra.

## Quy trình thực nghiệm

1. Người dùng (vai trò **Attacker**, `attacker_demo`) chọn mẫu DOM, COOKIE, GET, POST, PUT, PATCH, DELETE hoặc CUSTOM và bấm **Cài bình luận chứa mã độc** để lưu payload vào bảng `research_xsspayload`.
2. Chọn bối cảnh **Tài khoản đang đăng nhập (Victim)** (`victim_demo`, `lab_admin` hoặc `guest`) và trạng thái **cờ Cookie HttpOnly** (Tắt / Bật). Lưu payload chưa làm thay đổi bảng dữ liệu ứng dụng.
3. **Mở trang (Không escape):** trang thiếu Output Encoding cho phép script hợp lệ chạy trong iframe sandbox cô lập (`script-src 'unsafe-inline'`, không cấp `nonce` của server cho mã nhúng). Chỉ hành vi được yêu cầu xuất hiện: DOM đổi nội dung phần tử thử nghiệm bằng `textContent`; COOKIE kiểm tra khả năng đọc phiên theo cờ `HttpOnly` (đồng thời backend phát hành tiêu đề `Set-Cookie: lab_xss_session=...` thực tế có/không có `HttpOnly` trên phản hồi HTTP); HTTP đề nghị trang chính gửi request dữ liệu qua cầu nối kiểm soát.
4. **Mở trang (Có escape):** source được HTML-escape, hiển thị như văn bản thuần kèm chính sách phòng vệ theo chiều sâu `script-src 'nonce-...'`; script báo cáo của Lab vẫn xác nhận trạng thái nhưng không thực thi payload.
5. Trang chính kiểm tra origin opaque, nguồn iframe, run ID, mode, Victim, HttpOnly, danh sách thao tác và bằng chứng cục bộ trước khi gửi request HTTP hợp lệ. Chỉ HTTP được gửi tới API dữ liệu. HTTP Inspector hiển thị mã HTTP thật; bảng đối chiếu tách DOM, COOKIE, HTTP, quyền truy cập và SQLite. DOM/COOKIE riêng không gọi API dữ liệu; GET tải iframe, lưu payload và làm mới nhật ký là thao tác quản lý Lab, không phải HTTP của payload.

## Xác thực và phân quyền giả lập

Backend kiểm tra Authorization trên riêng API `/api/research/xss/data/`. Hai token công khai `Bearer xss-user-demo` và `Bearer xss-admin-demo` đại diện cho User và Admin; không gửi token là Guest. Không dùng tài khoản, session hay cookie thật; token khác bị từ chối 401. Cookie và HttpOnly vẫn là mô phỏng độc lập với token.

| Method | Guest | User | Admin |
| --- | --- | --- | --- |
| GET | 200 | 200 | 200 |
| POST | 401 | 201 | 201 |
| PUT / PATCH | 401 | 200 | 200 |
| DELETE | 401 | 403 | 200 |

Mã kỳ vọng xét quyền trước, sau đó xét dữ liệu hiện tại (404 nếu ID không tồn tại, 409 nếu POST chạm giới hạn). Yêu cầu bị từ chối không thay đổi SQLite. Kéo theo đó, script có thể thực thi nhưng thao tác ghi bị backend từ chối. Đây là ma trận quyền thử nghiệm theo phương thức, không phải phân quyền tài khoản thật hoặc theo quyền sở hữu bản ghi. Nút khởi tạo dữ liệu là thao tác quản lý Lab riêng, dùng danh tính Admin demo đã công khai, không phụ thuộc lựa chọn Victim.

Iframe sử dụng sandbox và CSP (`script-src 'nonce-...'`, `style-src 'nonce-...'`, `connect-src 'none'`, không có `allow-same-origin`), không được gọi mạng hay form trực tiếp. Lab chỉ chấp nhận cú pháp thực nghiệm đã định nghĩa, không thực thi JavaScript tùy ý.

## Các mẫu thực nghiệm

| Mẫu | Hành vi |
| --- | --- |
| DOM | Thay đổi textContent của phần tử thử nghiệm trong iframe; không gọi API dữ liệu |
| COOKIE | Đọc dữ liệu cookie phiên giả lập nếu Victim có phiên và HttpOnly tắt; không gọi API dữ liệu |
| GET | Đọc danh sách hoặc bản ghi |
| POST | Tạo bản ghi, ID tự tăng |
| PUT | Thay thế tên và số lượng |
| PATCH | Cập nhật trường được chọn |
| DELETE | Xóa một bản ghi, nhóm ID hoặc toàn bộ |
| CUSTOM | Kết hợp 1–20 thao tác cục bộ và HTTP |

### Cú pháp có giới hạn

```html
<script>lab.demo("DOM", {"text":"Nội dung được đổi"});</script>
<script>lab.demo("COOKIE", {});</script>
<script>lab.demo("PATCH", {"id":1,"quantity":2});</script>
```

Mỗi mẫu là một payload riêng. Với CUSTOM:

```html
<script>
lab.sequence([
  {"action":"DOM","params":{"text":"Đã đổi"}},
  {"action":"COOKIE","params":{}},
  {"method":"POST","params":{"name":"USB","quantity":2}},
  {"method":"GET","params":{}}
]);
</script>
```

Dùng `action` cho DOM/COOKIE và `method` cho HTTP. DOM chỉ chấp nhận text dài 1–200 ký tự, không chọn tùy ý phần tử hoặc HTML. COOKIE chỉ chấp nhận object rỗng, không chỉ định nơi nhận; không đọc `document.cookie` thật và giá trị cookie giả lập không được gửi qua postMessage. Guest không có cookie; User/Admin có thể đọc giá trị mô phỏng khi tắt HttpOnly; khi bật thì giá trị không được đưa vào HTML. Payload HTTP không nhận fixture cookie. CUSTOM chạy các hành vi cục bộ trong iframe theo thứ tự tương đối, sau đó bridge chạy riêng các HTTP theo thứ tự tương đối; không hỗ trợ dùng kết quả HTTP cho thao tác DOM/cookie kế tiếp.

Dữ liệu trong `research_xssitem` được giữ độc lập với CRUD chính. POST cộng dồn tối đa 500 bản ghi. Source tối đa 8000 byte; lưu tối đa 200 payload.

## So sánh và khôi phục

Chạy hai chế độ với cùng payload, cùng Victim và trạng thái HttpOnly. Bảng đối chiếu chỉ ghép kết quả đúng ba điều kiện này. Với lượt chứa HTTP, hai GET quan sát đọc bảng XssItem trước/sau và hiển thị snapshot trong mục SQLite; không tính chúng vào HTTP của payload. Mẫu chỉ DOM/COOKIE không đọc lại bảng vì không gọi API dữ liệu, nên ghi Không áp dụng ở số bản ghi; không có thao tác ghi. Có escape không hoàn tác thay đổi do lần thực thi trước đó. Để so sánh DELETE giữa Guest, User và Admin, bấm **Khôi phục mẫu**, dùng cùng payload DELETE một ID có tồn tại, lần lượt chạy Guest, User rồi Admin; 401 và 403 giữ nguyên dữ liệu, 200 xóa bản ghi. Chọn **Xem HTML** để đọc HTML và header `Set-Cookie` / `Content-Security-Policy` trả về dưới dạng văn bản trong HTTP Inspector.

Nút **Làm mới** và **Khôi phục mẫu** ở mục *Kho thiết bị (SQLite)* cho phép tải lại danh sách hoặc khôi phục lại ba bản ghi mẫu (Laptop, Bàn phím, Màn hình). Khởi tạo lại dữ liệu không xóa payload đã lưu, dữ liệu CRUD hay nhật ký. Để khôi phục hoàn toàn riêng Stored XSS (ba bản ghi mẫu, không còn payload), dừng server và chạy `python manage.py lab xss reset`, nhập `YES`, sau đó khởi động lại server và tải lại trang. CRUD và nhật ký vẫn được giữ nguyên.

## Giới hạn mô hình

DOM là thay đổi thật trong iframe; HTTP và thao tác SQLite là thật nhưng dành riêng dữ liệu thử nghiệm. Session, cookie, HttpOnly và danh tính là mô phỏng. Script được tái tạo từ cú pháp đã kiểm tra, không phải môi trường XSS tùy ý hoặc bằng chứng chiếm tài khoản thật. Nhật ký Event vẫn ghi các request quản lý/thực nghiệm theo cơ chế chung.
