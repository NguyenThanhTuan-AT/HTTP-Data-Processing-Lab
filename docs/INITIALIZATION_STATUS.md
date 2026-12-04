# Checklist khởi tạo — kết quả thực tế 04/12/2026

Mục tiêu trước 05/12/2026. Đã xem đủ ảnh checklist 12 mục, bảng rủi ro và ảnh hạn nộp; đã đọc toàn bộ 5 lượt hội thoại công cụ trả về (không còn trang cũ). Không đánh dấu “đã chốt với cả nhóm” khi mới chuẩn bị tài liệu.

| # | Mục trong ảnh | Kết quả hiện tại / bằng chứng |
|---|---|---|
| 1 | Chốt tên sản phẩm | Đã dùng thống nhất HTTP Data Processing Lab trong mã và docs; tên đề tài chính thức giữ nguyên |
| 2 | Chốt MVP | Đã lập phạm vi tại PROJECT_CONTEXT.md; chờ 4 thành viên xác nhận, chưa có phê duyệt giảng viên |
| 3 | Chạy và xác minh V1 | **Chưa làm được với V1**: không có source/link. Đã tạo và kiểm chứng baseline mới, không gọi là V1 |
| 4 | Repo GitHub chung | **Chưa tạo remote**: connector không có create repository, trình duyệt yêu cầu đăng nhập |
| 5 | main/develop/4 nhánh | Chuẩn bị 6 nhánh Git cục bộ; chưa có refs trên GitHub |
| 6 | Skeleton và ownership | Đã có cấu trúc module và OWNERSHIP.md; mapping tên thật ↔ TV còn thiếu |
| 7 | API contract/database | Đã viết theo implementation baseline và migrations, chờ đối chiếu V1/nhóm |
| 8 | Master Prompt/4 AI | Đã có AI_RULES, AI_TV1–4, AI_HANDOFF và tài liệu dùng chung |
| 9 | Task/deadline | Đã có TASKS.md với owner theo TV, deadline và nghiệm thu; chưa có xác nhận nhận việc |
| 10 | Google Drive báo cáo | Đã tạo và readback thư mục gốc + 6 thư mục cấp 1 + 5 chương báo cáo + 4 nhóm evidence; owner đúng tài khoản đã chọn, chưa share |
| 11 | Cả 4 clone/chạy | Chưa xác nhận. README có hướng dẫn; đã kiểm tra bản sao nguồn sạch trên máy hiện tại, không phải clone từ GitHub |
| 12 | Mọi người hiểu task | Chưa xác nhận. MEMBER_CONFIRMATION.md có bảng và mẫu phản hồi thật |

## Kiểm tra chạy

- Python 3.12, Django 5.2.20, DRF 3.18.3, SimpleJWT 5.5.1; toàn bộ dependency pin trong requirements.txt.
- `manage.py migrate --noinput`: thành công với SQLite mới; migrations accounts/monitoring đã tạo.
- `manage.py test --verbosity 2`: **10/10 test đạt**, 25.667 giây; system check không lỗi. Bao gồm nhiều ca: đăng ký/validation/JSON sai, login/refresh, token thiếu/sai/hết hạn, user/admin, không nâng quyền, xóa user/bảo vệ admin, 404/405, log metadata, home và lab 501.
- `scripts/verify_clean_start.py`: **PASS** bản sao chỉ mã nguồn, database mới, check, migrate, không có migration lệch; máy chủ HTTP thật trả home 200, register 201, login 200, profile 200. Lần chạy trong môi trường giới hạn không khởi động được server; chạy lại sau cấp quyền đã đạt. Không coi lần thất bại là pass.
- Chưa xác minh cài dependency trên máy khác, GitHub Actions, clone private remote, Inspector, Dashboard UI, XSS hay toàn bộ 22 TC. CI mới là cấu hình, chưa có run trên GitHub.
- Máy chủ kiểm tra đã dừng; database kiểm tra dùng thư mục tạm, không chứa dữ liệu thật. SQLite cục bộ/secret bị loại khỏi Git.

## Drive đã xác minh

https://drive.google.com/drive/folders/1hWJvMe4OvfTHKjQq47RQGE3JeJ-q13dN

Owner `nguyentuan160619822@gmail.com`; metadata shared=false, chỉ owner tại thời điểm readback. Chưa mời ai. Cấu trúc 01_Project_Management, 02_References, 03_Report (5 chương), 04_Evidence (Backend/Frontend/Security/Monitoring), 05_Slides, 06_Final_Submission. Chưa có báo cáo Word/PDF hoặc slide hoàn chỉnh.

## Danh tính và quyền còn chờ

GitHub connector xác minh NguyenThanhTuan-AT. Người dùng gửi link canhhtungg nhưng chưa nói thuộc TV nào. Yêu cầu mới: 4 người ngang quyền/full quyền → GitHub Admin cho cả 4 và Drive Editor cho cả 4, không chia sẻ công khai. Chưa đủ tên/GitHub/email hoặc mapping TV để thực hiện. Không suy ra email từ username và không xác nhận thay thành viên.

## Đầu vào cần để đóng checklist

1. Đăng nhập GitHub ở trang tạo repo đang mở để tạo repo private và đẩy baseline, rồi xác minh đủ 6 nhánh.
2. Source V1 hoặc xác nhận không có V1; nếu có phải diff model/endpoints/migrations trước khi tích hợp.
3. Bảng 4 người: TV1–4, tên, GitHub username, email Drive. Sau đó cấp quyền và readback.
4. Từng người gửi xác nhận clone/chạy/hiểu task theo MEMBER_CONFIRMATION.md.

Không tính tỷ lệ hoàn thành 100% vì nhiều mục cần xác nhận/quyền thực tế.
