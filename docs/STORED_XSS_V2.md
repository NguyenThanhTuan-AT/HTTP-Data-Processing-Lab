# Stored XSS V2 — thực hành

Module Stored XSS dùng **hai bảng SQLite riêng**: `research_xsspayload` lưu nguyên văn payload; `research_xssitem` lưu dữ liệu giả tích lũy. Bảng Item CRUD, fixture cũ và các module khác không bị tác động. Migration 0003 tạo bảng và nạp Laptop, Bàn phím, Màn hình.

## Thao tác

1. Chọn GET/POST/PUT/PATCH/DELETE/CUSTOM; sửa tham số trong mẫu, bấm Lưu payload (201). Lưu không kích hoạt.
2. Chọn bản ghi đã lưu trong danh sách. Truy xuất **Không escape** hoặc **Có escape**. Không tự động reset.
3. Backend đọc payload từ SQLite, kiểm tra cú pháp giới hạn. Không escape cho chạy script được tái tạo từ cú pháp hợp lệ trong iframe ẩn sandbox allow-scripts, CSP không cho mạng/form, không allow-same-origin. Có escape hiển thị văn bản, script mẫu không thực thi.
4. Trang chính kiểm tra origin null, WindowProxy, run token và boolean. Chỉ sau bằng chứng hợp lệ, trang chính gửi các HTTP request theo thao tác đã được backend kiểm tra tới API dữ liệu giả. Iframe không gọi API trực tiếp, không quyết định URL hay truyền mã tùy ý.
5. Bảng đọc lại SQLite thật. Inspector xem từng request/response và nút Xem HTML Response đọc tài liệu dưới dạng văn bản (không thực thi). Kết quả đối chiếu dùng ảnh chụp dữ liệu ngay trước và sau mỗi lần chạy; có escape không hoàn tác tác động lượt trước.
6. Menu ⋯ có Làm mới dữ liệu và Khởi tạo lại dữ liệu mẫu (có xác nhận); giữ nguyên payload và CRUD chính.

## Cú pháp

Chỉ nhận thẻ script chứa một lệnh `lab.demo("METHOD", {...});` hoặc `lab.sequence([{ "method": "...", "params": {...} }, ...]);`. Đây là cú pháp học tập riêng, không phải JavaScript tùy ý. Tối đa 8000 byte, 200 payload; CUSTOM tối đa 20 thao tác; dữ liệu giả tối đa 500 bản ghi. Mã không hợp lệ trả 400.

| Method | Tham số |
| --- | --- |
| GET | {} hoặc {"id": 1} |
| POST | {"name": "Chuột", "quantity": 5} |
| PUT | {"id": 1, "name": "Laptop Pro", "quantity": 8} |
| PATCH | {"id": 1, "quantity": 1} hoặc name |
| DELETE | {"id": 3}, {"ids": [1, 3]}, hoặc {"all": true} |

CUSTOM kết hợp các thao tác trên. POST liên tiếp tạo ID tự tăng; DELETE có thể xóa hết, GET danh sách rỗng vẫn 200. ID không tồn tại trả 404 cho GET/PUT/PATCH/DELETE đơn. RESET là thao tác rõ ràng, không chạy khi đổi chế độ.

## API

- GET/POST `/api/research/xss/payloads/`: danh sách + dữ liệu hiện tại / lưu source (201).
- GET `/api/research/xss/render/ID/?mode=vulnerable|escaped&run=...`: HTML có CSP sandbox; run token 16–80 ký tự.
- GET/POST/PUT/PATCH/DELETE `/api/research/xss/data/`: dữ liệu giả, GET/DELETE dùng query id/ids/all, POST/PUT/PATCH JSON.
- POST `/api/research/xss/data/reset/`: {"confirm":true}.

Các API fixture cũ `xss/store/`, `xss/render/` vẫn giữ để tương thích script kiểm chứng cũ; giao diện hiện tại không gọi chúng. Các ảnh và báo cáo trước V2 mô tả phiên bản cũ, không phải bằng chứng mới.

**Phạm vi:** thực thi JavaScript có thật trong sandbox, request HTTP thật do trang chính làm trung gian, SQLite thật. Không mô phỏng tấn công ứng dụng production, không cấp quyền truy cập API ngoài namespace dữ liệu giả, không gửi dữ liệu ra ngoài Lab. Không khẳng định bảo vệ mọi loại XSS.
