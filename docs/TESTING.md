# Kiểm thử ứng dụng

Yêu cầu: Python 3.12, Node.js và môi trường đã cài requirements.txt.

## Kiểm thử tự động

Tại thư mục dự án:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --noinput
node --check research/static/research.js
node --check research/static/security.js
node scripts/test_research_ui.cjs
node scripts/test_security_ui.cjs
node --check research/static/community.js
node --check research/static/observations.js
node scripts/test_community_ui.cjs
node scripts/test_observations_ui.cjs
```

Bộ test kiểm tra API, SQLite, validation, đo byte, phạm vi request, logic Inspector, bảo mật và lệnh bảo trì. Test Django dùng database kiểm thử; JavaScript dùng môi trường DOM/fetch mô phỏng. Test Django bổ sung thực thi script HTML thật do backend sinh ra với DOM tối giản qua Node.js (không thay thế trình duyệt/CSP).

## Thực nghiệm HTTP cô lập

Mở terminal:

```powershell
python scripts/run_isolated_lab.py --port 8016
```

Launcher tạo database riêng trong `.verification` và in tên file. Mở terminal khác, thay tên file đúng như được in:

```powershell
python scripts/run_experiments.py --port 8016 --isolated-db .verification/isolated-YYYYMMDD-HHMMSS-xxxxxx.sqlite3 --output .verification/results.csv
```

Script kiểm tra marker database trước khi gửi yêu cầu. Không dùng database đang sử dụng. File CSV chứa status kỳ vọng/thực tế, kết quả đối chiếu, thời gian và số byte.

## Kiểm thử trên trình duyệt

Mở http://127.0.0.1:8016/ khi server cô lập đang chạy:

- Thực hiện CRUD và kiểm tra lại dữ liệu.
- Gửi các mẫu JSON đúng/sai.
- Đo bốn tổ hợp định dạng và nén.
- Chạy các ca xác thực và giới hạn yêu cầu.
- DOM: đổi text chỉ ở chế độ không escape, cookie không yêu cầu, không gọi API dữ liệu. COOKIE: Guest không có phiên; User/Admin bật/tắt HttpOnly; không gọi API dữ liệu. HTTP: không kiểm tra cookie, đối chiếu status và SQLite trước/sau. CUSTOM: kết hợp các loại hành vi. Kiểm tra Guest ghi 401, User DELETE 403, Admin DELETE 200; yêu cầu bị từ chối không thay đổi dữ liệu.
- Kiểm tra thanh kéo Inspector và chức năng xuất CSV.

Các phép kiểm thử HTTP và JavaScript mô phỏng không thay thế việc quan sát script thực thi trên trình duyệt. Dừng server cô lập bằng Ctrl+C sau khi kiểm thử.
