# Thiết kế và API

## Kiến trúc

Trình duyệt gửi yêu cầu HTTP đến Django REST Framework. Backend kiểm tra dữ liệu, truy vấn SQLite và trả response. Middleware kiểm soát phạm vi localhost, đo thời gian xử lý và ghi metadata yêu cầu.

| Bảng | Nội dung |
| --- | --- |
| `research_item` | Dữ liệu CRUD |
| `research_xssitem` | Dữ liệu thực nghiệm Stored XSS |
| `research_xsspayload` | Payload được lưu |
| `research_storeddemo` | Fixture kiểm chứng độc lập |
| `research_event` | Nhật ký HTTP |

## Endpoint

Các đường dẫn dưới đây tương đối so với `/api/research/`.

| Endpoint | Method | Tham số / body | Status |
| --- | --- | --- | --- |
| `headers/validate/` | POST | headers_raw | 200, 400 |
| `items/` | GET | q, min_quantity | 200, 400 |
| `items/` | POST | name, quantity | 201, 400, 409 |
| `items/ID/` | GET | ID | 200, 404 |
| `items/ID/` | PUT, PATCH | name, quantity | 200, 400, 404 |
| `items/ID/` | DELETE | ID (`?no_content=1` hoặc `Prefer: return=minimal` → 204) | 200, 204, 404 |
| `dataset/` | GET | count, name, quantity, representation, encoding (`identity`\|`gzip`\|`auto`, thương lượng `Accept-Encoding` khi để trống) (+ `If-None-Match`) | 200, 304, 400 |
| `probe/` | GET | Authorization (`Bearer` hoặc `Basic` giả; 401 trả kèm `WWW-Authenticate`) | 200, 401, 403 |
| `rate/` | GET | Authorization (`Bearer` hoặc `Basic` giả; 401 trả kèm `WWW-Authenticate`, 429 trả `Retry-After` theo TTL) | 200, 401, 429 |
| `xss/payloads/` | GET, POST | source (POST) | 200, 201, 400, 409 |
| `xss/render/ID/` | GET | mode, run, viewer (tùy chọn), httponly (0\|1) | 200, 400, 404 |
| `xss/data/` | GET | id tùy chọn | 200, 400, 404 |
| `xss/data/` | POST | name, quantity | 201, 400, 401, 409 |
| `xss/data/` | PUT, PATCH | id, trường cần sửa | 200, 400, 401, 404 |
| `xss/data/` | DELETE | id, ids hoặc all=true | 200, 400, 401, 403, 404 |
| `xss/data/reset/` | POST | confirm=true | 200, 400, 401, 403 |
| `xss/store/` | POST | fixture=synthetic, message tùy chọn | 200, 201, 400 |
| `xss/render/` | GET | mode | 200, 400, 404 |
| `events/` | GET | export=csv tùy chọn | 200 |

Yêu cầu ghi cần header `X-Lab-Request: research`. JSON sử dụng `Content-Type: application/json`; middleware `GzipJsonRequestMiddleware` giải nén theo từng khối 4 KB từ stream đối với các yêu cầu JSON gửi kèm `Content-Encoding: gzip` (trả `400` nếu gói nén lỗi, `413` nếu kích thước vượt giới hạn, và gắn header `X-Lab-Request-Decompressed`). Method không được hỗ trợ trả 405; media type sai trả 415.

## Quy tắc dữ liệu

- Name: 1–80 ký tự; quantity: số nguyên từ 0 đến 1000.
- CRUD tối đa 200 bản ghi; Stored XSS tối đa 500 bản ghi dữ liệu, 200 payload.
- Dataset: count từ 1 đến 500, representation là json hoặc csv, encoding là identity hoặc gzip; trả về strong `ETag` (`Cache-Control: no-cache`) và trả `304 Not Modified` (0 byte body) khi `If-None-Match` khớp.
- PUT yêu cầu đủ các trường có thể cập nhật; PATCH chỉ cập nhật các trường được gửi.
- DELETE CRUD mặc định trả `200 OK` kèm JSON có message và id thực; trả `204 No Content` (body rỗng 0 byte) khi truyền `?no_content=1` hoặc header `Prefer: return=minimal`. ID không tồn tại trả 404.
- Đọc và tải nhật ký không tạo Event mới.

- Stored XSS: `lab.demo` hoặc `lab.sequence` (tối đa 20 thao tác), phân loại cục bộ `action: DOM/COOKIE` và HTTP `method`. Chỉ HTTP đi qua bridge đến API dữ liệu. Cookie, HttpOnly và danh tính là giả lập. Xem [Stored XSS](STORED_XSS.md).

## HTTP Inspector

Request ghi thông tin do Lab cấu hình, che một số trường nhạy cảm; không bao gồm đầy đủ header tự sinh của trình duyệt. Response được hiển thị dưới dạng văn bản. Định dạng JSON chỉ thay đổi khoảng trắng ngoài chuỗi.

`X-Lab-Server-Ms` ghi thời gian tại backend trước khi ghi Event. `X-Lab-Body-Bytes` ghi kích thước body backend. Với dataset, `X-Lab-Uncompressed-Bytes` là kích thước trước nén, `X-Lab-Encoded-Bytes` là kích thước entity được truyền về (sau nén nếu dùng GZip).

## Phạm vi thực nghiệm

Ứng dụng chỉ nhận kết nối localhost, kiểm tra origin và giới hạn yêu cầu từ giao diện trong namespace `/api/research/`. Không chuyển tiếp đến website bên ngoài. Xác thực và rate limit sử dụng danh tính giả `lab-reader`, `lab-writer` (hỗ trợ cả `Bearer` và `Basic` Base64 `lab-reader:demo` / `lab-writer:demo` để đối chiếu); không phải hệ thống tài khoản thực.

Event lưu tối đa 500 metadata yêu cầu gồm thời điểm, method, path, status, thời gian xử lý và kích thước body; không lưu query, header hay nội dung body.
