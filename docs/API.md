# Thiết kế và API hiện tại

Client → Django/DRF → SQLite → response. Database research.sqlite3:

| Model | Nội dung |
|---|---|
| Item | id, name, quantity; tối đa 200 bản ghi CRUD |
| XssItem | id, name, quantity; riêng Stored XSS V2, tối đa 500 |
| XssPayload | id, method, source, created_at; tối đa 200 payload |
| StoredDemo | marker, payload fixture lịch sử |
| Event | thời gian, method, path, status, server ms, body bytes; 500 gần nhất |

## API /api/research/

| Endpoint | Method | Input | Status chính |
|---|---|---|---|
| headers/validate/ | POST | headers_raw nguyên văn | 200/400 |
| items/ | GET | q (≤80 ký tự), min_quantity (0–1000) | 200/400 |
| items/ | POST | name, quantity | 201/400/409/415 |
| items/ID/ | GET | ID thật | 200/404 |
| items/ID/ | PUT | name và quantity | 200/400/404/415 |
| items/ID/ | PATCH | name hoặc quantity | 200/400/404/415 |
| items/ID/ | DELETE | không body | 200/404 |
| dataset/ | GET | count 1–500, name, quantity, representation=json/csv, encoding=identity/gzip | 200/400 |
| probe/ | GET | Authorization: Bearer lab-reader/lab-writer | 200/401/403 |
| rate/ | GET | Authorization như trên | 200/401/429 |
| xss/payloads/ | GET, POST | GET danh sách + items; POST {source} | 200/201/400/409 |
| xss/render/ID/ | GET | mode=vulnerable/escaped, run token 16–80 ký tự | 200/400/404 |
| xss/data/ | GET | không query hoặc id | 200/400/404 |
| xss/data/ | POST | name, quantity | 201/400/409 |
| xss/data/ | PUT, PATCH | id và trường cần sửa | 200/400/404 |
| xss/data/ | DELETE | query id, ids phân cách dấu phẩy hoặc all=true | 200/400/404 |
| xss/data/reset/ | POST | {confirm:true} | 200/400 |
| events/ | GET | export=csv tùy chọn | 200 |

Các method không hỗ trợ trả 405; JSON parser có thể trả 415 khi media type không hỗ trợ. Name 1–80 ký tự, quantity nguyên 0–1000. ID XSS là số nguyên dương trong giới hạn số an toàn JavaScript.

CRUD GET list trả object items/query/note, kể cả list rỗng. POST/PUT/PATCH trả object bản ghi. DELETE thành công trả 200 JSON chứa message: “Đã xóa bản ghi thành công.” và id thực. ID không tồn tại 404 JSON; 404 routing trong namespace có thể trả HTML. PUT/PATCH lookup ID trước parse. Header editor sai đi tới helper, không gọi API đích.

## Stored XSS V2

Source tối đa 8000 byte; cú pháp Lab giới hạn, CUSTOM 1–20 thao tác. Lưu payload không kích hoạt. Render đọc source đã lưu, tái tạo script canonical từ thao tác được kiểm tra khi không escape; có escape đưa source vào văn bản HTML. CSP sandbox allow-scripts nhưng không allow-same-origin, cấm mạng/form. Trang chính kiểm tra run token, source/origin và tín hiệu, sau đó mới gọi data API. Chỉ XssItem chịu thay đổi, không phải Item CRUD. Xem [Stored XSS V2](STORED_XSS_V2.md).

Endpoint lịch sử vẫn giữ cho kiểm chứng cũ: POST xss/store/ với fixture=synthetic và message tùy chọn ≤200 ký tự, 201 khi tạo/200 khi cập nhật/400 nếu sai; GET xss/render/?mode=vulnerable|escaped, 200/400/404. UI V2 không sử dụng hai endpoint này.

## Phạm vi và dữ liệu đo

- LocalOnly kiểm tra peer localhost, origin/site, X-Lab-Request: research đối với method ghi; không CORS/proxy, không tin forwarded headers. Client chọn root-relative path trong namespace, loại bỏ traversal/redirect, credentials omit. Trường hợp client chặn không có HTTP status.
- JSON body gửi nguyên văn; inspector ghi headers do Lab cấu hình, một số trường request được che. Response hiển thị textContent, không thực thi HTML, không thay đổi nội dung response; định dạng JSON chỉ đổi whitespace ngoài chuỗi.
- Duration server đo trước Event; browser gồm đọc body. Dataset GZip có Content-Length, X-Lab-Encoded-Bytes và X-Lab-Uncompressed-Bytes; GZip mtime=0. Đo byte entity, không gồm TCP/header. Dataset sinh theo yêu cầu, không lưu Item.
- Event metadata không chứa query/headers/body. Đọc/tải events không tự tạo Event. 404 routing trong namespace có Event; LocalOnly chặn sớm không có Event.
- Danh tính giả probe/rate không phải xác thực hoặc RBAC toàn cục; rate dùng cache tiến trình 5 request/60 giây mỗi danh tính, Retry-After 60 bảo thủ.

Quản trị SQLite qua CLI riêng, không tạo endpoint xóa toàn bộ CRUD/log. Xem [MAINTENANCE.md](MAINTENANCE.md).
