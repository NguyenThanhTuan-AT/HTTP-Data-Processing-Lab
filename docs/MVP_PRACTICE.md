# MVP User Playground & Learning Lab

Ngày 10/12/2026. Mở `/playground/` sau khi đăng nhập bằng giao diện hiện tại. Tận dụng BrowserIdentity cookie HttpOnly + CSRF, JWT API và RBAC đang có; không thêm cấp quyền, khóa học hay chức năng quản trị tài khoản mới.

> Bổ sung Mức 1/2: đọc [biên bản mới](LEVEL2_VERIFICATION.md). Kết quả dưới đây được cập nhật cho XSS trước/sau.

## Chức năng và quy trình thực hành

1. Chọn endpoint dữ liệu giả, POST `{"name":"Demo student","quantity":1}` → 201. POST lại → 409. GET xem tài nguyên riêng, PUT bắt buộc đủ hai trường, PATCH chỉ sửa trường gửi lên, DELETE xóa duy nhất tài nguyên giả của chính mình → 204 (không có → 404). PUT/PATCH khi chưa tạo → 404. GET không thay đổi tài nguyên.
2. Thử JSON sai cú pháp, thiếu trường hoặc quantity ngoài 0–1000. name dài tối đa 80 ký tự, không rỗng. Query chỉ có preset format_hint=json/text; header chỉ Content-Type và X-Lab-Note. Response gồm status, headers, body và time_ms. GET/DELETE không xử lý body nghiệp vụ.
3. Fuzzing gồm đúng 6 ca validation-only: JSON lỗi, thiếu name, sai kiểu, biên âm, vượt biên, Content-Type text/plain. Không thay đổi tài nguyên của User. Expected 400/415 và actual trùng nhau mới PASS.
4. Security suite gồm thiếu credentials → 401, JWT giả sai → 401, danh tính đã xác thực → 200, staff-probe → 403 với User hoặc 200 với Admin trở lên. Probe không trả dữ liệu tài khoản thật. Các bài token hết hạn/refresh/logout, cookie/session/CSRF và phân cấp ngang quyền được kiểm chứng bằng bộ test hồi quy hiện có.
5. Rate suite gửi tuần tự đúng 8 GET, không luồng song song, vào endpoint giả 5 request/phút/User. Nếu chưa dùng cửa sổ thì 5 lần 200, 3 lần 429; nếu đã dùng thì 429 có thể xuất hiện sớm. Expected được tính từ cửa sổ hiện tại trước lượt chạy, không lấy actual làm expected. Chạy đồng thời từ nhiều tab có thể làm kết quả expected lệch; chờ cửa sổ mới rồi thử lại.
6. Reflected/stored XSS dùng payload cố định gồm thẻ b và script chỉ đánh dấu DOM giả. Hai iframe `sandbox="allow-scripts"` không có allow-same-origin, CSP default-src none, connect-src none, script-src chỉ nonce ngẫu nhiên. Trước escape script chạy; sau escape chỉ còn văn bản. Script kiểm chứng gửi boolean qua postMessage; trang cha kiểm source/origin/challenge và chỉ báo PASS khi nhận đủ hai kết quả. Không nhận HTML tùy ý, không truyền cookie/token hoặc dữ liệu thật. Stored lưu marker theo owner trong session, lần GET sau tái tạo payload cố định; vòng đời theo session. Trang cha luôn dùng textContent.

7. Lịch sử chỉ của User hiện tại; tối đa 200 sự kiện/người, tự loại metadata cũ khi thêm. Admin xem thống kê method/status/latency, nhóm playground/fuzzing/security/rate và 100 sự kiện gần nhất tại phần giám sát trong `/playground/`. Dashboard cũ vẫn hoạt động.

## Hợp đồng API

Tất cả API `/api/practice/` cần xác thực. API `monitoring/` và `staff-probe/` cần IsAdminUser tại backend. Web cookie cần CSRF cho POST; JWT tách biệt theo backend đang có. Không truyền JWT/cookie thật qua Execute; auth mode là current/none/invalid cố định.

