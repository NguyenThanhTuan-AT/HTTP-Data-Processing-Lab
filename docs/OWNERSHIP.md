# Ownership và quyền truy cập

| Vai trò | AI chính / dự phòng | Phạm vi chịu trách nhiệm | Nhánh |
|---|---|---|---|
| TV1, trưởng nhóm | ChatGPT Plus / Gemini | config/, accounts/, requirements, migrations accounts, tích hợp | feature/backend |
| TV2 | Gemini Pro Antigravity / ChatGPT | webui/, templates/, static/, slide | feature/frontend |
| TV3 | Claude Free / ChatGPT, DeepSeek | authentication/, security_lab/, bảo mật | feature/security |
| TV4 | DeepSeek / Gemini, ChatGPT | monitoring/, tests/, postman/, tổng hợp báo cáo | feature/monitoring |

Tất cả có thể đề xuất thay đổi; owner là người review và điều phối, không phải hạn chế quyền kỹ thuật. File chung config/urls.py, config/settings.py, requirements.txt, docs/API_CONTRACT.md, docs/DATABASE_SCHEMA.md cần TV1 và owner bị ảnh hưởng review. TV4 điều phối kiểm thử; mỗi người tự chịu trách nhiệm kiểm thử module.

Yêu cầu mới của người dùng: cả 4 thành viên có quyền ngang nhau/full quyền. Cấu hình đích: GitHub Admin cho cả 4 trên repo private; Drive Editor trên thư mục gốc và các thư mục kế thừa. Drive chỉ có một owner đối với My Drive, Editor không chuyển quyền sở hữu. Repo private đã có, chưa cấp/xác minh đủ 4 người vì thiếu danh tính. Lời mời có sẵn cho canhhtungg đang pending; chưa biết effective permission sau chấp nhận. Không bật chia sẻ công khai. Repo thuộc tài khoản cá nhân có owner/collaborator; chưa được coi collaborator ngang quyền quản trị với owner. Cần kiểm tra khả năng cấp role thực tế hoặc organization phù hợp nếu phải có 4 admin.

Danh tính GitHub đã xác minh qua kết nối: NguyenThanhTuan-AT. Link do người dùng cung cấp: https://github.com/canhhtungg ; chưa biết vai trò TV nào. Hai thành viên khác và email Drive còn thiếu. Chưa lập CODEOWNERS giả bằng username chưa xác nhận.
