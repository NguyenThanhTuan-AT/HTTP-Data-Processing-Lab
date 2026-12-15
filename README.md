# HTTP Data Processing Lab

Ứng dụng xử lý dữ liệu trong HTTP bằng Django/DRF/SQLite, chỉ localhost và dữ liệu giả. Bản local hiện tại trên `refactor/http-research`, tiếp tục các thay đổi chưa commit. Không có tài khoản thật hay đăng nhập sản phẩm.

## Chạy trên Windows

Tại thư mục dự án:

```powershell
..\.venv\Scripts\python.exe -X utf8 manage.py check
..\.venv\Scripts\python.exe -X utf8 manage.py migrate --noinput
..\.venv\Scripts\python.exe -u -X utf8 manage.py runserver 127.0.0.1:8001 --noreload
```

Mở http://127.0.0.1:8001/. Cổng bận: chọn cổng khác và giữ 127.0.0.1, không kill process lạ. Dừng đúng terminal server bằng Ctrl+C. Sau cập nhật mã với --noreload cần khởi động lại server; tải lại browser bằng Ctrl+Shift+R sau khi xuất kết quả phiên cần giữ. Môi trường Python đang dùng ở thư mục cha; máy mới có thể tạo .venv trong repo và cài requirements.txt rồi dùng interpreter tương ứng.

Database sử dụng là **research.sqlite3**, tách khỏi db.sqlite3 cũ. Không migrate DB cũ. Thông tin archive/backup chỉ nằm ở tài liệu vận hành bên dưới, không đưa vào UI người thực hành.

## Giao diện và đúng bốn nội dung nghiên cứu

Các ô Headers, Request body và Body gửi nguyên văn có thể kéo đổi kích thước: dưới 80 px hiển thị JSON gọn một dòng, từ 80 px hiển thị JSON thụt dòng. Chỉ thay khoảng trắng ngoài chuỗi; giữ nguyên số lớn, ký tự escape và JSON sai cú pháp. Khi đang gõ, nội dung được định dạng lại lúc rời ô hoặc kéo kích thước. Response body và Request đã gửi cũng có tay kéo; bỏ tích “Định dạng JSON dễ đọc” luôn giữ response nguyên văn dù kích thước ô thay đổi. Ô Tên dữ liệu giới hạn bề rộng để nhãn Số bản ghi không bị ép xuống dòng trên desktop.

Sidebar: Tổng quan; Ứng dụng xử lý dữ liệu; nhóm Thực nghiệm gồm Kiểm tra dữ liệu JSON, Định dạng và nén dữ liệu, Bảo mật HTTP; liên kết Kết quả và nhật ký và Cách sử dụng.

| Nội dung | Thao tác |
|---|---|
| Methods/CRUD và query | Nằm ngay trong **Ứng dụng xử lý dữ liệu**, một form duy nhất, không còn trang Methods riêng |
| Kiểm tra dữ liệu JSON | Raw body chỉnh được, mẫu hợp lệ/sai cú pháp/sai kiểu/thiếu trường; đối chiếu Item trước/sau |
| Định dạng và nén dữ liệu | Cùng dataset JSON/CSV × Không nén/GZip; 1–500 hàng, số byte/tỷ lệ thật |
| Bảo mật HTTP | Ba tab độc lập: xác thực/phân quyền, giới hạn yêu cầu, Stored XSS trong sandbox |

Mã TN chỉ còn trong ID nội bộ/bằng chứng kỹ thuật hoặc báo cáo, không hiển thị thành tên menu, tiêu đề hoặc nhóm CSV của UI. Không khôi phục module cũ.

POST `/api/research/items/` với `{"name":"Mẫu HTTP","quantity":2}` trả 201 và ID thật. GET `/api/research/items/ID/`, PUT đủ name/quantity, PATCH `{"quantity":7}`, DELETE cùng ID trả 200 với JSON {"message":"Đã xóa bản ghi thành công.","id":ID}. ID không tồn tại trả 404; GET danh sách rỗng vẫn 200. Query mẫu: `/api/research/items/?q=HTTP&min_quantity=2`. Name 1–80 ký tự, quantity nguyên 0–1000, tối đa 200 Item giả. Không sửa/xóa Item không thuộc lượt thực hành của mình.

