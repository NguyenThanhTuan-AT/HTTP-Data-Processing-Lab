<!-- Tài liệu kỹ thuật -->
# Kiểm chứng hợp đồng DELETE 200

> Đây là nhật ký phiên trước, dùng khóa `detail` trong response DELETE. Hợp đồng hiện tại dùng `message` và `id`; xem [phiên kiểm chứng báo cáo mới](REPORT_FINAL_VERIFICATION_20261212.md) và [API.md](API.md). Giữ số đo bên dưới như bằng chứng lịch sử, không dùng thay phiên cuối.

## Thay đổi hiện tại

DELETE thành công trả 200 JSON {"detail":"Đã xóa bản ghi.","id":ID thực}. GET/PUT/PATCH/DELETE ID không tồn tại trả 404 JSON; GET collection rỗng trả 200. PUT/PATCH/DELETE collection và POST detail trả 405 với Allow theo route. Fixture XSS tạo 201/cập nhật 200, render mode sai 400 và method sai 405 + Allow GET. Các API còn lại giữ 200/400/401/403/404/405/409/415/429 theo hợp đồng API.md.

Frontend bỏ thông báo thành công/lỗi nghiệp vụ dưới form và dòng dự đoán request sau. Response Body hiển thị body backend thật; pretty JSON chỉ đổi whitespace, không đổi số lớn/token. Response không bị redaction; chỉ request che một số trường. Chỉ dùng dữ liệu giả. Giữ lỗi kết nối/client, cảnh báo an toàn và chú thích helper Headers không gọi API đích. Đối chiếu Item và bảng đo thực nghiệm vẫn được giữ.

## Kiểm chứng mới

- 24 test Django trên DB test cô lập; 39 tình huống JavaScript. Các test đã cập nhật DELETE JSON200, thiếu ID404, empty list200 và collection405; không dùng 204 thay404.
- 31/31 HTTP thật đạt tại 8016, DB .verification/isolated-20261211-173829-447062.sqlite3. CSV: .verification/delete200-http.csv. Script xác minh DELETE200 và body ID thực, SQLite trước/sau lỗi, JSON/CSV/GZip raw bytes, probe/rate/XSS HTTP/storage/CSP.
- Browser thật trên cùng DB cô lập: GET list rỗng200; POST tạo #2/201; GET #2/200; PUT200; PATCH200; DELETE #2/200 với nguyên văn {"detail":"Đã xóa bản ghi.","id":2}; ô request-status trống cho tất cả response nghiệp vụ. Sau đó GET/PUT/PATCH/DELETE #2 đều404; GET collection rỗng200; malformed body400. Monitoring có DELETE200, bốn lỗi404 và dữ liệu thực.
- Screenshot Inspector xác minh không có banner xóa, thông báo chỉ trong JSON backend. Không chạy CRUD trên research.sqlite3.

Bằng chứng UI sáng/tối, desktop/mobile và XSS trước đợt đổi status giữ riêng tại VERIFICATION_PRE_DELETE200.md; không tuyên bố chạy lại toàn bộ ma trận responsive trong lượt này. GZip mới vẫn kiểm tra raw 573/5893 JSON và516/3310 CSV. Chưa kiểm tra mobile vật lý/tải lớn. Không commit/push, không đổi nhánh, không tác động archive/Backup hoặc DB cũ.

Bản sử dụng đã khởi động ở http://127.0.0.1:8001/, trang chủ/JS mới trả 200. SHA-256 research.sqlite3 sau kiểm tra vẫn 723b581e1c9d15d9cd71f798441c577c30d84922de056eadbb1ba5192317c066. Bằng chứng SQLite: .verification/delete200-sqlite.json; server cô lập đã dừng. Các phép thử ghi chỉ chạy trên DB cô lập.
