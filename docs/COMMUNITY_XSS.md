# Stored XSS — ứng dụng bình luận

## Luồng hiện tại

1. Đăng nhập ở tab Phiên đăng nhập; mở Bình luận. Chọn mẫu JavaScript kiểm thử DOM cố định hoặc nhập văn bản. POST lưu nguồn nguyên văn vào `CommunityComment` trong SQLite; không thực thi lúc lưu.
2. Trong browser profile độc lập, mở Bình luận và bấm dòng đã lưu. GET chi tiết, kiểm tra phiên và quyền; nội dung chính luôn được hiển thị an toàn bằng textContent/textarea.value. Nếu nguồn khớp đúng mẫu cố định, frontend tự động GET `/api/research/xss/render/community/<id>/?mode=...&run=...` và quan sát bằng một iframe sandbox (không cùng origin, CSP hash, không mạng). Hai chế độ được chạy tuần tự, không có hai khung hiển thị hoặc nút thực thi riêng.
3. Tab Kết quả thực nghiệm hiển thị thời gian, ID, danh tính người xem, sự kiện và kết quả từ iframe hoặc HTTP. Nếu không có sự kiện hợp lệ trong thời gian chờ, ghi chưa xác nhận. Đọc lại nguồn qua GET; việc thay đổi DOM không thay đổi dữ liệu SQLite. Việc sửa/xóa bình luận phải đi qua chức năng CRUD được backend cấp quyền, không do iframe điều khiển.
4. Tab Phòng chống XSS có đối chiếu Output Escaping, CSP, Input Validation, HttpOnly và các kiểm tra cookie/phiên tổng hợp riêng. Các cookie không xác thực có đường dẫn hẹp, không ghi giá trị hoặc token. Phiên tổng hợp không cấp quyền trên dữ liệu ứng dụng. Kết quả HTTP riêng với bằng chứng browser. HttpOnly không ngăn chạy XSS; Input Validation không thay thế escaping.
5. Nhật ký sự kiện trong tab là bộ nhớ của trang hiện tại; xóa kết quả chỉ xóa bảng hiển thị. Nhật ký HTTP chung và CSV vẫn hoạt động. `python manage.py lab community reset --yes` xóa bình luận và đặt lại ID; không tác động tài khoản, phiên hoặc dữ liệu khác.

## Tương thích dữ liệu cũ

`XssPayload`, `XssItem` và API cũ được giữ để không mất dữ liệu hay hồi quy; chúng không còn xuất hiện trong giao diện bình luận hoặc tạo kết quả tự động. `python manage.py lab xss reset` chỉ reset nhóm dữ liệu cũ. Không chạy JavaScript tùy ý và không đưa cookie/session xác thực vào sandbox.

## Kiểm thử

`python manage.py test research`, `node scripts/test_research_ui.cjs`, `node scripts/test_security_ui.cjs` (gồm kiểm tra tương thích cũ), `node scripts/test_community_ui.cjs`, `node scripts/test_observations_ui.cjs`. Kiểm thử trình duyệt thực tùy chọn: `python scripts/test_xss_browser.py` và `python scripts/test_community_browser.py` (Playwright + Chromium, DB cô lập). Mock không chứng minh hành vi thật của trình duyệt.

## Quy trình quan sát bổ sung

### Hai tình huống ảnh hưởng đối với người đọc (mẫu đánh giá cũ)

Chọn mẫu mới trong ô Nội dung, gửi nguyên văn rồi đọc bằng hồ sơ trình duyệt độc lập. Bản xem thử dùng dữ liệu đánh giá bàn phím minh họa (không phải thông tin sản phẩm thật): nội dung tích cực, điểm 4/5 và 12 lượt hữu ích.

| Mẫu | Đối chứng escape | Khi trình duyệt thực thi mẫu cố định |
|---|---|---|
| JavaScript và DOM (phiên bản cũ v2) | Đánh giá đầy đủ, không có thông báo, nút phản hồi chưa bị vô hiệu hóa | Tiêu đề và nội dung bị thay thế, thông báo thử nghiệm xuất hiện, nút phản hồi bị khóa; điểm và lượt hữu ích giữ nguyên |
| Tính toàn vẹn (phiên bản cũ v2) | Nội dung tích cực, 4/5, 12 lượt hữu ích | Nội dung tiêu cực, 1/5, 99 lượt hữu ích; nút và thông báo không đổi |

