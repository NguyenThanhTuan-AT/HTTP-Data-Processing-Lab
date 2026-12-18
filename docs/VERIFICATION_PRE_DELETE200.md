<!-- Tài liệu kỹ thuật -->
> BẰNG CHỨNG LỊCH SỬ trước đổi hợp đồng DELETE 200; không dùng làm mô tả hiện tại.

# Biên bản kiểm chứng bản local hoàn thiện — 11/12/2026

## Phiên bản và bảo toàn

Nhánh `refactor/http-research`, tiếp tục toàn bộ thay đổi chưa commit hiện có. Không đổi nhánh, không stage/commit/push, không khôi phục module đã gỡ, không sửa archive/full-lab hoặc Backup. Database cũ không được mở để migrate hay sửa.

Đã đối chiếu mã, README và Chrome đang chạy ở 8001 trước khi sửa: bản có form CRUD di chuyển giữa ứng dụng và trang Methods, helper Headers và Inspector mới. Sau sửa chỉ còn một form trong Ứng dụng xử lý dữ liệu, không còn trang/menu Methods riêng. Ba thực nghiệm còn lại mang tên tự nhiên; Methods/CRUD vẫn là nội dung nghiên cứu thứ nhất. Giữ ID nội bộ của ba form/section; không tạo URL chuyển hướng điều hướng không tồn tại trước đây.

Các lượt có ghi dữ liệu đều chạy trên database mới do `scripts/run_isolated_lab.py` tạo, không phải research.sqlite3. Đã đối chiếu SHA-256 research.sqlite3 với fingerprint trước lượt làm: không đổi. Fingerprint trước tại `.verification/main-db-before-final.json`, kết quả cuối tại `.verification/final-preservation.json`; SHA-256 hai thời điểm đều `4516a5bcbb3163ceae9b83362c16dde4d2dcaf164940edf9d1dcea394a6d8c71`. Server sử dụng 8001 được khởi động lại bằng đúng phiên của chat để nạp code mới; không dừng process không liên quan. Không chạy migrate trên DB sử dụng trong lượt này.

## Kết quả chạy mới

| Lớp kiểm chứng | Kết quả |
|---|---|
| Django test DB cô lập | **22/22 PASS**, lượt cuối 0,292 giây |
| JavaScript request editor với DOM/fetch biên kiểm soát | **36 tình huống PASS**; không gọi đây là kiểm chứng UI |
| node --check research/static/research.js | Đạt |
| makemigrations --check --dry-run | No changes detected |
| HTTP thật trên server có marker DB cô lập | **31/31 PASS** |
| Trình duyệt thật | Đã kiểm tra riêng như các mục dưới |
| git diff --check | Đạt sau sửa dòng trống EOF README; có cảnh báo LF/CRLF sẵn có ở .env.example/run_local.ps1 |

Không dùng lại con số 15/17 test hoặc kết quả UI cũ làm bằng chứng cho bản này. Các số trong hướng dẫn thực hành ghi rõ là lịch sử nếu thuộc lượt cũ. Số lượng test tính theo test method Django, không phải số subcase trong từng vòng lặp.

## HTTP thật và raw GZip

Chạy server `127.0.0.1:8016` với `.verification/isolated-20261211-163754-277497.sqlite3`. Script kiểm tra header X-Lab-Isolated-Database phải khớp tên DB trước khi có thao tác. File CSV mới: `.verification/final-isolated-http.csv`.

31 ca gồm CRUD/query/DELETE/GET 404, 5 ca lỗi JSON/media type và snapshot Item SQLite, 4 cấu hình dataset, probe 401/403/200, 8 request rate, lưu fixture và hai response XSS. Tất cả đạt. Script chỉ xác minh XSS HTTP/storage/CSP; bằng chứng thực thi là từ browser bên dưới.

| Dataset mặc định 100 hàng / Dữ liệu giả HTTP / quantity 3 | Raw bytes | Decoded bytes | Tiết kiệm |
|---|---:|---:|---:|
| JSON identity | 5893 | 5893 | 0% |
| JSON GZip | 573 | 5893 | 90,28% |
| CSV identity | 3310 | 3310 | 0% |
| CSV GZip | 516 | 3310 | 84,41% |

