# Ownership và quyền truy cập

| Vai trò | AI chính / dự phòng | Phạm vi chịu trách nhiệm | Nhánh |
|---|---|---|---|
| TV1, trưởng nhóm | ChatGPT Plus / Gemini | config/, accounts/, requirements, migrations accounts, tích hợp | feature/backend |
| TV2 | Gemini Pro Antigravity / ChatGPT | webui/, templates/, static/, slide | feature/frontend |
| TV3 | Claude Free / ChatGPT, DeepSeek | authentication/, security_lab/, bảo mật | feature/security |
| TV4 | DeepSeek / Gemini, ChatGPT | monitoring/, tests/, postman/, tổng hợp báo cáo | feature/monitoring |

Tất cả có thể đề xuất thay đổi; owner là người review và điều phối, không phải hạn chế quyền kỹ thuật. File chung config/urls.py, config/settings.py, requirements.txt, docs/API_CONTRACT.md, docs/DATABASE_SCHEMA.md cần TV1 và owner bị ảnh hưởng review. TV4 điều phối kiểm thử; mỗi người tự chịu trách nhiệm kiểm thử module.
