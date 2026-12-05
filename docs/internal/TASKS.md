# Task và deadline

Thời gian Asia/Saigon, năm 2026. Đây là kế hoạch dự kiến, cần thành viên xác nhận nhận việc; trạng thái không thay cho kiểm tra thực tế. Mỗi task khoảng 1–2 phiên 2 giờ, chia nhỏ tiếp nếu vượt quá.

| ID | TV | Hạn | Kết quả nghiệm thu | Trạng thái (cập nhật 06/12) |
|---|---|---|---|---|
| INIT01 | TV1 | 04/12 | rà soát bộ khung mới; chốt scope, API/schema | Đã đồng bộ tài liệu `v0.4.0`; chờ nhóm chốt |
| INIT02 | TV1 | 04/12 | xác minh truy cập repo private và 6 nhánh | Có repo và nhánh; chờ xác nhận từng người |
| INIT03 | Cả 4 | 04/12 | clone, migrate, check, test, chạy local, tự mô tả task | Chưa xác nhận (`MEMBER_CONFIRMATION.md`) |
| BE01 | TV1 | 06/12 | review baseline user model, API/schema, migration từ rỗng | Đã triển khai trên `develop`; chờ nhóm review |
| BE02 | TV1 | 08/12 | CRUD/JSON/status và ma trận quyền đủ test | Đã triển khai trên `develop` (58 tests PASS); chờ nhóm review |
| BE03 | TV1 | 10/12 | tích hợp frontend/auth/monitoring trên develop | Đã tích hợp `v0.4.0` trên `develop`; chờ test chéo & merge `main` |
| FE01 | TV2 | 07/12 | layout, login/register/profile gọi API thật | Đã triển khai trên `develop`; chờ nhóm test UI |
| FE02 | TV2 | 10/12 | quản lý user admin, lỗi 400/401/403/404 | Đã triển khai trên `develop` (đồng bộ Super Admin); chờ test UI |
| FE03 | TV2 | 14/12 | Inspector allowlist, Dashboard từ monitoring thật | Đã triển khai trên `develop` (có lọc + xuất CSV); chờ test UI |
| SEC01 | TV3 | 07/12 | JWT/refresh/permissions, kiểm thử token | Đã triển khai trên `develop` (JWT blacklist, 429, SSO, Admin hardening) |
| SEC02 | TV3 | 11/12 | thiết kế lab dữ liệu giả độc lập, local-only | Đã triển khai trên `develop` (`LabEntry`, loopback-only) |
| SEC03 | TV3 | 15/12 | minh chứng XSS trước/sau vá, UI an toàn | Code đã xong trên `develop`; cần chụp ảnh minh chứng thật |
| MON01 | TV4 | 08/12 | middleware metadata, mask/exclude nhạy cảm, retention | Đã triển khai trên `develop` (có test & `HttpLogAdmin` chỉ đọc) |
| MON02 | TV4 | 11/12 | logs/stats đúng quyền, tích hợp Dashboard TV2 | Đã triển khai trên `develop` (có filter + CSV export) |
| QA01 | TV4 | 10/12 | Postman collection, danh sách 22 TC, không secret | Đã có `postman/` & `TEST_PLAN.md`; chờ chạy đối chiếu bản `v0.4.0` |
| QA02 | Cả 4, TV4 điều phối | 15/12 | tích hợp MVP, freeze tính năng | Chờ họp nhóm test chéo & chốt freeze `v0.4.0` |
| QA03 | TV4 + owner | 18/12 | 22 TC, thực nghiệm/đo hiệu suất thật, lỗi được ghi | Chưa chạy thu thập số liệu benchmark & ảnh thật |
| DOC01 | TV4 | 10/12 | chương 1 HTTP + nguồn tham khảo | Chưa làm |
| DOC02 | TV1 | 15/12 | chương 2 thiết kế + 3.1 backend | Chưa làm |
| DOC03 | TV2 | 15/12 | chương 3.2 frontend/Inspector, ảnh thật | Chưa làm |
| DOC04 | TV4 | 18/12 | chương 3.3 monitoring + chương 5 đánh giá | Chưa làm |
| DOC05 | TV3 | 18/12 | chương 4 auth/bảo mật, kết quả trước/sau | Chưa làm |
| REL01 | TV1 + cả nhóm | 19/12 | release candidate, sửa lỗi tích hợp | Chưa làm |
| SLIDE01 | TV2 tổng hợp | 20/12 | 23 slide, mỗi TV gửi nội dung module | Chưa làm |
| DEMO01 | Cả 4 | 21/12 | chạy demo từ checkout mới, freeze mã/slide | Chưa làm |
| SUB01 | TV1 | 22/12 trước 12:00 | nộp link GitHub + slide, kiểm tra quyền giảng viên | Chưa làm |
| REPORT01 | TV4 + TV1 | 23/12 | chốt Word/PDF, nguồn/ảnh và mục lục đúng | Chưa làm |
| SUB02 | TV1 | 24/12 mục tiêu 18:00 | nộp Word/PDF, hạn cứng 23:59 | Chưa làm |

Mỗi ngày: cập nhật task đã làm, vướng mắc, commit, ước lượng còn lại; review/tích hợp ngay khi có phần chạy được. Task Done chỉ khi chạy được, đúng contract, có test cần thiết, review, tài liệu/ảnh thật, người làm giải thích được, không secret và đã merge đúng nhánh.
