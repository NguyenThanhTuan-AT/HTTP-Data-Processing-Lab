# Kiểm thử trình duyệt năm role — 10/12/2026

## Phạm vi và môi trường

Kiểm thử tương tác qua trình duyệt in-app thực tế, dùng form/nút/link của ứng dụng; không dùng mock API hay gọi hàm ứng dụng bằng JavaScript thay cho thao tác UI. Server riêng `http://localhost:8009`, DB riêng `.verification/browser-roles.sqlite3`, tài khoản `browser_user`, `browser_other`, `browser_admin`, `browser_super`, `browser_peer`, `browser_owner`; thêm `browser_registered` qua giao diện Guest. Hostname localhost tách cookie khỏi server đang dùng 127.0.0.1:8000. Fixture password chỉ dành cho DB thử; không dùng token/tài khoản thật. Server thử được khởi động lại khi cập nhật Python/template và dừng khi xong.

Repo vẫn develop, không đổi branch/reset/stash/commit/push/PR. Toàn bộ thay đổi chưa commit trước đó được giữ. DB thật không được migrate, tạo fixture hoặc chạy thao tác lab/quản trị trong lượt này. Lần đầu đọc trang 8000 chỉ để xác định giao diện hiện có; mọi thao tác kiểm thử ghi dữ liệu sau đó ở DB riêng.

## Kết quả từng role trên UI

| Role | Thao tác và kết quả quan sát |
|---|---|
| Guest | Giới thiệu/hướng dẫn công khai; sidebar chỉ link public; sáu route Playground/Inspector/Dashboard/Users/Security Lab/Admin chuyển đăng nhập. Đăng ký tài khoản giả thành công 201. Sai username và sai password có cùng thông báo tiếng Việt, password trống sau lỗi, username giữ nguyên. Đăng nhập từ Playground quay lại đúng Playground sau sửa. |
| User | Sidebar đúng User; POST201/GET200/PUT200/PATCH200/DELETE204 từ form Playground; JSON hỏng400, auth none/invalid401. Fuzzing 6/6 PASS, security4/4 PASS (401/401/200/403), rate8/8 PASS (5x200+3x429). Reflected/stored và đọc lại stored đều báo trước chạy/sau escape không chạy, PASS. Reload đọc lại stored trong cùng phiên; lịch sử có dữ liệu. Dashboard/Users/Security Lab/Admin trả không có quyền khi mở trực tiếp. Inspector JWT login200 và User JWT truy cập danh sách quản trị403. Lưu hồ sơ. |
| Admin | Có Dashboard/Users/Security Lab; Django Admin trực tiếp bị chặn. Danh sách bảo vệ Admin/Super/Owner, cho phép thao tác cấp User theo API hiện có. CRUD cá nhân đủ năm method đúng; cả ba suite PASS; cả hai XSS/đọc stored PASS. Practice monitoring hiển thị tổng hợp toàn hệ thống gồm audit thật và simulated status tách riêng. Dashboard có log thật, lọc method/status; CSV thành công sau sửa. Legacy Security Lab lưu dữ liệu giả và hiển thị an toàn; lưu hồ sơ và đăng xuất. |
| Super Admin | CRUD đủ năm method đúng, fuzzing/security/rate PASS, reflected/stored/read PASS, lịch sử còn sau đổi tài khoản/đăng nhập lại. Inspector JWT login200. Dashboard, lọc POST+401 và CSV hoạt động. SSO vào Django Admin; User/Admin có link sửa, ngang cấp browser_peer và Owner không có link sửa và checkbox disabled. URL trực tiếp sửa peer trả 403. Lưu fullname Admin cấp dưới thành công. Trang sửa chính mình không có checkbox đổi active/staff/super và không có quyền xóa mình. |
| Owner | CRUD đủ năm method đúng, ba suite PASS, reflected/stored/read PASS. Practice monitoring hoạt động; Dashboard và CSV hoạt động. SSO Django Admin; sửa fullname Super Admin và lưu thành công. Chính mình không có checkbox đổi staff/super và không có link Xóa. JWT User trong Inspector không đổi phiên web Owner; response access/refresh được che, raw request không hiển thị password. Lưu hồ sơ Owner. |

## Các kiểm tra liên vai trò

- User khác (`browser_other`) mở Playground có history `[]`, GET item null, DELETE404; không xem/xóa item của User đầu và không đọc được stored marker của người trước.
- Lịch sử thực hành vẫn còn sau đăng xuất/đăng nhập lại; marker XSS theo session sẽ hết khi chuyển phiên, đúng thiết kế hiện có.
- JWT Inspector login200 → refresh200 → logout200 → refresh401. Cookie web Admin vẫn đăng nhập; JWT thực nghiệm không thay đổi role của phiên web.
- Tab thứ hai đọc cùng hồ sơ Admin; đăng xuất ở tab đầu, tải lại tab hai chuyển về đăng nhập.
- PracticeEvent chỉ metadata; HttpLog/SecurityAudit không chứa fixture password hoặc chuỗi JWT qua truy vấn DB thử. Tại kiểm tra cuối: 159 HttpLog, 104 PracticeEvent, 50 SecurityAudit, đều PASS kiểm tra này.
- DB thật và DB thử đều `integrity_check: ok`. Các tài khoản giả và dữ liệu thực hành nằm trong DB thử, không phải DB thật.

