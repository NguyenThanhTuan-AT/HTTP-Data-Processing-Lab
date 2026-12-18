# Bảo mật HTTP với ba tab — cập nhật 18/12/2026

Ba tab độc lập về đầu vào và kết quả trong phiên. Inspector dùng chung; Xem mở snapshot của response đã nhận, không gửi lại. Chuyển tab hoặc Đặt lại đầu vào không tự xóa DB, cache hay lịch sử kết quả. Khi lần đầu mở tab XSS, Lab đọc danh sách payload và dữ liệu hiện tại.

## Xác thực và phân quyền

Chọn ca, gửi một request GET /api/research/probe/ hoặc Kiểm tra tất cả. Danh tính giả, không phải tài khoản thật.

| Ca | Status |
|---|---:|
| Thiếu Authorization | 401 |
| Sai Authorization | 401 |
| Bearer lab-reader | 403 |
| Bearer lab-writer | 200 |

401 có WWW-Authenticate từ backend; reader hợp lệ nhưng không có quyền writer; writer được truy cập fixture. Chọn Xem để đối chiếu headers/body. Authorization được che phần request; response không bị tự sửa.

## Giới hạn yêu cầu

GET /api/research/rate/. Chọn lab-reader/lab-writer, gửi một hoặc 1–8 request tuần tự. Mỗi danh tính có cache riêng, 5 request/60 giây. Cache mới: 5×200 rồi 3×429 khi gửi 8. Nếu chạy lại trong cửa sổ cũ có thể 429 sớm. Đợi hết cửa sổ hoặc khởi động lại server để làm mới cache. Retry-After bảo thủ 60 giây. Rate ghi quan sát, không gán PASS/FAIL theo ngân sách giả định.

## Stored XSS V2

Chọn GET/POST/PUT/PATCH/DELETE/CUSTOM; lưu payload vào SQLite, chọn lại trong danh sách và truy xuất bằng Có escape/Không escape. Hai chế độ lấy cùng source đã lưu. Không escape chạy script canonical trong một iframe ẩn cô lập; Có escape hiển thị source dưới dạng văn bản. Trang chính kiểm tra tín hiệu trước khi gọi API XssItem giả. Bảng đối chiếu ghi trước/sau mỗi lượt; Có escape không hoàn tác. Xem HTML Response chỉ đọc tài liệu dưới dạng văn bản trong Inspector.

POST tích lũy đến giới hạn 500 XssItem, DELETE theo ID/nhóm/all, CUSTOM tối đa 20 thao tác, payload tối đa 200. Menu ⋯ reset ba mẫu, giữ payload và CRUD chính. Xem [Stored XSS V2](STORED_XSS_V2.md) và [API](API.md).

## Bằng chứng

Kiểm thử backend/HTTP xác minh status, SQLite, HTML/CSP; JavaScript test xác minh logic source/origin và snapshot. Để kết luận hành vi iframe thực tế, thực nghiệm trên browser với DB cô lập; chụp bằng chứng hai chế độ và dữ liệu. Xem [VERIFICATION.md](VERIFICATION.md).
