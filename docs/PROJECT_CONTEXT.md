# Bối cảnh và phạm vi

Cập nhật v0.4.1 cục bộ: [thiết kế và nâng cấp](V0_4_1_SECURITY.md), [kiểm chứng thực tế](V0_4_1_VERIFICATION.md). Đây là bản sửa chưa commit/push; các mốc v0.4.0/58 test bên dưới ghi nhận baseline lịch sử.

Dự án mới do nhóm 4 sinh viên phát triển năm 2026. Báo cáo năm 2025 chỉ dùng tham khảo, cần trích nguồn khi sử dụng.

Tên đề tài: Ứng dụng xử lý dữ liệu trong giao thức HTTP. Tên sản phẩm: HTTP Data Processing Lab. Trọng tâm: xử lý JSON/HTTP Request–Response và quan sát luồng dữ liệu. Quản lý người dùng là bài toán minh họa. Bảo mật và monitoring là phần mở rộng trong MVP.

## MVP dự kiến — chờ nhóm xác nhận

1. Đăng ký, đăng nhập JWT, refresh token.
2. Xem/sửa hồ sơ cá nhân; admin xem danh sách và xóa user thường.
3. Kiểm tra JSON, kiểu dữ liệu, thông báo lỗi và mã HTTP.
4. HTTP Inspector gửi request thật đến danh sách API nội bộ cho phép, hiển thị method, header đã che thông tin xác thực, body, status, response và thời gian. Không proxy URL tùy ý.
5. Nhật ký method, route, status, duration; không lưu body, token hay thông tin cá nhân.
6. Dashboard admin thống kê method/status/thời gian.
7. Thực nghiệm Stored XSS local bằng dữ liệu giả tách biệt và minh chứng bản vá; không triển khai công khai bản cố ý có lỗi.
8. Bộ test, Postman, README, báo cáo và slide với minh chứng thật.

Không mở rộng sang SPA framework, microservices, database khác, OAuth, realtime hay công cụ quét bên ngoài trong giai đoạn này. Django/DRF, SQLite, HTML/CSS/JS thuần, Modular Monolith.
