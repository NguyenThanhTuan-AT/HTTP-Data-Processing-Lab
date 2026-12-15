# Thực hành Bảo mật HTTP với ba tab — bản local 13/12/2026

Mã nguồn ở nhánh local `refactor/http-research`, được tạo lại từ `main` tại `bf1f8e9`. Backend và hợp đồng API giữ nguyên. Hướng dẫn CRUD, kiểm tra JSON và định dạng/nén vẫn dùng các mục tương ứng của giao diện.

## Khởi động lượt thực nghiệm riêng

Mở PowerShell tại thư mục dự án, chạy:

```powershell
..\.venv\Scripts\python.exe -X utf8 manage.py check
..\.venv\Scripts\python.exe -u -X utf8 scripts/run_isolated_lab.py --port 8027
```

Nếu 8027 đang chạy đúng phiên thì dùng lại; nếu đã có tiến trình khác, chọn cổng trống khác. Không dừng tiến trình không liên quan. Launcher tạo database `.verification/isolated-*.sqlite3`, in tên tệp và gắn `X-Lab-Isolated-Database` trong response. Mở `http://127.0.0.1:8027/`, chọn **Bảo mật HTTP**. Dừng bằng Ctrl+C ở terminal đã chạy launcher. Server kiểm chứng hiện tại được mở nền; thông tin dừng đúng PID nằm trong biên bản bàn giao.

Chỉ dùng dữ liệu giả. Các nút **Đặt lại** khôi phục đầu vào, không gửi request và không xóa dữ liệu, cache, log hoặc bảng kết quả. Chuyển tab không gửi request. Kết quả giữ trong phiên trang hiện tại; tải lại trang sẽ mất kết quả phía trình duyệt.

## Xác thực và phân quyền

1. Chọn tab **Xác thực và phân quyền**. Method cố định `GET`, Endpoint `/api/research/probe/`, không có request body.
2. Chọn **Ca kiểm tra**. Trường **Authorization** và vùng **Headers do Lab cấu hình** thay đổi theo lựa chọn. Có thể tự sửa Authorization; để trống nghĩa là không gửi header đó. `X-Lab-Request: research` được thêm khi gửi, xem trong Inspector.
3. Bấm **Gửi yêu cầu** để gửi đúng một ca; hoặc **Kiểm tra tất cả** để gửi tuần tự bốn ca chuẩn dưới đây. Nút này không chạy rate limit hay XSS.

| Authorization | Expected | Giải thích |
|---|---:|---|
| Để trống | 401 | Thiếu danh tính |
| `Bearer invalid` | 401 | Danh tính không hợp lệ |
| `Bearer lab-reader` | 403 | Nhận diện được reader, thiếu quyền writer |
| `Bearer lab-writer` | 200 | Đúng quyền fixture của endpoint probe |

4. Đọc bảng Expected/Actual/PASS/FAIL. Bấm **Xem** ở từng hàng để đọc đúng request và response đã nhận; không gửi lại request. `401` còn có `WWW-Authenticate`; `403` có body `{"detail":"Writer test identity required."}`; `200` có `identity: "writer"` và thông báo synthetic của Backend.
5. Inspector che giá trị Authorization ở request; response không tự bổ sung thông báo. Các fixture này không phải tài khoản thật và không tạo phân quyền toàn cục cho API CRUD.

Ảnh cần chụp: một ảnh gọn gồm ba tab, bảng đủ bốn hàng và status/body writer; có thể chụp bổ sung status/body 403 sau khi bấm Xem. Giữ caption ở dưới ảnh trong báo cáo.

## Giới hạn yêu cầu

1. Chọn **Giới hạn yêu cầu**; endpoint `GET /api/research/rate/`.
2. Chọn **Danh tính** `lab-reader` hoặc `lab-writer`; hai fixture có khóa cache riêng. Header gửi là `Authorization: Bearer <danh tính>`.
3. **Gửi một request** gửi một lần. **Gửi tuần tự** gửi số lượt trong ô **Số request tuần tự (1–8)**, mặc định 8; không gửi song song.
4. Chính sách Backend là 5 request trong cửa sổ cache 60 giây/danh tính. Nếu ngân sách chưa dùng, chuỗi 8 thường có năm `200`, ba `429`. Nếu đã dùng ngân sách, có thể nhận `429` ngay. Không suy luận kết quả chỉ từ số thứ tự hàng.
5. Với `200`, bấm **Xem**: body có `request` và `limit: 5`. Với `429`, đọc body `{"detail":"5/minute per test identity."}` và header thật `Retry-After: 60`. Bảng ghi **Đã nhận**, không tự gán PASS/FAIL dựa vào ngân sách mới; CSV để trống trường passed.
6. **Đặt lại** không xóa cache. Chờ hơn 60 giây kể từ lúc tạo khóa rồi gửi lại nếu muốn quan sát cửa sổ mới. `Retry-After` hiện là hằng 60, không phải đồng hồ thời gian còn lại. Restart làm mất cache của tiến trình.

