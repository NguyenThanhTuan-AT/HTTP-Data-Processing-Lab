# Trạng thái khởi tạo

Ngày ghi nhận: 04/12/2026. Bộ khung dự án mới sử dụng quy ước v0.1.0; chưa xác nhận có release/tag.

## Hiện trạng mã nguồn

Có Django/DRF, SQLite, custom User, JWT, API tài khoản, middleware metadata HTTP và API thống kê admin. Có migrations, kiểm thử tích hợp và script kiểm tra khởi động sạch.

Chưa có giao diện nghiệp vụ, HTTP Inspector, Dashboard trực quan, thực nghiệm XSS, retention cho nhật ký hoặc xác minh production. Kế hoạch kiểm thử không đồng nghĩa với toàn bộ ca đã đạt.

## Kết quả kiểm thử đã ghi nhận trước đợt chỉnh tài liệu

Nhật ký khởi tạo ghi nhận migrate thành công, 10/10 test tự động đạt và script `scripts/verify_clean_start.py` đạt trên máy phát triển với database mới. Đây là kết quả lịch sử, không phải lần chạy lại trong đợt chỉnh tài liệu và không chứng minh cài đặt thành công trên máy của cả nhóm. Chưa xác nhận CI đạt, toàn bộ 22 ca kiểm thử, hiệu suất hoặc production.

Mỗi thành viên cần tự xác minh môi trường theo mẫu nội bộ. Không lưu database, khóa bí mật hoặc dữ liệu tài khoản thật trong repository.