Bằng chứng được đọc từ DOM thật trong sandbox, gồm điểm, lượt hữu ích, trạng thái thông báo, nội dung và nút. Bảng ba cột Thành phần – Trước (Output Escaping) – Sau (mẫu thực thi) dựa trên hai lần quan sát, chỉ tô màu trường thực sự thay đổi khi cả hai bằng chứng tồn tại; không suy diễn từ việc nhận diện mẫu. Dữ liệu nguồn trong SQLite được đọc lại qua GET; các giá trị đánh giá chỉ thuộc giao diện minh họa, không phải dữ liệu nghiệp vụ được cập nhật ở server. Nút phản hồi là thành phần minh họa không gửi request. Mẫu DOM cũ vẫn được nhận diện theo phiên bản, không cần sửa hay xóa bản ghi đã có.

- Người gửi chọn một trong bốn mẫu từ ô Nội dung, giữ nguyên mã và POST. Bình luận dạng thường hoặc mã đã sửa vẫn được lưu như văn bản an toàn, không thực thi.
- Người xem sử dụng một hồ sơ trình duyệt khác, đăng nhập, mở danh sách và nhấn dòng bình luận. Khi chuyển về cửa sổ bình luận, danh sách được cập nhật và lần chọn trong lúc tải sẽ được xử lý sau khi tải xong.
- Mẫu DOM và tính toàn vẹn chỉ thực thi mã cố định trong iframe sandbox; kết quả trình duyệt và đối chứng được ghi riêng. Nếu không có sự kiện xác nhận, kết quả là chưa xác nhận chứ không phải PASS.
- Nút **Kiểm tra quyền và CSRF (không ghi dữ liệu)** sử dụng cùng chính sách kiểm tra quyền với CRUD, nhưng endpoint chỉ trả quyết định quyền. Đối chứng thiếu CSRF token trả 403; GET trước/sau xác nhận bình luận không bị sửa. Muốn sửa hoặc xóa thật phải dùng PUT/PATCH/DELETE hợp lệ.
- Trong tab Phòng chống XSS, **Quan sát phiên hết hạn (3 giây)** tạo phiên tổng hợp ngắn hạn ở server. Cookie thử nghiệm vẫn có thời hạn 300 giây, nên HTTP 401 sau khi cache hết hạn chứng minh Cookie còn tồn tại không đồng nghĩa với phiên server hợp lệ.
- Tab Kết quả thực nghiệm phân biệt PASS, FAIL, chưa xác nhận; bằng chứng chi tiết được mở từ từng dòng. Kết quả quan sát lưu trong lượt làm việc hiện tại, không phải lịch sử bền vững.

## Mẫu 1 mới — Thao túng giao diện HTTP

Chọn mẫu **1. Thao túng giao diện HTTP** và gửi nguyên văn bằng Người dùng 01. Người dùng 02 mở dòng bình luận để tự động chạy đối chứng escape và mẫu cố định trong iframe. Bản sao giao diện có Method và Endpoint; các nút chỉ minh họa, không gửi request. Bản thực thi đổi thứ tự Method thành DELETE, POST, GET, ẩn PUT/PATCH, đổi màu thông báo và khóa nút gửi. Bảng đối chiếu dùng thứ tự Method thực tế còn hiển thị, thông báo, màu nền và trạng thái disabled. GET đọc lại nguồn xác nhận không sửa dữ liệu. Bình luận mẫu cũ vẫn quan sát theo phiên bản trước. Mẫu 2 chưa nâng cấp cơ chế.

## Mẫu 4 — Phiên và quyền truy cập

Người dùng 01 gửi mẫu 4, Người dùng 02 mở bình luận. Điều phối tin cậy tạo phiên riêng có thời hạn 3 giây, Cookie thử nghiệm có tuổi thọ 300 giây. Trước hết hạn: `GET session/read/` và `GET session/edit/` trả 200 (kiểm tra quyền đọc/sửa, không ghi dữ liệu); `GET session/moderator/` trả 403. Sau hết hạn tự nhiên, server xác nhận Cookie còn được gửi nhưng phiên không hợp lệ, cả ba điểm kiểm tra trả 401. Hai lần đọc hồ sơ Django xác nhận danh tính đăng nhập không đổi; không hủy hay khóa tài khoản thật. Bảng trước/sau, trình tự HTTP, bằng chứng và JSON mở rộng được lấy từ phản hồi thực tế. Dọn phiên thử nghiệm sau đối chứng. Các bình luận chứa mẫu tham chiếu cũ được nhận diện và chạy kịch bản nâng cấp; không thực thi mã bình luận.

