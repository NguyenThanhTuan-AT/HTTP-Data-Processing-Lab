# Hướng dẫn sử dụng

Chọn nội dung thực nghiệm từ thanh điều hướng bên trái (hỗ trợ thu gọn thành thanh icon). Mở cửa sổ nổi **HTTP Inspector** ở góc dưới bên phải để quan sát mã trạng thái, thời gian, số byte, khung bản tin **Raw HTTP** (chuẩn CRLF HTTP/1.1), response headers và response body. Kéo cạnh trái, cạnh trên hoặc góc trên-trái để thay đổi kích thước cửa sổ Inspector.

## Xử lý dữ liệu

| Method | Endpoint | Thao tác |
| --- | --- | --- |
| GET | `/api/research/items/` | Đọc danh sách |
| POST | `/api/research/items/` | Tạo bản ghi |
| GET | `/api/research/items/ID/` | Đọc theo ID |
| PUT | `/api/research/items/ID/` | Thay thế thông tin |
| PATCH | `/api/research/items/ID/` | Cập nhật một phần |
| DELETE | `/api/research/items/ID/` | Xóa bản ghi |

Với POST và PUT, gửi body JSON gồm tên và số lượng, ví dụ:

```json
{"name":"USB","quantity":5}
```

PATCH có thể gửi riêng `{"quantity":7}`. Lấy ID thực từ response POST để thực hiện các yêu cầu tiếp theo. DELETE thành công trả 200; GET lại ID đã xóa trả 404.

Thử lọc danh sách bằng `/api/research/items/?q=USB&min_quantity=2`.

## Kiểm tra JSON

Chọn lần lượt các mẫu hợp lệ, sai cú pháp, sai kiểu và thiếu trường. Bấm **Gửi JSON** rồi kiểm tra mã trạng thái, nội dung lỗi và số bản ghi trước/sau. Mẫu hợp lệ tạo bản ghi (201); các mẫu sai trả 400 và không làm thay đổi bảng Item nếu không có thao tác đồng thời.

## Định dạng và nén dữ liệu

Chọn cùng số bản ghi, tên và số lượng cho bốn phép đo:

1. JSON không nén.
2. JSON nén GZip.
3. CSV không nén.
4. CSV nén GZip.

Đọc Content-Type, Content-Encoding, số byte trước nén và số byte entity truyền về. Tỷ lệ tiết kiệm được tính bằng `(1 − encoded bytes / uncompressed bytes) × 100%`. Body mà trình duyệt nhận để hiển thị đã được giải nén. Dataset được sinh theo yêu cầu, không ghi vào bảng Item.

## Bảo mật HTTP

### Xác thực và phân quyền

Chọn **Kiểm tra tất cả** hoặc gửi từng ca.

| Ca kiểm tra | Mã trạng thái |
| --- | --- |
| Thiếu xác thực | 401 |
| Sai xác thực | 401 |
| Reader thiếu quyền | 403 |
| Writer đủ quyền | 200 |

### Giới hạn yêu cầu

Chọn danh tính và gửi tuần tự 8 yêu cầu. Với bộ đếm mới, 5 yêu cầu đầu thành công, 3 yêu cầu sau trả 429. Mỗi danh tính có giới hạn riêng trong cửa sổ 60 giây. Chờ hết cửa sổ hoặc khởi động lại server để làm mới cache tiến trình.

### Stored XSS

Chọn DOM để đổi nội dung trong iframe, COOKIE để kiểm tra cookie phiên theo cờ `HttpOnly`, HTTP Method để gọi API dữ liệu hoặc CUSTOM để kết hợp tối đa 20 hành vi. Bấm **Cài bình luận chứa mã độc**, chọn cùng Victim và cờ **Cookie HttpOnly** rồi bấm **Mở trang (Có escape)** và **Mở trang (Không escape)** (kéo thanh chia dọc ở giữa để chỉnh tỷ lệ hai màn hình Attacker | Victim). Chỉ hành vi yêu cầu mới chạy; DOM/COOKIE riêng không phát sinh request API dữ liệu. HTTP có status thật, backend kiểm tra quyền: Guest chỉ GET, User không DELETE, Admin đủ quyền. Bấm **Khôi phục mẫu** để đưa bảng `XssItem` về 3 bản ghi ban đầu. Chi tiết: [Stored XSS](STORED_XSS.md).

## Kết quả và nhật ký

- **Xuất kết quả CSV:** kết quả JSON, nén và bảo mật trong phiên hiện tại.
- **Tải log CSV:** 500 yêu cầu gần nhất được lưu trong SQLite.
- **Làm mới:** đọc lại nhật ký, không xóa dữ liệu.
- **Đặt lại:** khôi phục đầu vào của form, không xóa database.

Tải lại trang sẽ làm mất kết quả thực nghiệm trong phiên trình duyệt. Xuất CSV trước nếu cần lưu lại. Dùng [lệnh quản trị](MAINTENANCE.md) khi cần xóa dữ liệu hoặc nhật ký.
