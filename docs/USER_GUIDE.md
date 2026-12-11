# Hướng dẫn sử dụng HTTP Data Processing Lab

## HTTP và client/server

**Khái niệm.** HTTP là giao thức trao đổi thông điệp. Client (trình duyệt hoặc công cụ thử) gửi request; server xử lý và gửi response. API là giao diện phần mềm; endpoint là đường dẫn nhận yêu cầu, ví dụ /api/practice/data/.

**Nguyên lý.** Một request gồm method, đường dẫn và query, headers, có thể có body. Response gồm status, headers và body. JSON là định dạng dữ liệu văn bản, tên trường và chuỗi phải dùng dấu nháy kép.

**Ví dụ.** GET /api/practice/data/?format_hint=json đọc dữ liệu; header X-Lab-Note: demo là ghi chú giả. format_hint được phản hồi để quan sát, không chuyển đổi định dạng response.

**Thao tác.** Mở Playground → chọn GET và Dữ liệu giả cá nhân → chọn query → Gửi yêu cầu → so sánh query/header trong body phản hồi.

**Đọc kết quả.** 200 là đọc thành công. item: null nghĩa là chưa có bản ghi cá nhân; không phải lỗi kết nối.

## Playground: methods, JSON và CRUD

**Khái niệm.** Playground là nơi soạn yêu cầu với endpoint thực hành cố định và dữ liệu giả riêng. CRUD là Create, Read, Update, Delete: tạo, đọc, sửa, xóa.

**Nguyên lý.** GET đọc; POST tạo; PUT thay toàn bộ; PATCH sửa một phần; DELETE xóa. Body chứa dữ liệu gửi lên, query là tham số trên URL; headers mô tả nội dung, ví dụ Content-Type: application/json. GET/DELETE không cần body trong bài này.

**Ví dụ.** Body tạo mẫu: {"name":"Demo student","quantity":1}. name dài 1–80 ký tự; quantity là số nguyên từ 0 đến 1000.

**Thao tác.** Chọn POST và endpoint data → giữ body mẫu → Gửi → chọn GET để đọc → PATCH với {"quantity":2} → GET kiểm tra → DELETE để xóa dữ liệu giả.

**Đọc kết quả.** POST đầu tiên trả 201; tạo trùng trả 409. PUT/PATCH trước khi tạo trả 404. DELETE trả 204 khi xóa được, 404 khi không còn. 204 không có body là bình thường.

## Parsing, validation và serialization

**Khái niệm.** Parsing là đọc JSON thành cấu trúc dữ liệu; validation kiểm tra dữ liệu có đúng quy tắc; serialization chuyển dữ liệu thành dạng có thể gửi ra.

**Nguyên lý.** JSON hỏng bị từ chối khi parsing. JSON đúng cú pháp nhưng thiếu name hoặc quantity ngoài khoảng vẫn bị validation từ chối. Serializer chỉ xuất các trường được cho phép.

