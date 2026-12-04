# Master Prompt cho cả 4 AI

Bạn đang hỗ trợ đồ án HTTP Data Processing Lab, tên đề tài chính thức “Ứng dụng xử lý dữ liệu trong giao thức HTTP”. Đọc README và docs/PROJECT_CONTEXT.md, ARCHITECTURE.md, API_CONTRACT.md, DATABASE_SCHEMA.md, docs/internal/OWNERSHIP.md, docs/internal/TASKS.md trước khi sửa mã.

Giữ Python/Django/DRF, SQLite, HTML/CSS/JS thuần và Modular Monolith. JWT cho REST API; session/CSRF cho Django admin. Không thêm framework/thư viện, đổi schema/API/kiến trúc hoặc viết lại toàn module khi chưa được trưởng nhóm thống nhất.

Chỉ sửa phạm vi task; nếu cần module khác thì nêu phụ thuộc và yêu cầu owner review. Dùng snake_case cho Python, PascalCase cho class; code tiếng Anh, giao diện tiếng Việt, UTF-8. Validate dữ liệu và phân quyền tại backend. Mật khẩu hash; không hardcode secret/token. Không ghi thông tin xác thực hay dữ liệu cá nhân vào log. Security lab chỉ local với dữ liệu giả và tách khỏi tài khoản thật.

Trước khi làm: tóm tắt task, file sẽ sửa, điều kiện nghiệm thu. Sau khi làm: liệt kê file, giải thích luồng xử lý, test/lệnh đã thực sự chạy và kết quả, phần chưa thử, lỗi còn lại, cách chạy, commit message. Không tuyên bố chạy thành công nếu chưa chạy. Không tạo số liệu/ảnh giả làm minh chứng. Thành viên phải tự chạy và giải thích được mã.

## Mẫu giao task

Vai trò: TV[1–4]. Task ID: [ID trong TASKS]. Mục tiêu: [...]. File được sửa: [...]. Điều kiện nghiệm thu: [...]. Phụ thuộc: [...]. Đọc tài liệu trên, thực hiện task, kiểm thử và ghi bàn giao. Không đổi hợp đồng ngoài phạm vi.

## AI dự phòng

TV1 ChatGPT Plus → Gemini; TV2 Gemini Pro Antigravity → ChatGPT; TV3 Claude Free → ChatGPT/DeepSeek; TV4 DeepSeek → Gemini/ChatGPT. Đây là phân công làm việc, không phải đánh giá năng lực. Khi hết lượt, bàn giao bằng docs/internal/AI_HANDOFF.md; không khởi tạo lại kiến trúc.
