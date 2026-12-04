# Bối cảnh và phạm vi

Nguồn: toàn bộ 5 lượt hội thoại tham chiếu mà công cụ trả về, cùng 4 ảnh đính kèm (1 checklist, 1 bảng rủi ro, 2 ảnh hạn nộp). Các phần giao diện tương tác bị thiếu nội dung trong bản hội thoại không được coi là yêu cầu đã xác định. Bộ V1 chỉ được nhắc đến; chưa có mã nguồn hay link cụ thể được xác minh.

Tên đề tài giữ nguyên: Ứng dụng xử lý dữ liệu trong giao thức HTTP. Tên sản phẩm: HTTP Data Processing Lab. Trọng tâm: xử lý JSON/HTTP Request–Response và quan sát luồng dữ liệu. Quản lý người dùng là bài toán minh họa. Bảo mật và monitoring là phần mở rộng trong MVP.

## MVP đề xuất để nhóm xác nhận

1. Đăng ký, đăng nhập JWT, refresh token.
2. Xem/sửa hồ sơ cá nhân; admin xem danh sách và xóa user thường.
3. Kiểm tra JSON, kiểu dữ liệu, thông báo lỗi và mã HTTP.
4. HTTP Inspector gửi request thật đến danh sách API nội bộ cho phép, hiển thị method, header đã che thông tin xác thực, body, status, response và thời gian. Không proxy URL tùy ý.
5. Nhật ký method, route, status, duration; không lưu body, token hay thông tin cá nhân.
6. Dashboard admin thống kê method/status/thời gian.
7. Thực nghiệm Stored XSS local bằng dữ liệu giả tách biệt và minh chứng bản vá; không triển khai công khai bản cố ý có lỗi.
8. Bộ test, Postman, README, báo cáo và slide với minh chứng thật.

Không mở rộng sang SPA framework, microservices, database khác, OAuth, realtime hay công cụ quét bên ngoài trong giai đoạn này. Django/DRF, SQLite, HTML/CSS/JS thuần, Modular Monolith.

## Timeline (Asia/Saigon)

- Mục tiêu khởi tạo: trước 05/12/2026 theo yêu cầu hiện tại; checklist ảnh ghi hạn 05/12. Chốt gói ban đầu trong 04/12 nếu đủ đầu vào.
- 06–10/12: API/module chính; tích hợp từng phần hằng ngày.
- 11–15/12: hoàn thiện MVP; freeze chức năng 15/12.
- 16–18/12: kiểm thử và thực nghiệm.
- 19/12: bản ứng viên mã nguồn; 20/12: slide, README; 21/12: demo và đóng băng mã nguồn, chỉ sửa lỗi nghiêm trọng.
- **Hạn chính thức theo ảnh: GitHub và slide trước 12:00 ngày 22/12/2026; Word/PDF trước 23:59 ngày 24/12/2026.**
- Chốt báo cáo nội bộ 23/12; mục tiêu nộp sớm 18:00 ngày 24/12.

Hội thoại cũ có mốc chốt code 19, 20 và 21/12 khác nhau. Kế hoạch này phân biệt bản ứng viên / hoàn thiện tài liệu / freeze để tránh hiểu nhầm. Nhân lực 4 người, dự kiến 2 giờ/người/ngày; đây là giả định kế hoạch, chưa có cam kết của từng người.
