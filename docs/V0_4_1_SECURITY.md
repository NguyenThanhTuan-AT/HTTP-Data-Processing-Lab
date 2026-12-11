# v0.4.1 — Unified Authentication & Hierarchical RBAC

Bản sửa cục bộ từ `develop` / `749bde7`, chưa commit, push hoặc phát hành tag. Không thay đổi mã nguồn Monitoring. Hướng dẫn này thay thế mô tả trao đổi JWT sang BrowserIdentity của v0.4.0.

## Nâng cấp trên Windows / Git Bash

Chạy từ root repository, không chạy trong `webui/`. Dừng các server đang chạy trước khi nâng cấp; server dùng auto-reload có thể nạp mã mới trong khi database vẫn ở schema cũ và trả 503. Không xóa database.

Với checkout hiện tại, Python ở thư mục cha:

```bash
cd ~/Documents/ChatGPT/'Lập trình KB'/HTTP-Data-Processing-Lab
PY=../.venv/Scripts/python.exe
"$PY" scripts/backup_sqlite.py --output db.pre-v041.sqlite3
"$PY" manage.py migrate --plan
"$PY" manage.py migrate --noinput
"$PY" manage.py check
```

Đây là các lệnh người quản trị tự chạy sau khi kiểm tra bản sửa. Agent chỉ migrate database tạm/bản sao, chưa migrate database thật. Script backup dùng SQLite online backup qua kết nối nguồn chỉ đọc, bao gồm WAL đã commit; từ chối ghi đè backup có sẵn. Chọn tên backup khác nếu đã tồn tại. Nếu dùng venv trong root, thay `PY=.venv/Scripts/python.exe`. `DJANGO_DB_PATH` có thể chọn database thử nghiệm riêng; bỏ biến này khi muốn dùng `db.sqlite3` thật. Không để biến trỏ nhầm database khi chạy management command.

Migration thêm trường/ràng buộc và bảng audit; giữ nguyên tài khoản, hash mật khẩu, dữ liệu Monitoring/Lab và bản ghi JWT. Các BrowserIdentity cũ không được tự chuyển thành phiên mới: xóa liên kết Django session và refresh lưu trong BrowserIdentity cũ, yêu cầu đăng nhập lại. JWT độc lập vẫn tuân theo thời hạn/blacklist của chính token; logout web không thu hồi JWT thực nghiệm.

## Chọn, chuyển giao và khôi phục Owner

Không migration/startup nào tự chọn Owner, không có ưu tiên cho `admin1` hay tài khoản đầu tiên. Cài đặt cũ sau migrate có **0 Owner** cho tới khi quản trị viên chọn tường minh. `createsuperuser` và `ensure_local_admin` chỉ tạo Super Admin; không tạo Owner. `ensure_local_admin --sync-password` vẫn là thao tác local đáng tin cậy, có thể sửa tài khoản đã chỉ định; không chạy tùy tiện. Script `run_local.ps1` cũ vẫn migrate và gọi `ensure_local_admin --if-configured` khi có cấu hình môi trường; muốn nâng cấp có kiểm soát, dùng các bước thủ công ở trên.

Tài khoản đích phải tồn tại, active và có password dùng được. Với cài đặt mới, tạo tài khoản bằng `createsuperuser` trước rồi chọn đúng username:

```bash
"$PY" manage.py provision_owner USERNAME --mode initial --confirm USERNAME
"$PY" manage.py provision_owner NEW_USERNAME --mode transfer --from-owner OLD_USERNAME --confirm NEW_USERNAME
"$PY" manage.py provision_owner RECOVERY_USERNAME --mode recovery --from-owner OLD_USERNAME --confirm RECOVERY_USERNAME
```

Thay các tên viết hoa bằng username thật, không giữ nguyên placeholder. `--confirm` phải khớp chính xác đích; transfer/recovery phải chỉ đúng Owner hiện tại và một đích khác. Recovery dùng khi không thể đăng nhập Owner cũ nhưng còn quyền máy chủ; không yêu cầu mật khẩu Owner cũ. Nó không đổi mật khẩu tài khoản nào. Nếu không còn Owner do can thiệp trực tiếp ngoài ứng dụng, dùng `initial`. Tài khoản đích không active/password unusable phải được sửa bằng quy trình local tường minh trước. Thao tác atomic, khóa ghi trước khi đọc trên SQLite; Owner cũ thành Super Admin, không bị xóa/khóa. Phiên của cả hai được đánh giá lại khi request tiếp theo vì snapshot quyền thay đổi.

Database có partial unique constraint tối đa một `is_owner=true` và check constraint Owner luôn active/staff/superuser. `is_owner` không editable trong web/serializer. Web không thể tạo, chuyển, xóa, khóa hoặc hạ Owner; chỉ self profile/password theo luồng hiện có được giữ lại.

## Phiên web và JWT

| Mục đích | Cơ chế |
|---|---|
| Web, Profile, Users, Dashboard, Security Lab | BrowserIdentity + cookie HttpOnly; CSRF trên request unsafe |
| Django Admin | Cùng BrowserIdentity và Django session liên kết; chỉ Owner/Super Admin |
| Inspector / Postman | JWT độc lập, không dùng phiên cookie |

