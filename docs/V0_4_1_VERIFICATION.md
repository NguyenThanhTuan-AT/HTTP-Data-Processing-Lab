# Biên bản triển khai và kiểm chứng v0.4.1

Ngày 06/12/2026, Windows cục bộ. Checkout `HTTP-Data-Processing-Lab`, branch `develop`, HEAD giữ nguyên `749bde7` cả đầu và cuối. Baseline working tree clean; không có thay đổi mới của user cần ghi đè. Không reset, pull, commit hoặc push.

## Kết quả triển khai

- Phiên web là BrowserIdentity server-side độc lập JWT, cookie HttpOnly + CSRF, kiểm tra active/quyền/hash/expiry mỗi protected request, rotation và stale-version fence. Inspector/JWT/no-auth bỏ cookie và không tự refresh/revoke web.
- System Owner singleton được DB bảo vệ; chỉ chọn/chuyển/khôi phục bằng command local có xác nhận username. Không gán Owner cho account thật.
- Strict hierarchy chặn quản trị ngang/cao cấp và gán rank ngang/cao actor; giữ self profile/password, chặn self delete/disable/demote. Django Admin và API có kiểm tra server riêng, mixed bulk bị từ chối toàn bộ, indirect permission/session paths bị gỡ hoặc chỉ đọc. API Admin không mở rộng quyền.
- Audit account/security không ghi secrets hoặc giá trị hồ sơ; audit chỉ đọc qua web. UI giữ bố cục, hiển thị Owner và bỏ link/disable checkbox trên tài khoản không được quản trị.
- Mã Monitoring không thay đổi. Sandbox CSP của Security Lab được giữ; sửa nhận diện header Authorization rỗng để không fallback cookie.

## Baseline

Chạy độc lập trước sửa: `python manage.py test --noinput` — **58/58 PASS**, 76.133 giây. Sau nâng cấp, test về exchange JWT và logout JWT được cập nhật theo hợp đồng mới; không tuyên bố các assertion cũ về liên kết web/JWT được giữ nguyên. Test self-protection cũ được giữ và siết POST giả mạo readonly field thành 403.

## Kiểm thử Django

- Lượt full trên mã hiện tại: **75/75 PASS**, 226.698 giây, database do Django test runner tạo/hủy; không dùng database thật.
- Có 17 test mới trong `accounts/test_hierarchy.py` và `authentication/test_unified.py` so với 58 baseline.
- Chạy riêng nhóm admin/hierarchy/unified sau thay đổi Admin UI/audit: **26/26 PASS**.
- Sau khi bổ sung assertion tích cực cho self profile/password vào test hiện có, chạy lại ca đó: **1/1 PASS** (8.392 giây). Xác nhận self sửa profile qua Django Admin, đổi password thành công, có audit, phiên cũ mất quyền truy cập và cần login lại. Đây không phải một test mới tăng tổng số.
- Bao phủ DB constraints, initial/transfer/recovery/validation Owner; hai Super Admin hai chiều bị chặn edit/demote/disable/delete/password; Owner grant/revoke; lower denied; direct POST/bulk hỗn hợp/self; indirect groups/permissions/audit; inactive/expiry/password/rank; CSRF và cross-origin; header JWT sai/rỗng không fallback; logout/test JWT độc lập; stale tab không thu hồi login mới; Postman refresh/blacklist.
- `manage.py check`: 0 issues. `makemigrations --check --dry-run`: No changes detected.

## Kiểm thử JavaScript

`node scripts/test_auth_ui.cjs` — **PASS**: cookie web auth, CSRF header, memory-only JWT thực nghiệm, omit credentials trong Inspector, không auto refresh/revoke, authority polling và Admin logout/switch. `node --check` tất cả file `static/js/*.js` — PASS. `git diff --check` — PASS.

## Khởi động sạch

`python scripts/verify_clean_start.py` — **PASS**: source-only copy, SQLite mới, check/migrate/migration-drift, HTTP home/register/JWT login/profile thật. Script đã ép `DJANGO_DB_PATH` vào database tạm để không thừa hưởng đường dẫn database thật. Tái dùng Python dependencies đã cài; không xác nhận clone GitHub mới hay máy thành viên khác.

Lần đầu bị giới hạn HTTP/tiến trình của môi trường thực thi. Đã chạy lại với quyền được cấp và đạt; không hạ cấu hình bảo mật ứng dụng để vượt lỗi môi trường.

## HTTP đa cổng

`python scripts/verify_cross_port.py` — **PASS** trên hai server HTTP thật cùng hostname, database tạm và secret riêng, cổng trống được chọn động. Kiểm tra cookie APIs/Admin, PATCH+CSRF, chặn cross-origin, invalid JWT/no-auth, refresh/blacklist JWT độc lập, switch account, stale logout 409, logout có hiệu lực ở port kia. Script tự tạo/hủy DB và dừng server thử nghiệm.

## Trình duyệt thật

Đã thao tác bằng trình duyệt tích hợp, cùng hostname `127.0.0.1`, hai server dùng `.verification/browser.sqlite3`:

1. Login tài khoản fixture Owner tại 8001, profile API tải được và hiện System Owner.
2. Mở tab 8002/profile không login lại; profile tải được bằng cookie, PATCH fullname thành công với CSRF.
3. 8002/users tải danh sách, Owner hiện đúng vai trò/nút bảo vệ; Dashboard tải stats/logs; Security Lab tải entries và safe preview.
4. 8002/admin vào được qua SSO, không nhập lại password.
5. Logout web tại 8001; tab Admin 8002 tự về login qua polling.