Đổi Method nạp mẫu endpoint/headers/body của Method mới; Đặt lại giữ Method đang chọn. ID tự điền chỉ là gợi ý từ response, luôn đối chiếu ID của mình. GET/DELETE khóa body. Đặt lại mọi form chỉ khôi phục đầu vào, không gửi request hoặc xóa DB/log/lịch sử kết quả. Đầu vào request đang chạy được chụp lúc bấm gửi để reset không thay đổi lượt đang chạy.

## Request thật, phạm vi và Inspector

Cho gửi mọi root-relative path an toàn trong `/api/research/`, kể cả chưa tồn tại: `/api/research/not-found/` trả 404 routing HTML thật, ID thiếu trả 404 JSON, method không hỗ trợ trả 405. Ngoài namespace (`/api/hhhh/i`), URL tuyệt đối, //host, backslash, encoded pathname, traversal, admin hoặc đường dẫn vượt phạm vi sau chuẩn hóa bị chặn trước fetch. Query vẫn được URL-encode bình thường. Không proxy tới ngoài máy; fetch không theo redirect.

Headers JSON và raw body có cảnh báo nhưng vẫn gửi khi cố ý thử lỗi. Headers không chuyển được thành HTTP headers gửi nguyên văn tới `/api/research/headers/validate/` để server trả lỗi thật, **API đích chưa chạy**. Khi Headers hợp lệ, body được gửi trực tiếp nguyên văn tới API: parsing/validation có thể 400, media type sai 415. Client chặn/lỗi mạng không có HTTP status; Inspector xóa response cũ để không nhầm lượt.

Request đã gửi ghi headers do Lab cấu hình và body; Host/Cookie/Content-Length/Accept-Encoding và các header browser tự quản không quan sát đầy đủ. Response đã nhận dùng textContent, không thực thi HTML. Body là nội dung backend trả về; JSON dễ đọc chỉ đổi whitespace, giữ nguyên token/số lớn, bỏ tích để xem nguyên văn. Không có khung frontend tự báo thành công/lỗi nghiệp vụ hoặc dự đoán request sau. Chỉ request được che một số trường nhạy cảm; response không bị sửa/che. Chỉ dùng dữ liệu giả.

Latency browser gồm đọc body; server ms kết thúc trước ghi Event. Browser bytes là decoded. Dataset có X-Lab-Encoded-Bytes/Content-Length là entity body, X-Lab-Uncompressed-Bytes là trước nén; tiết kiệm `(1 − encoded/decoded) × 100%`. Không gồm HTTP headers/TCP/TLS, không kết luận benchmark tổng quát từ một lượt local.

## Bảo mật và nhật ký

lab-reader/lab-writer là danh tính giả công khai. Probe: thiếu/sai 401, reader thiếu quyền 403, writer 200. Rate 5 trong cửa sổ cache 60 giây/danh tính, tối đa 8 request tuần tự mỗi lần UI; chạy lại sớm có thể 429 sớm. Cache chỉ trong tiến trình.

Mục Bảo mật HTTP có ba tab độc lập. Xác thực cho gửi một Authorization tùy chọn hoặc chạy bốn ca fixture; Giới hạn yêu cầu cho gửi một hoặc 1–8 request tuần tự; Stored XSS tách lưu dữ liệu và tải hai iframe thành hai thao tác. Chuyển tab/Đặt lại không gửi request, không xóa cache/SQLite/log hoặc kết quả. Mỗi tab giữ kết quả và response đã nhận trong phiên; nút Xem đưa response tương ứng về Inspector mà không gửi lại. Bảng rate chỉ ghi kết quả quan sát, không gán PASS/FAIL theo ngân sách giả định; cột passed trong CSV để trống cho các lượt rate. Hướng dẫn mới: [Ba tab bảo mật](docs/BAO_MAT_BA_TAB_20261213.md).

Stored XSS chỉ lưu fixture script cố định vào SQLite, đọc lại ở hai iframe; lời nhắn tự nhập luôn escape. Sandbox allow-scripts không allow-same-origin, CSP chặn mạng/form. PASS cần message từ đúng hai iframe: trước true/sau false. Không nhận HTML/script tùy ý.

