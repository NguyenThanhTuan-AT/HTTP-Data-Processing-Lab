# Stored XSS

## Mục tiêu

Minh họa sự khác biệt giữa lưu dữ liệu và xử lý dữ liệu khi xuất HTML. Cùng một nội dung đã lưu có thể được diễn giải thành script hoặc hiển thị thành văn bản tùy cách xử lý đầu ra.

## Quy trình thực nghiệm

1. Người dùng (vai trò **Attacker**, `attacker_demo`) chọn mẫu GET, POST, PUT, PATCH, DELETE hoặc CUSTOM và lưu payload vào bảng `research_xsspayload`.
2. Chọn bối cảnh **Người xem trang (Victim)** (`victim_demo`, `lab_admin` hoặc `guest`) và trạng thái **cờ Cookie HttpOnly** (Tắt / Bật). Lưu payload chưa làm thay đổi bảng dữ liệu ứng dụng.
3. **Không escape:** script được tái tạo từ cú pháp Lab hợp lệ và chạy trong iframe cô lập hiển thị khung bình luận trực quan; khi `HttpOnly` tắt, payload minh họa việc đọc `document.cookie` mô phỏng (`sessionid`), còn khi `HttpOnly` bật thì bị chặn đọc cookie nhưng vẫn kích hoạt thao tác dữ liệu qua ngữ cảnh phiên.
4. **Có escape:** source được HTML-escape, hiển thị như văn bản thuần, không kích hoạt thao tác dữ liệu và không lộ cookie phiên.
5. Trang chính kiểm tra tín hiệu thực thi trước khi gửi yêu cầu tới API dữ liệu giả. HTTP Inspector và bảng đối chiếu hiển thị kết quả (bao gồm cột trạng thái lộ cookie mô phỏng).

Iframe sử dụng sandbox và CSP (`script-src 'nonce-...'`, `style-src 'nonce-...'`, `connect-src 'none'`, không có `allow-same-origin`), không được gọi mạng hay form trực tiếp. Lab chỉ chấp nhận cú pháp thực nghiệm đã định nghĩa, không thực thi JavaScript tùy ý.

## Các mẫu thực nghiệm

| Method | Tác động lên dữ liệu giả |
| --- | --- |
| GET | Đọc danh sách hoặc bản ghi |
| POST | Tạo bản ghi, ID tự tăng |
| PUT | Thay thế tên và số lượng |
| PATCH | Cập nhật trường được chọn |
| DELETE | Xóa một bản ghi, nhóm ID hoặc toàn bộ |
| CUSTOM | Kết hợp 1–20 thao tác |

Dữ liệu trong `research_xssitem` được giữ độc lập với CRUD chính. POST cộng dồn tối đa 500 bản ghi. Source tối đa 8000 byte; lưu tối đa 200 payload.

## So sánh và khôi phục

Chạy hai chế độ với cùng payload, quan sát dữ liệu ngay trước và sau từng lượt. Có escape không hoàn tác thay đổi do lần thực thi trước đó. Chọn **Xem HTML Response** để đọc HTML trả về dưới dạng văn bản trong Inspector.

Menu ⋯ ở mục Dữ liệu ứng dụng cho phép làm mới hoặc khởi tạo lại ba bản ghi mẫu (Laptop, Bàn phím, Màn hình). Khởi tạo lại dữ liệu không xóa payload đã lưu, dữ liệu CRUD hay nhật ký.
