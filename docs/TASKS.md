# Task và deadline

Thời gian Asia/Saigon, năm 2026. Các task khởi tạo do trợ lý làm được ghi riêng trong INITIALIZATION_STATUS; bảng này là phân công để thành viên thực hiện/xác nhận, chưa phải cam kết đã nhận việc. Mỗi task khoảng 1–2 phiên 2 giờ, chia nhỏ tiếp nếu vượt quá.

| ID | TV | Hạn | Kết quả nghiệm thu | Trạng thái |
|---|---|---|---|---|
| INIT01 | TV1 | 04/12 | cung cấp/đối chiếu V1; chốt scope, API/schema | Chờ V1 và xác nhận |
| INIT02 | TV1 | 04/12 | repo private, main/develop/4 feature, 4 admin | Chờ đăng nhập/danh tính |
| INIT03 | Cả 4 | 04/12 | clone, migrate, check, test, chạy local, tự mô tả task | Chưa xác nhận |
| BE01 | TV1 | 06/12 | review baseline user model, API/schema, migration từ rỗng | Chờ review |
| BE02 | TV1 | 08/12 | CRUD/JSON/status và ma trận quyền đủ test | Chờ review/bổ sung |
| BE03 | TV1 | 10/12 | tích hợp frontend/auth/monitoring trên develop | Chưa làm |
| FE01 | TV2 | 07/12 | layout, login/register/profile gọi API thật | Chưa làm |
| FE02 | TV2 | 10/12 | quản lý user admin, lỗi 400/401/403/404 | Chưa làm |
| FE03 | TV2 | 14/12 | Inspector allowlist, Dashboard từ monitoring thật | Chưa làm |
| SEC01 | TV3 | 07/12 | JWT/refresh/permissions, kiểm thử token | Chờ review/bổ sung |
| SEC02 | TV3 | 11/12 | thiết kế lab dữ liệu giả độc lập, local-only | Chưa làm |
| SEC03 | TV3 | 15/12 | minh chứng XSS trước/sau vá, UI an toàn | Chưa làm |
| MON01 | TV4 | 08/12 | middleware metadata, mask/exclude nhạy cảm, retention | Chờ review/bổ sung |
| MON02 | TV4 | 11/12 | logs/stats đúng quyền, tích hợp Dashboard TV2 | Chờ review/bổ sung |
| QA01 | TV4 | 10/12 | Postman collection, danh sách 22 TC, không secret | Chưa làm |
| QA02 | Cả 4, TV4 điều phối | 15/12 | tích hợp MVP, freeze tính năng | Chưa làm |
| QA03 | TV4 + owner | 18/12 | 22 TC, thực nghiệm/đo hiệu suất thật, lỗi được ghi | Chưa làm |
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