Raw GZip được Python đọc trực tiếp, kiểm tra magic 1f8b, Content-Length/X-Lab-Encoded-Bytes, giải nén trùng body identity và so sánh cùng hàng sau chuẩn hóa JSON/CSV. Browser cũng đo đúng entity/decoded: 573/5893 và 516/3310; browser latency riêng lần lượt 16,6 ms và 23,4 ms. Không dùng decoded bytes làm encoded bytes. Kết quả tùy chỉnh 17 hàng được unit test kiểm tra tương đương và bounds; số đo tùy chỉnh từ lượt cũ trong hướng dẫn không được trình bày là đo mới của lượt này.

## Phạm vi endpoint và phân loại lỗi

Kiểm tra JavaScript bằng request thực sự tới fetch boundary: 17 đường dẫn ngoài phạm vi/nguy hiểm bị từ chối mà không gọi fetch, gồm /api/hhhh/i, /admin/, /api/admin/, admin trong namespace, URL tuyệt đối, //host, backslash, fragment, whitespace, dot segment, encoded/double encoded traversal/encoded slash. Query encoded chuẩn vẫn được gửi. Phạm vi được kiểm tra trước và sau URL normalization; không còn whitelist endpoint tồn tại.

Browser thật tại 8016 đã gửi:

| Tình huống | Quan sát thật |
|---|---|
| GET /api/research/not-found/ | 404 routing HTML, 179 bytes decoded |
| GET /api/hhhh/i | Client chặn, không có HTTP status, body cũ bị xóa |
| GET /api/research/items/999999/ | 404 bản ghi JSON, 23 bytes |
| POST /api/research/dataset/ | 405 từ DRF |
| Encoded traversal /api/research/%2e%2e/admin/ | Client chặn trước fetch |
| Redirect fixture | fetch từ chối redirect; không có response/status hiển thị, xóa body cũ |
| POST body `{"name":` | 400 parsing thật |
| POST Content-Type text/plain | 415 thật |
| Headers `{"x` | POST helper /api/research/headers/validate/ trả 400, status ghi rõ không phải API đích |

Redirect fixture `/api/research/verification-redirect/` chỉ được chèn trong tiến trình server cô lập, đích cố định `/api/hhhh/i`, không có trong research.urls bản sử dụng và không nhận URL tùy ý. SQL log của DB cô lập có 404 routing và 302 fixture, không có request tới /api/hhhh/i. File `.verification/final-routing-evidence.json` ghi bằng chứng. Không mở proxy, không theo redirect vượt namespace hoặc tới ngoài máy.

Đã dừng server cô lập và bấm Gửi GET trong browser thật: lỗi kết nối, không HTTP status; response headers/body đều trống. Đây là kiểm chứng lỗi mạng thật, bổ sung cho test JS. Chặn trước lớp Measurement (LocalOnly) không có Event hoặc số đo; test kiểm tra rõ điều đó, không tạo Event giả.

## Giao diện và thao tác thực tế

Dùng in-app browser kết nối Windows localhost 8016; Chrome chỉ dùng đối chiếu phiên bản trước khi sửa. Cửa sổ Chrome bị che/thu nhỏ lúc thao tác nên đã chuyển sang tab kiểm chứng riêng; không gọi screenshot cửa sổ bị che là bằng chứng UI bản mới.

Ma trận quan sát bằng screenshot và DOM thật:

| Màn hình | Desktop 1440×900 sáng/tối | Mobile 390×844 sáng/tối |
|---|---|---|
| Tổng quan | Đã xem | Đã xem |
| Ứng dụng xử lý dữ liệu | Đã xem | Đã xem |
| Kiểm tra dữ liệu JSON | Đã xem | Đã xem |
| Định dạng và nén dữ liệu | Đã xem | Đã xem |
| Bảo mật HTTP | Đã xem | Đã xem |
| Kết quả và nhật ký, Cách sử dụng | Đã xem/click liên kết/đóng mở hướng dẫn | Đã xem/click liên kết/đóng mở hướng dẫn |