## Mẫu 3 — Tác động đến tính toàn vẹn dữ liệu

Migration `0006_integrity_copy` mở rộng bảng riêng `research_integritycomment`. Người dùng 02 đăng bình luận thường; Người dùng 01 chọn mẫu 3, có thể sửa chuỗi văn bản JSON trong `comment.textContent` (tối đa 120 ký tự UTF-16, không nhận HTML hoặc JavaScript tùy ý), gửi rồi Người dùng 02 mở mẫu đó. Server tự sao chép bình luận thường gần nhất của chính người đọc vào lượt kiểm thử riêng. Đối chứng DOM dùng nội dung trung tính trong sandbox, còn GET trước/sau đọc đúng bản sao SQLite. Khi đủ bằng chứng DOM và dữ liệu GET khớp, trình điều phối tin cậy PATCH bản sao đúng lượt, không nhận tham số từ iframe; GET xác nhận bản sao đổi và bình luận gốc không đổi. Dòng nguồn trong danh sách hiển thị giá trị đọc từ bản sao, có nhãn “Bản ghi thực nghiệm · gốc giữ nguyên”. Bỏ chọn, mở bình luận khác hoặc tải lại trang sẽ khôi phục hiển thị dữ liệu gốc. Không cần nút chuẩn bị riêng. Mẫu đánh giá cũ vẫn được nhận diện. Không có bình luận thường, mẫu cùng tác giả, hoặc bản ghi thay đổi giữa kỳ thì không ghi. Không sửa bình luận thật.


### Mẫu 2 — Nguy cơ lộ Cookie (hai phiên trình duyệt)
1. Người dùng 01 đăng mẫu Cookie từ danh sách mẫu trong tab Bình luận.
2. Người dùng 02 ở trình duyệt độc lập mở bình luận đó. Trang quan sát tin cậy POST hai Cookie giả, GET kiểm tra HTTP và dùng JavaScript kiểm tra sự hiện diện của hai tên Cookie. Sau đó DELETE dọn Cookie giả.
3. Bảng kết quả và cảnh báo phân biệt Cookie thường với HttpOnly. Không lấy hoặc truyền giá trị Cookie; không thực thi mã tùy ý từ bình luận.
4. Người dùng 01 vào Kết quả thực nghiệm và tải lại nhật ký Cookie. SQLite giữ kết quả Có/Không mới nhất cho từng cặp mẫu/người đọc. Chỉ người đăng mẫu thấy kết quả của mẫu mình.
5. Nhật ký là báo cáo của trình duyệt, không phải bằng chứng độc lập về việc đánh cắp Cookie hay phiên đăng nhập. Phiên thật không thay đổi.

Mẫu 1: sau khi đối chứng sandbox thành công, trình điều phối áp dụng hiệu ứng cố định trực tiếp lên các nút bình luận hiện có (DELETE, POST, ẩn PUT/PATCH, đổi màu, khóa ghi). Iframe chỉ thu bằng chứng và không hiển thị. Bỏ chọn hoặc mở bình luận khác khôi phục giao diện. Không thực thi mã lưu trữ trong tài liệu chính.

Mẫu 4: sau khi đối chứng phiên riêng hết hạn đạt PASS, trình điều phối tin cậy POST logout/ của chính người đọc demo member (khác người đăng, không áp dụng quản trị viên), rồi GET session/ xác nhận Guest và chuyển về Phiên đăng nhập. Không khóa hay xóa tài khoản, không thực thi script lưu trữ trên trang chính.

Giao diện rút gọn: danh sách bình luận hiển thị tên mẫu thay vì toàn bộ mã; bấm dòng để đọc nguyên văn. Hướng dẫn mẫu có thể mở rộng khi cần. Nhật ký cục bộ nhóm theo lượt mở bình luận, giữ từng sự kiện và ảnh chụp HTTP Inspector trong chi tiết. Khi đổi cửa sổ, kiểm tra phiên nền không khóa nút hoặc cập nhật Inspector. Tải lại danh sách để lấy bình luận mới.