Không dùng cặp 8000/8001 vì 8000 đã có server auto-reload của user. Không dừng server đó; giữ riêng các server thử nghiệm 8001/8002, đã dừng và đóng tab thử nghiệm sau kiểm chứng. Những thay đổi audit/UI Admin cuối được kiểm chứng bằng Django tests; không tuyên bố từng màn hình cuối đã kiểm tra lại bằng mắt. Không lưu ảnh minh chứng hoặc benchmark hiệu năng mới.

## Migration và bảo toàn database thật

Đã mở `db.sqlite3` chỉ đọc và tạo online backup `.verification/pre-v041-backup.sqlite3` **trước khi migrate bản sao**. Chỉ migrate `.verification/migration-copy.sqlite3`; xác nhận:

- Toàn bộ cột và giá trị của 3 tài khoản cũ không đổi; 0 Owner được tự gán.
- Giữ 527 HttpLog, 2 LabEntry, 22 OutstandingToken và 12 BlacklistedToken; không đổi số dòng các bảng này.
- Xóa refresh legacy trong BrowserIdentity trên bản sao; phiên web cũ phải login lại.
- SHA-256 database thật trước/sau và kiểm tra cuối khớp: `f03aa33e6fe4b6c24f27654e5ddc58782b9d3f64d1d42cb5bffe9269a4387ca3`.
- Script backup mới đã thử trên DB fixture: integrity_check OK và từ chối ghi đè backup có sẵn.

Không migrate hoặc sửa tài khoản/database thật. `.verification/` cùng SQLite/backups được ignore, chỉ giữ local; chứa backup dữ liệu thật, không chia sẻ. Output local: `final-current-tests.txt`, `final-targeted-tests.txt`, `self-profile-password.txt`, `cross-port-http.txt`, `clean-start.txt`, `migration-result.json` trong `.verification/`.

## Các lựa chọn và giới hạn còn lại

- User phải dừng server auto-reload, backup, migrate và provision Owner theo [hướng dẫn](V0_4_1_SECURITY.md). Trước đó phiên browser fail-closed (503) là dự kiến, không tự migrate để sửa tại chỗ.
- Thời hạn web cố định 8 giờ. Đổi password/quyền yêu cầu login lại; polling UI có thể trễ đến 10 giây nhưng backend kiểm tra từng request.
- Chỉ Owner quản lý Super Admin; Group/Permission không có web editor. Owner cũ sau transfer còn Super Admin. Đây là lựa chọn có chủ đích, không tự disable/xóa người cũ.
- API xóa tài khoản quản trị vẫn bị cấm cả với Owner; dùng Django Admin đúng hierarchy cho các thao tác cấp cao được phép.
- Audit chống sửa qua ứng dụng; chưa có hạ tầng append-only bên ngoài. Quyền shell/DB vẫn là trust boundary.
- HTTPS/Secure được kiểm tra bằng Django test client, chưa chạy server TLS/proxy production thật. Chỉ HTTP loopback được phép trong phát triển. Không có kiểm thử tải, race stress nhiều worker hoặc DB engine khác SQLite.
- Token JWT legacy ở origin chưa mở lại không thể được JavaScript của origin khác xóa. Mã mới không lưu web JWT; JWT độc lập tuân theo thời hạn/blacklist riêng.
- Giữ trường refresh legacy rỗng để migration additive; không cung cấp qua API/Admin. Bản v0.4.1 chưa được áp dụng lên DB thật hoặc phát hành Git.

## Danh sách chính xác các file thay đổi

46 file trong working tree; `M` sửa file có sẵn, `A` file mới chưa được git add.

| Trạng thái | File |
|---|---|
| M | `.gitignore` |
| M | `README.md` |
| M | `accounts/admin.py` |
| M | `accounts/management/commands/ensure_local_admin.py` |
| M | `accounts/models.py` |
| M | `accounts/serializers.py` |
| M | `accounts/test_admin.py` |
| M | `accounts/views.py` |
| M | `authentication/admin_access.py` |
| M | `authentication/browser.py` |
| M | `authentication/models.py` |
| M | `authentication/test_browser.py` |
| M | `authentication/test_sso.py` |
| M | `authentication/views.py` |
| M | `config/settings.py` |
| M | `docs/API_CONTRACT.md` |
| M | `docs/ARCHITECTURE.md` |
| M | `docs/CHANGELOG.md` |
| M | `docs/DATABASE_SCHEMA.md` |
| M | `docs/INITIALIZATION_STATUS.md` |
| M | `docs/PROJECT_CONTEXT.md` |
| M | `docs/TEST_PLAN.md` |
| M | `scripts/test_auth_ui.cjs` |
| M | `scripts/verify_clean_start.py` |
| M | `security_lab/views.py` |
| M | `static/js/app.js` |
| M | `static/js/dashboard.js` |
| M | `static/js/inspector.js` |
| M | `static/js/login.js` |
| M | `static/js/profile.js` |
| M | `static/js/security_lab.js` |
| M | `static/js/users.js` |
| M | `templates/webui/login.html` |
| M | `templates/webui/profile.html` |
| M | `templates/webui/settings.html` |
| A | `accounts/management/commands/provision_owner.py` |
| A | `accounts/migrations/0002_securityaudit_alter_user_options_user_is_owner_and_more.py` |
| A | `accounts/policy.py` |
| A | `accounts/test_hierarchy.py` |
| A | `authentication/backends.py` |
| A | `authentication/migrations/0002_browseridentity_expires_at_browseridentity_user.py` |
| A | `authentication/test_unified.py` |
| A | `docs/V0_4_1_SECURITY.md` |
| A | `docs/V0_4_1_VERIFICATION.md` |
| A | `scripts/backup_sqlite.py` |
| A | `scripts/verify_cross_port.py` |