Kết quả và nhật ký tái dùng phần có sẵn, giữ 500 Event, UI 30 dòng, bao gồm 404 routing. Chỉ metadata, không query/headers/body/credentials; đọc log không tự ghi Event. Request bị LocalOnly chặn trước lớp đo không có Event. JSON lỗi không đổi Item nhưng Event vẫn tăng; thao tác đồng thời làm giảm độ tin cậy đối chiếu.

Xuất kết quả CSV tải các kết quả JSON/nén/bảo mật trong phiên; CRUD thủ công dùng ảnh/log hoặc script cô lập, không tự tích lũy vào CSV kết quả UI. Tải log CSV lấy snapshot Event. Reload mất kết quả phiên, không mất Item. Bảng nén giữ 20 lượt gần nhất; CSV phiên giữ các lượt đã tích lũy.

## Kiểm chứng trên database cô lập

```powershell
..\.venv\Scripts\python.exe -X utf8 manage.py test --noinput
..\.venv\Scripts\python.exe -X utf8 manage.py makemigrations --check --dry-run
node --check research/static/research.js
node scripts/test_research_ui.cjs
node --check research/static/security.js
node scripts/test_security_ui.cjs
..\.venv\Scripts\python.exe -u -X utf8 scripts/run_isolated_lab.py --port 8016
```

Launcher tạo database **mới** dưới .verification và in đường dẫn. Mở http://127.0.0.1:8016/ cho UI/XSS. Chỉ tiến trình cô lập có marker database và route redirect cố định phục vụ kiểm chứng; không có route redirect đó trong bản sử dụng.

Ở terminal khác, thay đúng tên DB vừa được in:

```powershell
..\.venv\Scripts\python.exe -X utf8 scripts/run_experiments.py --port 8016 --isolated-db .verification/isolated-YYYYMMDD-HHMMSS-xxxxxx.sqlite3 --output .verification/my-run.csv
```

Script từ chối chạy nếu DB không nằm trong .verification, không có tên isolated-* hoặc marker server không khớp. Script tạo/xóa Item giả, cập nhật fixture và tiêu thụ rate; chỉ chạy trên server cô lập. Không chạy bộ thực nghiệm này trên DB đang sử dụng. Đổi output để giữ từng lượt. Thêm --dataset-count 17 --dataset-name "Tùy chỉnh" --dataset-quantity 9 để đổi dataset. Kiểm chứng XSS thực thi cần browser, không thể kết luận từ Python.

[API](docs/API.md) · [Hướng dẫn thực hành](docs/HUONG_DAN_THUC_HANH_20261211.md) · [Biên bản kiểm chứng mới](docs/VERIFICATION.md) · [Hướng dẫn báo cáo](docs/REPORT_GUIDE.md).

## Bản cũ và dữ liệu riêng

Bản cũ đầy đủ ở nhánh archive và thư mục Backup độc lập. Database cũ, .local-secret, ignored/untracked còn riêng trên máy và đã được sao lưu; không đưa lên GitHub. Không đổi nhánh trong working tree có thay đổi nghiên cứu chưa lưu. Dùng bản backup độc lập để chạy/phát triển bản cũ, backup database trước khi nâng cấp và không cho hai server dùng chung DB. Môi trường Python ở thư mục cha được dùng chung, không nằm trong bản sao repo.


### Tỷ lệ bố cục khi đổi kích thước tab

Vùng làm việc rộng 100% phần nội dung, tối đa 1200 px. Trừ khoảng cách giữa các ô rồi chia theo tỷ lệ: dataset Số bản ghi/Tên dữ liệu/Quantity = 30/40/30; Headers/Request body = 50/50; danh tính/số request bảo mật = 70/30; hàng request Method/Endpoint/Gửi/Đặt lại = 14/54/18/14 (có chiều rộng tối thiểu cho nút). Khi phần nội dung còn tối đa 640 px chuyển sang hai cột; tối đa 420 px chuyển một cột. Các mốc tính theo phần nội dung sau menu, không theo toàn màn hình. Chiều cao ô dựa vào nội dung và thao tác kéo, chữ giữ cỡ đọc được. Chiều rộng ô JSON đã kéo thủ công được lưu theo phần trăm của ô cha để tiếp tục co giãn cùng tab.
