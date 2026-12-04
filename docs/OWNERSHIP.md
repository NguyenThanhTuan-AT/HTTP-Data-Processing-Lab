# Ownership và quyền truy cập

| Vai trò | AI chính / dự phòng | Phạm vi chịu trách nhiệm | Nhánh |
|---|---|---|---|
| TV1, trưởng nhóm | ChatGPT Plus / Gemini | config/, accounts/, requirements, migrations accounts, tích hợp | feature/backend |
| TV2 | Gemini Pro Antigravity / ChatGPT | webui/, templates/, static/, slide | feature/frontend |
| TV3 | Claude Free / ChatGPT, DeepSeek | authentication/, security_lab/, bảo mật | feature/security |
| TV4 | DeepSeek / Gemini, ChatGPT | monitoring/, tests/, postman/, tổng hợp báo cáo | feature/monitoring |

Tất cả có thể đề xuất thay đổi; owner là người review và điều phối, không phải hạn chế quyền kỹ thuật. File chung config/urls.py, config/settings.py, requirements.txt, docs/API_CONTRACT.md, docs/DATABASE_SCHEMA.md cần TV1 và owner bị ảnh hưởng review. TV4 điều phối kiểm thử; mỗi người tự chịu trách nhiệm kiểm thử module.

Yêu cầu mới của người dùng: cả 4 thành viên có quyền ngang nhau/full quyền. Cấu hình đích: GitHub Admin cho cả 4 trên repo private; Drive Editor trên thư mục gốc và các thư mục kế thừa. Drive chỉ có một owner đối với My Drive, Editor không chuyển quyền sở hữu. Chưa cấp quyền do thiếu danh tính và repo chưa tạo. Không bật chia sẻ công khai.

Danh tính GitHub đã xác minh qua kết nối: NguyenThanhTuan-AT. Link do người dùng cung cấp: https://github.com/canhhtungg ; chưa biết vai trò TV nào. Hai thành viên khác và email Drive còn thiếu. Chưa lập CODEOWNERS giả bằng username chưa xác nhận.