Tại 390px, document scrollWidth đo được 375px (có scrollbar) so với innerWidth 390px ở cả năm màn hình, không thấy page overflow ngang. Bảng log/dataset và nội dung iframe dài có thanh cuộn riêng; không khẳng định mọi độ phân giải đều đã thử. Đã reset override viewport khi kết thúc.

CRUD browser trên DB cô lập: POST tạo #2, PUT đủ hai trường, PATCH một trường, query HTTP/min_quantity=2 tìm đúng #2, DELETE 204 có thông báo thành công/body 0 bytes, GET #2 trả 404. Reset PATCH vẫn PATCH và body quantity 7. Các ID này chỉ có trong DB kiểm chứng, không dùng làm ID mẫu cho DB sử dụng.

JSON browser: hợp lệ tạo #3, số Item 0→1; sai cú pháp/sai kiểu/thiếu trường đều 400, verdict Item không đổi và Event vẫn có thể tăng. Reset về mẫu hợp lệ. Dataset browser đo đủ bốn tổ hợp trên cùng cấu hình, reset giữ bảng lịch sử. Không sửa dữ liệu song song khi đối chiếu.

Bảo mật browser: 4 probe PASS; rate lab-writer 5×200 rồi 3×429; lưu fixture 201. Iframe báo **PASS · Trước: thực thi; sau escape: không thực thi.** Message nhận `{after:false,before:true}` từ đúng source. Lời nhắn `<b>kiểm chứng</b>` hiển thị như văn bản; không nhận executable HTML tùy ý. CSP/sandbox vẫn allow-scripts, không allow-same-origin, connect-src none và form-action none. Không mở mạng ngoài.

Đã tải CSV qua hai nút thực. Bản sao minh chứng nằm tại `.verification/final-browser-results.csv` và `.verification/final-browser-events.csv`. Group CSV UI là tên nội dung tiếng Việt; không có TN trong tên nhóm hiển thị. Kết quả CRUD thủ công không tự có trong CSV kết quả, dùng log/ảnh/script. Screenshot được quan sát trong công cụ và chat, chưa lưu thành một bộ ảnh PNG báo cáo trong repo.

Sau bổ sung chụp input đầu lượt để reset không đổi request đang chạy, kiểm chứng thêm trên DB mới `.verification/isolated-20261211-164532-182595.sqlite3`: chạy 2 request rate writer rồi reset input về 8/reader vẫn chỉ có Rate 1/2, Stored XSS PASS; JSON malformed rồi reset về hợp lệ vẫn gửi raw malformed và nhận 400. Server cô lập đã dừng sau kiểm chứng.

## Inspector, log và giới hạn

Inspector ghi đúng request tương ứng response, kể cả helper, lỗi HTML và 204. Các header ghi là do Lab cấu hình, không khẳng định đầy đủ Host/Cookie/Content-Length/Accept-Encoding. JSON pretty/raw không đổi số đo; textContent không thực thi HTML. Che bí mật theo trường/mẫu phổ biến, kể cả JSON chuỗi trong helper; không bảo đảm dò mọi bí mật và chỉ dùng dữ liệu giả.

404 routing giờ có Event kể cả resolver_match trống. Giới hạn 500 Event, UI 30; đọc events JSON/CSV không tạo Event vòng lặp. Unit test kiểm tra giới hạn khi có routing 404. Latency browser và server khác phạm vi, server kết thúc trước ghi log. Dataset bytes không bao gồm headers/TCP/TLS. Một lượt local không đủ kết luận hiệu năng chung.

Chưa thử thiết bị mobile vật lý, trình duyệt khác ngoài các môi trường nêu trên, nhiều worker, tải lớn hoặc Internet. Redaction không tuyệt đối; raw display có thể khác bytes nhận khi phải che bí mật. Request trong phạm vi nhưng lỗi middleware sớm không có Event. Cache rate chỉ trong tiến trình. Không mở rộng ngoài bốn nội dung nghiên cứu.
