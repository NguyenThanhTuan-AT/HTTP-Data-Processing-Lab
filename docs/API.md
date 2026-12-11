# Thiết kế và API nghiên cứu

Client gửi HTTP thật → Django/DRF → JSONParser/serializer → SQLite → response. Database research.sqlite3 chứa Item (id/name/quantity), StoredDemo (marker và payload cố định), Event (metadata). Không phụ thuộc schema tài khoản cũ.

| URL /api/research/… | Method | Dữ liệu | Kết quả |
|---|---|---|---|
| headers/validate/ | POST | {"headers_raw":"nguyên văn ô Headers"} | 200 nếu hợp lệ; 400 stage=headers nếu không chuyển được thành HTTP headers, không gọi API đích |
| items/ | GET | q tối đa 80 ký tự, min_quantity 0–1000 | 200 items/query/note |
| items/ | POST | name 1–80, quantity nguyên 0–1000 | 201; lỗi 400/415; đủ 200 hàng 409 |
| items/id/ | GET | id số nguyên | 200/404 |
| items/id/ | PUT | đủ name và quantity | 200/400/404 |
| items/id/ | PATCH | một hoặc cả hai trường | 200/400/404 |
| items/id/ | DELETE | — | 200 {message: "Đã xóa bản ghi thành công.", id: ID thực}; 404 {detail: "Not found."} |
| dataset/ | GET | representation=json/csv, encoding=identity/gzip; count=1–500, name=1–80 ký tự, quantity=0–1000 | 200/400 |
| probe/ | GET | Bearer lab-reader hoặc lab-writer | thiếu/sai 401, reader 403, writer 200 |
| rate/ | GET | danh tính giả như trên | 5/phút/danh tính 200, sau đó 429 |
| xss/store/ | POST | {"fixture":"synthetic","message":"lời nhắn"}; message tùy chọn tối đa 200 ký tự, luôn escape | 201 khi tạo fixture, 200 khi cập nhật fixture; payload khác 400 |
| xss/render/ | GET | mode=vulnerable/escaped | 200 sau lưu; chưa lưu 404 |
| events/ | GET | export=csv tùy chọn | tối đa 500 dòng metadata |

Request ghi cần X-Lab-Request: research; JSON cần Content-Type application/json. Browser phải cùng origin; không bật CORS, không tin forwarded headers. CRUD là workspace giả chung của nhóm local. Auth tối thiểu chỉ phục vụ probe/rate.

Parsing/validation trước save; trường ngoài schema bị từ chối. TN02 so sánh bảng Item, không tính Event. PUT cần đủ trường, PATCH một phần; DRF trim khoảng trắng name. Query không có phân trang chuyên sâu.

Dataset mặc định 100 hàng, name="Dữ liệu giả HTTP", quantity=3; cho chỉnh count/name/quantity theo giới hạn ở trên; GZip mtime=0. Content-Length/X-Lab-Encoded-Bytes là byte body; X-Lab-Uncompressed-Bytes là byte UTF-8 trước nén. Tỷ lệ tiết kiệm=(1−encoded/raw)×100%. Python kiểm tra raw bytes, giải nén và chuẩn hóa JSON/CSV thành cùng danh sách.

Event không lưu query, headers, body; request đọc Event không tự ghi Event. 404 routing trong /api/research/ được ghi kể cả resolver_match rỗng. LocalOnly chặn sớm trước lớp đo nên không có Event/số đo cho request bị lớp này chặn. Thời gian server kết thúc trước ghi log. UI dùng textContent, che các tên phổ biến liên quan token/cookie/password/secret/API key. Không dùng dữ liệu thật.

StoredDemo lưu payload giả cố định trong SQLite và đọc lại payload đó ở request render sau; payload chỉ sửa DOM giả và gửi postMessage. CSP và thuộc tính iframe đều sandbox allow-scripts, không allow-same-origin; chặn mạng/form. Trang cha xác minh đúng source window và origin null; sau escape hiển thị văn bản. Python không xác minh script execution.

