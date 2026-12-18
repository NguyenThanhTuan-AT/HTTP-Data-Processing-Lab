# Hướng dẫn viết báo cáo và thuyết trình

## Chương 1 — Cơ sở lý thuyết

HTTP method, status, headers, body; JSON parsing/validation, CRUD, CSV/GZip; xác thực/phân quyền, giới hạn yêu cầu, Stored XSS và output escaping. Phạm vi localhost, dữ liệu giả, bốn nhóm nghiên cứu; monitoring chỉ thu bằng chứng.

## Chương 2 — Phân tích, thiết kế và xây dựng

Trình duyệt → Django/DRF → SQLite → response. Giải thích API, model, middleware LocalOnly/Measurement, Inspector, kiểm tra headers riêng, dataset và các phép bảo mật. Phân biệt Item CRUD, XssPayload và XssItem; Stored XSS V2 dùng một iframe sandbox ẩn, CSP, kiểm chứng postMessage và API dữ liệu giả do trang chính gọi. Không mô tả hai iframe của bản cũ như bản hiện tại.

## Chương 3 — Thực nghiệm

| Nhóm | Bằng chứng nên thu |
|---|---|
| Methods/CRUD | POST 201 và ID thực, GET/PUT/PATCH/DELETE 200, GET ID đã xóa 404; query |
| JSON | Mẫu hợp lệ và lỗi 400/415, bảng Item trước/sau |
| Định dạng/nén | Bốn lần đo cùng dataset; body bytes, Content-Encoding, tỷ lệ tiết kiệm |
| Bảo mật HTTP | Probe 401/401/403/200; rate 5×200 rồi 3×429 với cache mới; Stored XSS V2 cùng payload, hai chế độ, dữ liệu trước/sau và các request thực tế |

Ghi môi trường, thời gian, cấu hình dataset/cache, kết quả thực tế và kỳ vọng. Chụp giao diện có Inspector, log CSV, bảng kết quả. Sử dụng lệnh bảo trì khi cần khởi đầu lại, không làm mất bằng chứng chưa xuất.

## Đánh giá

400/429 có thể là kết quả đúng kỳ vọng. Có escape không hoàn tác thao tác đã lưu. HTTP/SQLite/CSP kiểm chứng không đồng nghĩa đã quan sát JS chạy trong browser. Không dùng decoded bytes cho byte nén; không suy rộng benchmark local hay danh tính fixture thành hệ thống tài khoản/RBAC production. Dùng [VERIFICATION.md](VERIFICATION.md) cho kết quả hiện tại; phiên cũ chỉ mang tính lịch sử.