## Lỗi tìm được và đã sửa

1. Trang chủ dựa vào JWT thử để xác định Guest, khiến phiên web đã đăng nhập vẫn báo Khách. Bỏ script inline cũ, cập nhật banner từ verified browser user trong `renderSessionPill`; đúng tên và đủ năm role, được kiểm tra lại trên browser và Node. Các nút Inspector/Security Lab ở header cũng theo role.
2. `safe_next` chưa cho `/playground/` nên Guest bị trả về Hồ sơ. Thêm đúng path cố định vào allowlist, không nới cho URL/query tùy ý. Đã kiểm tra Guest → login → Playground trên browser; regression kiểm URL ngoài vẫn bị loại.
3. Dashboard gửi Accept text/csv nhưng API chỉ có JSONRenderer, trả 406. Export endpoint hỗ trợ đàm phán CSV, vẫn dùng backend permission và giới hạn export hiện có. Error CSV có field/detail và escape formula; response JSON cũ vẫn hỗ trợ. Đã click xuất CSV thành công trên browser ở Admin, Super Admin, Owner; regression dùng đúng Accept text/csv và kiểm Guest401/User403.

Lúc đầu bước chờ sự kiện download làm công cụ browser mất kết nối; sau khôi phục tab, click trực tiếp cho thấy lỗi 406 thực tế. Đã sửa và kiểm tra thông báo xuất thành công từ UI cho cả ba cấp quản trị. Không coi timeout công cụ là kết quả PASS. Không đối chiếu file tải xuống ở thư mục Downloads bằng browser; nội dung/header/filter CSV được kiểm bằng regression API.

## File sửa bổ sung trong lượt này

- `templates/home.html`, `static/js/app.js`: banner dùng phiên browser, header links theo role, bỏ script nhận diện bằng JWT.
- `authentication/browser.py`, `authentication/test_browser.py`: return-to Playground với allowlist và regression redirect an toàn.
- `monitoring/views.py`, `monitoring/tests.py`: CSV negotiation và regression CSV Accept/permissions.
- `scripts/test_auth_ui.cjs`: kiểm banner User/Owner bằng phiên verified, kể cả có JWT thử.
- `webui/tests.py`: hồi quy trang chủ không phụ thuộc JWT thử.
- `README.md`, `docs/LEVEL2_VERIFICATION.md`, `docs/BROWSER_ROLE_VERIFICATION.md`: trạng thái và biên bản lượt này.

## Giới hạn xác nhận

Đã kiểm tra các luồng chức năng Mức 1/2 trong ma trận trên trên trình duyệt desktop local, kèm hồi quy backend/JS. Không tuyên bố kiểm thử mọi tổ hợp dữ liệu, mọi trình duyệt hay production nhiều worker. Không thao tác đổi password thật, không xóa tài khoản thật hoặc cấp role trên DB thật. Các biến thể tấn công CSRF/giả mạo role/object-level được kiểm bằng suite backend, không bơm JavaScript vào trang qua công cụ trình duyệt.

Giới hạn thiết kế giữ nguyên: rate LocMem chỉ một process; stored demo theo session với payload cố định; dispatch nội bộ có latency xử lý, không phải RTT; dashboard HTTP status không tự suy diễn tấn công. Không có Mức 3.

## Dùng phiên bản mới

Khởi động lại server Django do bạn đang quản lý rồi Ctrl+F5. Với DEBUG=False, template loader có cache; chỉ refresh browser có thể chưa đủ sau khi sửa template. Server thử cổng 8009 không dùng DB thật và sẽ được dừng sau kiểm thử. Chạy server sử dụng dữ liệu thật từ đúng repo theo README, ví dụ:

```powershell
Set-Location "$HOME\Documents\ChatGPT\Lập trình KB\HTTP-Data-Processing-Lab"
..\.venv\Scripts\python.exe -X utf8 manage.py runserver 127.0.0.1:8000
```

Chỉ chạy lệnh trên khi cổng không bị server cũ chiếm; dừng bằng Ctrl+C trong đúng cửa sổ terminal bạn đã mở. Không cần migration mới trong lượt này.

## Kiểm tra cuối sau toàn bộ bản sửa

| Kiểm tra | Kết quả thực tế |
|---|---|
| `manage.py test --noinput` | **90/90 PASS**, 196.343s, DB test riêng |
| `manage.py test authentication.test_browser webui --noinput` sau sửa redirect | **13/13 PASS**, 28.288s |
| `manage.py check` | 0 issues |
| `makemigrations --check --dry-run` | No changes detected |
| `migrate --plan` | No planned migration operations |
| `node scripts/test_auth_ui.cjs` | PASS, gồm banner verified User/Owner, JWT riêng và che bí mật |
| `node scripts/test_login_ui.cjs` | PASS |
| `node --check static/js/app.js` | PASS |
| `git diff --check` | PASS |

Kết luận: phạm vi Mức 1/2 local đã thống nhất hoàn chỉnh qua các luồng trong ma trận, không còn lỗi chặn được phát hiện trong vòng này. Không suy rộng kết quả thành chứng nhận an toàn sản xuất hoặc bao phủ mọi trình duyệt/tổ hợp dữ liệu. Branch cuối `develop`, HEAD vẫn `749bde7`, các sửa đổi giữ ở working tree; không push GitHub.