Ảnh cần chụp: bảng tám hàng có status và ghi chú Retry-After; Inspector của một hàng 429. Không cần chụp lại cả nhật ký dài. Khi báo cáo phục hồi sau chờ, ghi thời gian thực đã chờ và response mới; không sử dụng số liệu phục hồi cũ như kết quả lần chạy mới.

## Stored XSS

1. Chọn **Stored XSS**. Ở **1. Lưu dữ liệu**, giữ lời nhắn `Lời nhắn thử nghiệm` hoặc nhập dữ liệu giả tối đa 200 ký tự.
2. Bấm **Gửi và lưu dữ liệu**. Lab chỉ POST `/api/research/xss/store/` với `{"fixture":"synthetic","message":"Lời nhắn thử nghiệm"}`. Bước này chưa tải hai iframe.
3. Đọc Inspector: tạo fixture pk=1 lần đầu trả `201`, cập nhật fixture có sẵn trả `200`; body thật `{"stored":true,"id":1}`. Lời nhắn tự nhập luôn escape; script thực nghiệm lấy từ fixture cố định ở Backend.
4. Ở **2. So sánh trước và sau escape**, bấm **Tải hai iframe**. Hai GET tới `/api/research/xss/render/?mode=vulnerable` và `?mode=escaped` (có tham số t chống dùng lại trang) tải dữ liệu đã lưu; thao tác này không tự POST lại.
5. Chỉ ghi PASS khi trang cha nhận đủ message có origin `null`, đúng nguồn hai iframe, đúng lab và kiểu boolean: trước `true`, sau `false`. Thiếu message sau 7 giây là **Chưa xác nhận**, không phải bằng chứng đã chống XSS.
6. Iframe mới được tạo cho từng lần so sánh để bỏ message trễ của lần cũ. Giữ sandbox `allow-scripts`, không `allow-same-origin`; CSP chặn mạng và form. Không nhập payload JavaScript tùy ý. Response của POST vẫn ở Inspector; hai GET iframe xem trong nhật ký, không được giả làm response POST.

Ảnh cần chụp: vùng hai bước, hai khung trước/sau và dòng kết luận; ảnh status/body POST nếu cần. Không chèn diễn giải lên ảnh. PASS chỉ chứng minh fixture và ngữ cảnh đang thử.

## Inspector, Monitoring và CSV

Inspector dùng body thật, HTML chỉ hiện như văn bản. Tích **Định dạng JSON dễ đọc** chỉ đổi khoảng trắng. Bấm Xem không gọi lại Backend. Mỗi tab nhớ response được xem gần nhất của chính tab đó.

**Kết quả và nhật ký → Làm mới** đọc metadata; tối đa 500 Event, hiển thị 30 dòng. `GET events/` không tự thêm Event; request đã qua lớp đo được ghi, kể cả lỗi HTTP. XSS tạo một POST và hai GET khi chạy đủ hai bước. Chuyển tab/reset/Xem không thêm Event. Lỗi phía client/kết nối hiển thị riêng, không tạo status HTTP giả.

**Xuất kết quả CSV** xuất các hàng thực nghiệm trong phiên, **Tải log CSV** lấy nhật ký Backend. Xuất trước khi reload. CSV rate có Actual và ghi chú, passed để trống. Dòng Stored XSS trình duyệt không có latency/bytes đo từ iframe.

## Kiểm chứng mới ngày 13/12/2026

Trên database `isolated-20261213-021630-021862.sqlite3`, cổng 8027: 24/24 test Django, 46 kịch bản JS cũ, 26 kiểm tra JS mới và 31/31 ca HTTP/Python đã chạy lại. Trình duyệt Edge nhận 401/401/403/200; rate reader 5×200 + 3×429; POST XSS 201, hai iframe xác nhận trước true/sau false. CSV trình duyệt gồm 14 hàng: 4 auth, 8 rate, 1 lưu fixture, 1 xác nhận browser. Lượt Python chạy sau ảnh đã cập nhật fixture pk=1 bằng fixture chuẩn không có lời nhắn, trả 200; không trộn trạng thái đó với ảnh trước.

Các ảnh mới và CSV gốc ở `../output/security-tabs-20261213/`. Số liệu cũ trong báo cáo được giữ và ghi rõ nguồn phiên trước. Không kết luận về triển khai công cộng, nhiều worker, DDoS hoặc hiệu năng thống kê.

Lượt kiểm tra bố cục cuối dùng writer cho chuỗi 8 request và nhận 5×200 + 3×429; POST cập nhật fixture có sẵn trả 200, XSS vẫn xác nhận true/false. Gửi một request riêng sau đó trả 429. CSV trước/sau phép gửi riêng lần lượt là browser-responsive-final.csv (14 hàng) và browser-responsive-plus-one.csv (15 hàng); snapshot cuối sqlite-final-session.json có 77 Event, 0 Item, 1 fixture. Ảnh *-report.jpg chụp chính giao diện này; nguồn Edge trước đó được giữ riêng. Reset ở cửa sổ nhỏ không thêm request hoặc xóa bảng; trang không tràn ngang.
