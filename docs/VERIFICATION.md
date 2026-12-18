# Kiểm chứng phiên bản 18/12/2026

Kiểm thử ngày 18/12/2026, Windows, Python môi trường .venv, Django/DRF/SQLite. Mọi thao tác ghi trong kiểm thử chạy trên test DB hoặc DB riêng do launcher tạo, không trên research.sqlite3 đang sử dụng.

| Kiểm tra | Kết quả |
|---|---:|
| Django system check | Không lỗi |
| makemigrations --check --dry-run | Không có migration thiếu |
| Django tests | 36/36 |
| JavaScript frontend | 59/59 |
| JavaScript security UI | 28/28 |
| HTTP thật trên SQLite cô lập | 46/46 |

Tổng 123 ca tự động backend/frontend và 46 ca HTTP riêng; các bộ có thể kiểm tra trùng chức năng, không coi là số lỗi độc lập. Kiểm tra cú pháp cả hai tệp JS đạt.

## Nội dung đã xác minh

- CRUD POST/GET/PUT/PATCH/query/DELETE200, ID không tồn tại 404; lỗi JSON 400 và media type 415 không đổi Item.
- JSON/CSV đồng nhất dữ liệu, raw bytes và giải nén khớp. Dataset mặc định 100 hàng: JSON 5893 byte → GZip 573 byte, CSV 3310 → 516 byte. Số liệu của lượt đo này, không suy rộng benchmark.
- Probe 401/401/403/200; rate năm lần 200, ba lần 429 trong cache mới.
- Fixture XSS cũ: lưu SQLite và HTML/CSP. V2: lưu/list source, render hai chế độ, từ chối source không hợp lệ; HTML escape, CSP sandbox và không thay đổi XssItem chỉ vì request render. API dữ liệu V2: POST cộng dồn, PUT/PATCH, GET theo ID, xóa nhóm/xóa hết, reset ba mẫu và giữ payload, không tác động CRUD.
- Lệnh bảo trì: logs all/ngưỡng thời gian, bảo toàn các bảng khác; crud clear/reset/id, xác nhận hủy và các đối số sai.
- JS kiểm tra request scope, raw response/precision, tỷ lệ thanh kéo, giữ nguyên request/response khi resize, tab và rate isolation, XSS source window/origin/timeout, snapshot.

## Bằng chứng chạy HTTP

Database cô lập: `isolated-20261218-175745-700280.sqlite3`; CSV: `.verification/release-check-http.csv`. Cả hai tệp chỉ lưu local, không commit. Server cô lập đã dừng. Script `scripts/run_experiments.py` chứa các ca kiểm chứng tái lập.

## Giới hạn

Kiểm chứng HTTP không thực thi JavaScript. Kiểm tra JS sử dụng DOM/fetch mô phỏng; chưa xác nhận đầy đủ giao diện, thao tác kéo và iframe Stored XSS V2 trên trình duyệt thật trong lượt này do kết nối localhost từ trình duyệt kiểm thử không thành công trước đó. Không tuyên bố kiểm thử production, tải lớn, thiết bị di động vật lý hoặc mọi loại XSS. Nên chạy bổ sung bằng trình duyệt với DB cô lập trước khi thuyết trình.

Xem [lịch sử kiểm chứng](README.md) để phân biệt bản cũ với hiện tại.