| Đường dẫn | Method | Nội dung |
|---|---|---|
| data/ | GET POST PUT PATCH DELETE | Tài nguyên giả theo owner, không nhận id của người khác |
| validate/ | POST PUT | JSON validation không lưu DB |
| rate/ | GET | Endpoint 5/min/User, 429 có Retry-After |
| staff-probe/ | GET | Thử permission Admin, không lộ dữ liệu thật |
| execute/ | POST | target, method, body thô ≤4096 ký tự, headers, query, auth |
| suite/ | POST | Chỉ `{"kind":"fuzzing"}`, security hoặc rate; không nhận count/target tùy ý |
| history/ | GET | Tối đa 200 sự kiện riêng, mới nhất trước |
| monitoring/ | GET | Tổng hợp sự kiện thực hành và danh sách metadata toàn hệ thống |
| xss/ | POST / GET | Chọn mode stored/reflected; GET đọc marker phiên và payload giả cố định |

Execute chỉ dispatch đến bốn class view nội bộ: data, validate, rate, staff-probe; không HTTP client, DNS hay kết nối mạng ngoài. Không nhận URL khác, path động hoặc query tự do. Cho phép đúng GET/POST/PUT/PATCH/DELETE; method không được endpoint hỗ trợ trả 405. Không cho header Authorization, Cookie, Host hoặc CR/LF.

Execute bị giới hạn 30/min/User; mọi suite dùng chung giới hạn 3/min/User; XSS POST 20/min/User. UI khóa nút trong khi chạy. Input payload không ghi vào PracticeEvent hoặc HttpLog. HttpLog ghi route pattern/method/status/duration như thiết kế cũ; wrapper execute HTTP 200 có thể chứa target status 4xx. Phân tích target status trong PracticeEvent, không nhầm với status wrapper. Thời gian target là dispatch+render nội bộ, không phải RTT mạng/browser; suite không phải benchmark tải sản xuất.

## Migration và vận hành

Migration `security_lab.0002_practicedata_practiceevent` chỉ thêm hai bảng: PracticeData (OneToOne owner, name, quantity) và PracticeEvent (FK owner, created_at, kind, method, target, status_code, duration_ms, passed). Quan hệ owner có cascade khi chính sách tài khoản hiện có cho phép xóa User. Không chuyển/xóa dữ liệu LabEntry, account hoặc log cũ.

Trước khi nâng cấp một checkout khác: backup SQLite online bằng `python -X utf8 scripts/backup_sqlite.py --output <đường-dẫn-mới>`, xem `manage.py migrate --plan`; đọc hướng dẫn v0.4.1 nếu còn migration authentication/accounts. Migration authentication cũ có thể yêu cầu đăng nhập lại. Kiểm tra bản sao bằng `python scripts/verify_practice_migration.py`, rồi áp dụng migration và chạy tests. Script verification giữ nguyên cả dữ liệu thực hành đã tồn tại; chỉ yêu cầu bảng mới rỗng nếu chưa có trước migration. Không sửa nguồn.

Với bản MVP hiện tại, không rollback migration tự động vì rollback sẽ xóa hai bảng mới. Khi có lỗi hãy dừng các tiến trình do nhóm quản lý, giữ bản backup và database hiện tại, kiểm tra trước khi phục hồi; không ghi đè database đang được server khác mở. Không tự thay Owner hoặc chạy reset lab.

## Giới hạn có chủ đích

- Bộ đếm cache mặc định LocMem chỉ phù hợp local một process; reset khi restart và không chia sẻ giữa worker. Trước triển khai nhiều worker cần cache chung có atomic incr, cùng rate policy tại reverse proxy. Không coi đây là bảo vệ chống DDoS sản xuất.
- Fuzzing cố định, không gửi URL tùy ý hay nhập danh sách payload. Không quét máy chủ ngoài.
- Playground dùng in-process DRF dispatch qua factory; target không đi qua HTTP middleware lần hai. Wrapper được HttpLog theo dõi, target metadata nằm riêng trong PracticeEvent. Không sửa middleware hiện có.
- Stored demo theo session, không tồn tại sau khi phiên bị xóa; payload cố định chỉ thực thi trong khung trước phòng vệ cô lập. Chưa có benchmark, biểu đồ thực hành riêng hay browser automation bằng trình duyệt thật cho trang mới.
- UI hiện dùng các control/preset và JSON output, phù hợp MVP nhóm 4 người. Phân cấp Guest/User/Admin/Super Admin/Owner và nguyên tắc không quản trị ngang cấp kế thừa mã hiện có; không mở rộng quản trị.