`GET /api/browser-session/` cấp/đọc cookie khởi tạo và CSRF cookie, trả `{user, version}`; không trả token/secret. `POST` nhận `{username, password, version, next?}` với cookie và CSRF, dùng Django authenticate và cùng scope throttle `login` mặc định 30/min. Không nhận JWT exchange. `DELETE` nhận `{version}` với cookie/CSRF, thu hồi browser identity và Django session liên kết. Rotation đổi secret, version, CSRF và session key khi login/switch. Thời hạn server cố định 8 giờ; không kéo dài bằng polling. Mật khẩu, trạng thái active hoặc quyền thay đổi làm phiên cũ bị thu hồi ở request tiếp theo.

DRF ưu tiên header Authorization nếu **có mặt**, kể cả sai định dạng/rỗng: JWT sai trả 401 và không fallback sang cookie. JWT hợp lệ thiếu quyền trả 403. Không có header thì dùng BrowserIdentity; unsafe browser request kiểm tra Django CSRF. Thêm `X-CSRFToken` và gửi cookie cùng origin. POST JWT login/refresh/logout giữ hợp đồng Postman; logout JWT chỉ blacklist refresh cùng chủ sở hữu, không tác động web.

Frontend không ghi access/refresh JWT web vào localStorage. Login web không nhận JWT. Inspector tạo token riêng và chỉ giữ trong bộ nhớ trang, mất khi reload/đổi cổng; cả no-auth và JWT mode dùng `credentials: omit`, không tự refresh hoặc tự logout web khi gặp 401. Token legacy trong localStorage được xóa khi mỗi origin mở mã mới; JavaScript không thể xóa storage của các origin chưa truy cập. Dữ liệu token thực nghiệm trong Inspector là dữ liệu dùng cho bài thử, không phải credential phiên web.

Cookie host-only, path `/`, SameSite Strict, HttpOnly cho BrowserIdentity/session; HTTPS đặt Secure cho cả cookie session, identity và CSRF. HTTP chỉ cho loopback development. Không mở CORS hoặc trust origin khác cổng: tab tại 8002 gọi API 8002, không gọi chéo sang 8001. Cookie không phân tách port nên cùng hostname chia sẻ phiên khi cùng DB và secret key. `localhost` và `127.0.0.1` là hai hostname khác nhau. Không đặt dịch vụ không đáng tin trên cùng hostname. Triển khai HTTPS qua proxy cần cấu hình Django/proxy đáng tin phù hợp; bản này không tự trust forwarded headers.

Cross-port dùng polling 10 giây/focus/pageshow; BroadcastChannel chỉ hỗ trợ các tab cùng origin. Tab cũ dùng version cũ không được logout/switch phiên mới. Không lấy JWT ở cổng cũ hoặc trả refresh secret để khôi phục cổng mới. BrowserIdentity mới không lưu JWT; trường `refresh` cũ giữ để migration tương thích và luôn rỗng sau nâng cấp.

Security Lab unsafe giữ CSP `sandbox allow-scripts` **không** `allow-same-origin`, cùng `connect-src 'none'`, `form-action 'none'`, `base-uri 'none'`. Kể cả mở trực tiếp URL render, script giả lập không có cùng origin với app và không thể đọc/gọi credential phiên web. Safe mode vẫn escape và cấm script. Không gỡ sandbox để thử payload.

## Phân cấp và audit

Owner > Super Admin > Admin > User > Guest. Actor phải cao hơn **cấp hiện tại của target trong DB**, và cấp được gán phải thấp hơn actor. Chỉ Owner cấp/thu hồi Super Admin. API Admin hiện có không được mở rộng: vẫn chỉ xóa user thường, không xóa staff/superuser kể cả actor là Owner. Admin không được vào Django Admin như baseline.

Django Admin kiểm tra riêng, không tin `is_superuser` bypass của Django. Chặn edit/delete/disable/demote/reset-password ngang cấp hoặc cấp trên, direct URL/POST và bulk có lẫn target cấm đều bị từ chối toàn bộ. Giữ self profile/password; không self delete/disable/demote. Groups/user_permissions chỉ đọc; gỡ đăng ký Group/Permission/Session/LogEntry và token models để không có đường vòng sửa quyền/phiên/audit. SecurityAudit chỉ xem, không add/change/delete/action qua web.

Audit lưu thời điểm, ID actor/target độc lập FK, loại hành động và **tên trường**, không ghi giá trị hồ sơ, request body, password, token hoặc secret. Bao gồm login/logout/revoke, cập nhật profile/account, đổi mật khẩu, xóa/bulk và provisioning/transfer/recovery. Django account LogEntry mới dùng nhãn Account #ID thay username. Nhật ký cũ không bị viết lại. Chủ máy có quyền shell/DB vẫn có thể sửa dữ liệu; bảo vệ audit ở tầng ứng dụng không thay thế append-only log ngoài máy chủ.

## Kiểm chứng và giới hạn

Xem [biên bản kiểm chứng](V0_4_1_VERIFICATION.md). Không có reset/pull/commit/push, không migrate DB thật hay chọn Owner thật. Khi rollback mã, restore backup tương ứng thay vì chạy mã cũ trên schema/phiên mới mà không đánh giá migration. Backup chứa dữ liệu thật, giữ local và không đưa lên Git/Drive.
