<!-- Tài liệu kỹ thuật -->
# Phiên kiểm chứng dùng cho báo cáo Nhóm 05

Hợp đồng hiện tại: DELETE thành công trả HTTP 200 và JSON `{"message":"Đã xóa bản ghi thành công.","id":ID thực}`. GET/PUT/PATCH/DELETE ID thiếu trả 404; GET collection rỗng trả 200. Đây là hợp đồng trong mã nguồn, README, API.md và các bộ kiểm thử hiện tại. Những tài liệu kiểm chứng phiên trước có response `detail` được giữ như lịch sử, không dùng thay kết quả hiện tại.

Phiên server báo cáo: `http://127.0.0.1:8133/`, database mới `.verification/isolated-20261212-000849-342530.sqlite3`. Khởi động bằng `scripts/run_isolated_lab.py`. Marker response xác nhận đúng DB trước các lượt thử ghi. Không chạy kịch bản tạo/xóa Item trên db.sqlite3 hoặc research.sqlite3.

- `manage.py check`: không lỗi; `makemigrations --check --dry-run`: không đổi model chưa có migration.
- `manage.py test research`: 24 PASS trên test DB; `node scripts/test_research_ui.cjs`: 39 tình huống PASS.
- Script HTTP chuẩn: 31/31 PASS. Kịch bản bổ sung báo cáo: 44/44 PASS, có raw body, headers, hash và snapshot SQLite trước/sau.
- Browser thật: đầy đủ GET/POST/PUT/PATCH/DELETE và GET sau xóa, query; JSON hợp lệ/sai cú pháp/sai kiểu/thiếu trường/vượt giới hạn; 8 tổ hợp dataset ở hai cấu hình; 14 ca bảo mật PASS. Stored XSS có kết quả thực thi trước=true, sau=false trong iframe cô lập.
- GZip raw: JSON 100 hàng 5893 → 573 B; CSV 3310 → 516 B. Bộ 17 hàng được đo riêng. Các số này là body, không gồm headers/overhead. Browser đọc decoded, Python đọc raw.
- Rate: mỗi chuỗi reader/writer 8 request, 5 lần 200 rồi 3 lần 429. Thêm một reader để chụp Inspector; writer sau 81.403 giây trả 200/request=1. Không đo chính xác điểm hết hạn 60 giây.
- SQLite cuối: integrity_check=ok; Item 2 hợp lệ; fixture XSS pk=1; 136 Event. Script chuẩn cập nhật fixture sau lượt UI, được ghi rõ trong báo cáo.
- SHA-256 db.sqlite3 và research.sqlite3 trước/sau bằng nhau. Không chuyển nhánh, commit hoặc push.

Giới hạn: body rỗng có HEAD HTTP thật và kiểm thử client giả cho 204, chưa có ảnh end-to-end trên UI vì menu không có HEAD/route 204. Không kiểm thử tải, nhiều worker, TLS hoặc HTTP/2/3. PASS áp dụng cho các điều kiện cụ thể đã chạy.

Bộ kết quả tại `../output/report-final-20261211` tính từ thư mục gốc dự án: DOCX/PDF, `evidence/`, `images/`, `code/`. Báo cáo phân biệt rõ nguyên bản tài liệu khóa trước chưa truy xuất được với nguồn thực sự đã đọc.

Kiểm tra bổ sung ảnh JSON hợp lệ: POST cùng body tạo Item 5/201 (1→2), GET 5/200 rồi DELETE 5/200. Bảng năm ca chính vẫn phản ánh lượt đầu tạo Item 2. Bản ghi phụ được xóa bằng API, chỉ Item 2 còn lại. UI xuất 28 dòng kết quả; bộ ảnh có 52 vùng chụp thật trên nền sáng.
