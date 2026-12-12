# Hướng dẫn báo cáo ba chương

## Chương 1. Cơ sở lý thuyết và bài toán

Trình bày request/response, methods/status, query/header/body, parsing/validation/serialization, CRUD, CSV và GZip. Giới thiệu Stored XSS, output escaping, auth/access control và rate limiting vừa đủ dùng. Chốt localhost, dữ liệu giả và đúng bốn thực nghiệm; monitoring chỉ cung cấp bằng chứng. Câu hỏi: request thay đổi DB ra sao, lỗi bị chặn đúng không, nén giảm bao nhiêu byte, biện pháp bảo mật thể hiện qua phản hồi và hành vi trình duyệt thế nào?

## Chương 2. Phân tích, thiết kế và xây dựng

Mô tả Client → Django/DRF → SQLite → response; schema và API trong API.md. Giải thích validation trước save, PUT/PATCH, query cơ bản, fixture cùng dataset, sandbox cô lập và danh tính giả. Minh họa sidebar và Inspector tích hợp. Chọn đoạn mã giải thích luồng xử lý thay vì chép toàn chương trình.

## Chương 3. Thực nghiệm và đánh giá

Ghi thời điểm, OS, Python/Django/DRF, địa chỉ localhost, công cụ, dataset, trạng thái cache. Giữ CSV từng lượt, không sửa số liệu cho khớp expected.

| Bài | Bằng chứng | Kết luận cần kiểm chứng |
|---|---|---|
| TN01 | POST/GET/PUT/PATCH/query/DELETE và id | method/status đúng; dữ liệu đọc lại khớp |
| TN02 | input lỗi, expected/actual, SQLite trước/sau | 400/415 đúng; bảng Item không đổi |
| TN03 | định dạng/encoding/headers/raw/decoded bytes | cùng dữ liệu; so kích thước có đơn vị |
| TN04 | 401/403/200, 8 status rate, hai iframe | quyền/giới hạn đúng; trước chạy, sau không chạy |

400/429 có thể PASS khi đúng expected. Không gọi kiểm tra CSP qua Python là bằng chứng thực thi script. Không dùng decoded bytes của fetch làm byte nén. Latency server và client khác nhau; không suy rộng hiệu năng từ một lượt local.

Ảnh: Inspector, TN02 DB không đổi, TN03 byte/tỷ lệ, TN04 trước/sau; không chụp dữ liệu cũ/tài khoản. Kết quả thật ở VERIFICATION.md. Thảo luận giới hạn runserver, cache tiến trình, fixture nhỏ và số lần lặp. Phần đề xuất tương lai phải phân biệt với chức năng đã xây.


Lưu ý giao diện hiện tại: Methods/CRUD (mã nghiên cứu TN01) nằm ngay trong Ứng dụng xử lý dữ liệu, không có trang riêng. Ba menu thực nghiệm là Kiểm tra dữ liệu JSON, Định dạng và nén dữ liệu, Bảo mật HTTP. Mã TN trong báo cáo là định danh nghiên cứu, không phải nhãn trên UI. Dùng số liệu mới tại VERIFICATION.md và CSV cô lập; không trộn số đo lịch sử.
