# Kiểm thử và minh chứng

MVP v0.5.0 ngày 10/12/2026: full **84/84 PASS**, gồm 75 baseline và 9 test mới tại `security_lab/test_practice.py`; HTTP loopback và migration copy cũng PASS. [Biên bản, file sửa, lệnh kiểm thử và giới hạn](MVP_VERIFICATION.md). Không đồng nhất HTTP smoke với kiểm thử trình duyệt thật.

Cập nhật v0.4.1 cục bộ: [thiết kế và nâng cấp](V0_4_1_SECURITY.md), [kiểm chứng thực tế](V0_4_1_VERIFICATION.md). Đây là bản sửa chưa commit/push; các mốc v0.4.0/58 test bên dưới ghi nhận baseline lịch sử.

| ID | Trường hợp | Mong đợi |
|---|---|---|
| TC01 | đăng ký hợp lệ | 201, password không trả |
| TC02 | trùng email | 400 |
| TC03 | email sai | 400 |
| TC04 | JSON sai cú pháp | 400 |
| TC05 | login đúng | 200, access/refresh |
| TC06 | login sai | 401 |
| TC07 | profile token hợp lệ | 200 |
| TC08 | thiếu token | 401 |
| TC09 | token hết hạn | 401 |
| TC10 | token không hợp lệ | 401 |
| TC11 | user gọi admin API | 403 |
| TC12 | cập nhật hồ sơ | 200, không nâng quyền |
| TC13 | admin xóa user thường | 204 |
| TC14 | id không tồn tại | 404 |
| TC15 | method không hỗ trợ | 405 |
| TC16 | Inspector gửi request | response thật, đúng quyền |
| TC17 | middleware | method/route/status đúng |
| TC18 | thời gian | duration không âm |
| TC19 | bản vá XSS | nội dung không thực thi |
| TC20 | dữ liệu nhạy cảm | không có token/password/body/query trong log |
| TC21 | clone/cài mới | migrate/check/test/run đạt |
| TC22 | nghiệp vụ toàn hệ thống | chạy demo không lỗi nghiêm trọng |

Test tự động hiện tại bao phủ 58 ca kiểm thử Django (`tests/`, `accounts/`, `authentication/`, `monitoring/`, `security_lab/`, `webui/`), kịch bản đồng bộ phiên JS (`node scripts/test_auth_ui.cjs`) và kiểm thử khởi chạy sạch (`python scripts/verify_clean_start.py`), bao gồm cả TC16, TC19, SSO/Django Admin hardening và luồng nghiệp vụ đầu-cuối (TC22). TC21 trên từng máy vẫn cần xác nhận thực tế theo [mẫu nội bộ](internal/MEMBER_CONFIRMATION.md). Đo hiệu suất bằng `scripts/benchmark_local.py` phải ghi số request, máy, phiên bản, dữ liệu, thời điểm, median/p95 và giới hạn; không suy luận từ test nhỏ thành kết quả tải.

Nhật ký mỗi chức năng: người, task, mục đích, file/commit, luồng, input/output, ca kiểm thử, kết quả thật, lỗi/cách sửa, hình minh chứng, nội dung báo cáo. Đặt tên BE_01_register_success.png, FE_01_inspector.png, SEC_02_xss_before_fix.png, MON_01_logs.png…; che credential.