Giới hạn: runserver localhost, cache tiến trình; Retry-After bảo thủ 60 giây; log 500 hàng, UI 30; CRUD 200 hàng. Không OAuth/tài khoản thật/RBAC nhiều cấp.

## Phạm vi URL và Inspector

Client cho phép root-relative path trong /api/research/, không giới hạn vào danh sách endpoint tồn tại. Đường dẫn chưa có route trả 404 HTML từ Django; ID không tồn tại trả 404 JSON từ view; method không hỗ trợ trả 405. Chỉ ghi status khi có response thật. Không có API TN01 riêng để chuyển hướng; việc gộp chỉ bỏ vùng/menu dùng chung form, giữ nguyên URL/ID backend.

Chặn URL tuyệt đối, //host, backslash, fragment, encoding trong pathname, segment . hoặc .., đường dẫn admin; kiểm tra cả trước và sau new URL. Query vẫn cho encoding chuẩn (ví dụ tên tiếng Việt trong dataset). fetch dùng credentials omit và redirect error, không mở proxy. Client chặn/lỗi mạng không có status và xóa response cũ; redirect fixture chỉ có trong tiến trình run_isolated_lab.py để kiểm chứng, không nằm trong research.urls của bản sử dụng.

Request Inspector ghi method/path, che query, headers_configured và body thật theo tùy chọn fetch. Host, Cookie, Content-Length, Accept-Encoding và header tự sinh không được coi là quan sát đầy đủ. Response qua textContent, JSON đẹp/raw chỉ đổi whitespace, không sửa giá trị hay bổ sung thông báo. Redaction chỉ áp dụng phần request; response hiển thị thực tế. Body bytes đo trên dữ liệu thật trước che; với GZip browser đọc decoded, header X-Lab-Encoded-Bytes là entity bytes. Kết quả CSV hiển thị tên nội dung tự nhiên; mã TN có thể còn trong định danh kỹ thuật nội bộ.

## Hợp đồng status hiện tại — DELETE 200

- GET danh sách, kể cả rỗng/không khớp query: 200 với items=[] khi rỗng.
- GET theo ID: 200 nếu có, 404 JSON nếu không tồn tại.
- POST danh sách: 201 khi tạo; 400 parsing/validation, 415 media type, 409 khi đạt giới hạn Item.
- PUT/PATCH theo ID: 200 khi cập nhật; 404 nếu thiếu bản ghi, kể cả body không hợp lệ vì lookup trước parse; 400/415 khi bản ghi có và dữ liệu sai.
- DELETE theo ID: 200 JSON {"message":"Đã xóa bản ghi thành công.","id":ID thực}; không tồn tại trả 404 JSON {"detail":"Not found."}.
- POST theo đường dẫn ID, PUT/PATCH/DELETE tại collection: 405, header Allow đúng nhóm method của route.
- Dataset 200/400, method khác 405. Probe 401/403/200, rate 401/200/429. Headers helper 200 nếu hợp lệ hoặc 400 stage=headers; không gọi API đích.
- XSS store POST tạo fixture 201/cập nhật 200; đầu vào sai 400/415. Render GET 200, chưa có fixture 404, mode sai 400, method khác 405 + Allow: GET.
- Events GET JSON/CSV 200; method khác 405. Namespace không có route trả 404 routing HTML; LocalOnly 403 sớm; lỗi kết nối/client không có HTTP status.

Lab hiện không dùng 204 cho DELETE hoặc GET ID thiếu. 204 chỉ phù hợp khi xử lý thành công và không trả nội dung; không thay cho 404. Theo RFC 9110 §9.3.5, DELETE có thể trả 200 khi có representation mô tả kết quả: https://www.rfc-editor.org/rfc/rfc9110.html#section-9.3.5 .