**Ví dụ.** {"name":"demo","quantity":-1} đúng cú pháp JSON nhưng sai giới hạn. {broken là JSON sai cú pháp.

**Thao tác.** Chọn endpoint validate → POST body hợp lệ → gửi lại với quantity: -1 → đọc chi tiết lỗi → gửi JSON hỏng và so sánh.

**Đọc kết quả.** 200 ở validate chỉ có nghĩa dữ liệu hợp lệ, không lưu bản ghi. 400 là lỗi cú pháp hoặc dữ liệu; 415 là Content-Type không được hỗ trợ.

## Inspector khác Playground thế nào?

**Khái niệm.** Inspector quan sát request/response do chính nó gửi đến API trong danh mục. Nó không phải công cụ bắt toàn bộ lưu lượng mạng, không thay thế Wireshark hay proxy.

**Nguyên lý.** Playground dành cho dữ liệu giả và bài học có giới hạn. Inspector dùng API ứng dụng hiện có, gồm hồ sơ, tài khoản và monitoring theo quyền; một số thao tác thay đổi dữ liệu thật. Các tab Body/Headers chỉ đổi phần nội dung trên trang.

**Ví dụ.** GET /api/update-profile/ đọc hồ sơ; GET /api/monitoring/stats/ cần quyền Admin. Danh mục API được đặt ngay trong Inspector.

**Thao tác.** Mở Inspector → đọc mô tả endpoint → chọn GET hồ sơ → chọn xác thực → gửi → đọc Body → Headers → Raw Request. Bắt đầu với GET; tránh DELETE tài khoản khi chỉ muốn học HTTP.

**Đọc kết quả.** Status là mã server trả; Time/Size là phép đo của công cụ. JWT thử nghiệm không tự đăng nhập giao diện. Không chụp hoặc chia sẻ thông tin token/credentials.

## Fuzzing: expected, actual, PASS và FAIL

**Khái niệm.** Fuzzing trong Lab là gửi 6 ca cố định để kiểm tra dữ liệu không hợp lệ. Không dò quét website bên ngoài.

**Nguyên lý.** Expected là mã mong đợi theo ca; actual là mã thực nhận; PASS khi hai mã khớp. FAIL khi không khớp, kể cả server trả 200 cho dữ liệu đáng lẽ phải bị từ chối.

**Ví dụ.** 6 ca: JSON hỏng, thiếu name, quantity sai kiểu, quantity âm, quantity 1001 (đều expected 400), và text/plain (expected 415).

**Thao tác.** Mở HTTP Fuzzing → Chạy fuzzing → xem count/results → đối chiếu case, expected, status và passed → sửa thử body tương tự trong Playground để hiểu nguyên nhân.

**Đọc kết quả.** 400 có thể là PASS vì dữ liệu sai đã bị chặn đúng. 403 thường liên quan quyền hoặc CSRF, không phải mặc định lỗi validation. Bộ 6 ca này không kỳ vọng 403 và không sửa dữ liệu cá nhân.

## Rate Limiting

**Khái niệm.** Rate limiting giới hạn số yêu cầu trong một khoảng thời gian để tránh lạm dụng. Đây là bài tải nhỏ có giới hạn, không phải công cụ kiểm thử DDoS.

**Nguyên lý.** Endpoint /api/practice/rate/ dùng budget 5 request mỗi User trong cửa sổ cache 60 giây từ lần khởi tạo bộ đếm. Suite gửi tuần tự 8 request, không có tùy chọn tăng số lượng.

**Ví dụ.** Khi ngân sách còn nguyên: 5 mã 200 rồi 3 mã 429. Nếu đã gửi trước đó, 429 xuất hiện sớm hơn; expected được tính theo ngân sách còn lại.

**Thao tác.** Mở Rate Limiting → Chạy 8 request → đọc expected/status → chờ hết cửa sổ trước khi thử lại. Nếu chính API chạy suite trả 429, chờ rồi chạy lại.

**Đọc kết quả.** 429 nghĩa là vượt giới hạn. Mỗi User tối đa 3 suite/phút và 30 thao tác execute/phút. Cache local chỉ có hiệu lực trong tiến trình; đây không phải bộ giới hạn phân tán.

## Stored XSS và Reflected XSS

**Khái niệm.** XSS xảy ra khi dữ liệu không tin cậy bị trình duyệt diễn giải thành mã. Stored lưu dữ liệu rồi hiển thị ở lần đọc sau; reflected trả dữ liệu ngay trong phản hồi.

**Nguyên lý.** Lab dùng payload cố định và hai iframe sandbox allow-scripts có origin cô lập; CSP giới hạn script theo nonce, cấm mạng và form. App chính không bị hạ bảo mật. Stored ở đây lưu marker gắn User trong session, không phải kho payload tùy ý.

**Ví dụ.** Khung trước phòng vệ chạy script đánh dấu DOM giả; khung sau escape hiển thị payload như văn bản. Không nhập thông tin thật.

**Thao tác.** Mở Reflected XSS → chạy demo → quan sát hai khung. Mở Stored XSS → Lưu stored demo → Đọc marker phiên → so sánh kết quả.

**Đọc kết quả.** PASS chỉ xuất hiện khi cả hai khung báo: trước có thực thi, sau không thực thi. CHỜ chưa phải PASS. Escape HTML đúng ngữ cảnh ngăn dữ liệu trở thành mã; CSP và sandbox là lớp bảo vệ bổ sung.

## Cookie, session, JWT và RBAC

**Khái niệm.** Cookie là dữ liệu trình duyệt gửi theo phạm vi được cấu hình. Session giữ trạng thái ở server. JWT là token có chữ ký đại diện danh tính trong API. RBAC cấp quyền theo vai trò.

**Nguyên lý.** Phiên giao diện và JWT Inspector là hai luồng riêng. Đăng xuất giao diện dùng nút Đăng xuất. RBAC được backend kiểm tra; ẩn menu chỉ giúp điều hướng, không cấp hay thu hồi quyền.

**Ví dụ.** Guest đọc Trang chủ/Hướng dẫn/Cài đặt. User thực hành và xem dữ liệu riêng. Admin quản lý theo cấp; Super Admin và Owner có phạm vi cao hơn. Người cùng cấp không tự quản trị lẫn nhau theo chính sách backend.

**Thao tác.** Mở Xác thực và phân quyền → chạy kiểm tra → đối chiếu thiếu JWT, JWT giả, danh tính hiện tại và staff-probe. Dùng tài khoản thử riêng nếu cần kiểm tra vai trò; không sửa cờ quyền bằng dữ liệu hồ sơ.

**Đọc kết quả.** Thiếu/sai JWT tại endpoint thăm dò trả 401; User gọi staff-probe trả 403, tài khoản is_staff trả 200. 403 cũng có thể do CSRF ở luồng khác; đọc nội dung phản hồi để xác định.

## Đọc kết quả và lịch sử

**Khái niệm.** Mã trạng thái mô tả kết quả HTTP; không tự kết luận hệ thống bị tấn công từ một mã 4xx.

**Nguyên lý.** 2xx thành công; 3xx chuyển hướng; 4xx yêu cầu bị từ chối; 5xx lỗi server. Đọc body và expected cùng mã trạng thái. Lịch sử thực hành chỉ lưu metadata, không lưu request body, query, headers, cookie hay token.

**Ví dụ.** 200 đọc/sửa; 201 tạo; 204 xóa; 400 dữ liệu sai; 401 cần xác thực; 403 bị cấm; 404 không có tài nguyên; 405 sai method; 409 xung đột; 415 sai loại nội dung; 429 quá giới hạn.

**Thao tác.** Mở Lịch sử thực hành → chọn loại bài → chọn PASS/FAIL/4xx → Tải lại → đọc method, target, status_code, duration_ms và passed. Inspector có lịch sử phiên riêng không gộp vào danh sách này.

**Đọc kết quả.** passed: null là request thủ công chưa có expected, không phải FAIL. Tối đa 200 metadata gần nhất của chính User. Nhật ký quản trị toàn hệ thống và audit chỉ dành quyền phù hợp.

