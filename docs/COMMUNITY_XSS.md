# Stored XSS — Bình luận và phiên đăng nhập

Đây là phần thực nghiệm mở rộng, mặc định ẩn khỏi menu. Mục đích là quan sát ảnh hưởng của Stored XSS đối với giao diện, cookie, tính toàn vẹn dữ liệu và phiên đăng nhập trong phạm vi localhost.

## Chuẩn bị

Sau khi cài đặt và chạy migration, tạo hai tài khoản thử nghiệm:

```powershell
python manage.py community_account attacker_demo
python manage.py community_account victim_demo
python manage.py lab community show
```

Mỗi tài khoản cần mật khẩu riêng. Không dùng mật khẩu hoặc dữ liệu cá nhân thật. Mở hai hồ sơ trình duyệt độc lập, đăng nhập lần lượt và vào tab Bình luận. Cookie phiên Django có HttpOnly, Secure và SameSite=Strict; nếu cần giữ phiên sau khi khởi động lại server, cấu hình LAB_SECRET_KEY riêng.

## Quy trình thực nghiệm

Người gửi chọn mẫu trong ô Nội dung và đăng bình luận. Server lưu nội dung vào SQLite, không thực thi mã khi lưu. Người đọc mở bình luận bằng tài khoản còn lại. Nội dung trong trang chính luôn được hiển thị dưới dạng văn bản; chỉ các mẫu được hỗ trợ mới có thể khởi động kịch bản quan sát.

| Mẫu | Nội dung quan sát |
| --- | --- |
| 1. Thao túng giao diện HTTP | Đối chiếu thứ tự Method, trạng thái nút và thông báo giữa hai chế độ escape và thực thi mẫu cố định. |
| 2. Nguy cơ lộ Cookie | So sánh sự hiện diện của cookie thử nghiệm thường và cookie HttpOnly qua HTTP và JavaScript. |
| 3. Tác động đến tính toàn vẹn dữ liệu | So sánh nội dung bản sao của bình luận trước và sau thực nghiệm; bình luận gốc không đổi. |
| 4. Phiên và quyền truy cập | So sánh quyền đọc, sửa và quản trị trước và sau khi phiên thử nghiệm hết hạn. |

### Giao diện và dữ liệu

Mẫu 1 dùng iframe sandbox để đối chiếu DOM. Sau khi có đủ bằng chứng, chương trình áp dụng hiệu ứng cố định vào các nút của trang bình luận. Mở bình luận khác để khôi phục giao diện. Việc quan sát không gửi yêu cầu CRUD từ iframe.

Với mẫu 3, người đọc cần có một bình luận thường. Server tạo bản sao riêng của bình luận để quan sát; chương trình chỉ cập nhật bản sao khi kết quả đối chứng phù hợp. GET trước và sau kiểm tra bản sao và bình luận gốc. Nội dung được hiển thị với nhãn bản ghi thực nghiệm. Không sửa bình luận gốc.

### Cookie và phiên

Mẫu 2 chỉ kiểm tra sự hiện diện của hai cookie thử nghiệm, không đọc hoặc lưu giá trị cookie. Người gửi có thể xem kết quả quan sát do người đọc báo cáo trong tab Kết quả thực nghiệm. Đây không phải bằng chứng về việc đánh cắp phiên đăng nhập.

Mẫu 4 tạo phiên thử nghiệm có thời hạn 3 giây; cookie thử nghiệm có thời hạn 300 giây. Trước khi hết hạn, điểm kiểm tra quyền đọc và sửa trả 200, quyền quản trị trả 403. Sau khi hết hạn, các điểm kiểm tra trả 401 dù cookie vẫn được gửi. Nếu đối chứng thành công, chương trình có thể đăng xuất chính người đọc demo thông thường; không áp dụng cho quản trị viên, không xóa hay khóa tài khoản.

## Kết quả và phòng chống

Tab Kết quả thực nghiệm hiển thị từng lượt quan sát và bằng chứng HTTP/DOM. Nếu không có bằng chứng hợp lệ, trạng thái là chưa xác nhận. Nhật ký trên trang lưu trong phiên làm việc hiện tại; nhật ký HTTP chung có thể xuất CSV.

Tab Phòng chống XSS minh họa Output Escaping, CSP, kiểm tra đầu vào, HttpOnly và kiểm tra CSRF/quyền truy cập. HttpOnly không ngăn script XSS thực thi; kiểm tra đầu vào không thay thế việc escape đầu ra. Kiểm tra quyền và CSRF không ghi dữ liệu.

## Quản lý và kiểm thử

```powershell
python manage.py lab community status
python manage.py lab community hide
python manage.py lab community reset
```

Lệnh reset cần xác nhận và xóa bình luận, bản sao thực nghiệm, kết quả cookie; không xóa tài khoản, phiên, dữ liệu CRUD hay mô hình Stored XSS chính. Các mẫu dữ liệu tương thích vẫn được nhận diện khi đọc.

Xem [kiểm thử ứng dụng](TESTING.md). Kiểm thử trình duyệt thực có thể chạy bằng python scripts/test_community_browser.py khi đã cài Playwright và Chromium. Các phép kiểm thử mô phỏng không thay thế việc quan sát trên trình duyệt thật.
