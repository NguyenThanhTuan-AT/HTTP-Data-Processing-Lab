# Git workflow

Repo private đã xác minh: https://github.com/NguyenThanhTuan-AT/HTTP-Data-Processing-Lab . main ổn định, develop tích hợp, feature/backend, feature/frontend, feature/security, feature/monitoring đã được push và có tracking. Commit baseline ban đầu e9908c2; cập nhật tài liệu tiếp theo ở main/develop. Feature branches cập nhật origin/develop trước khi làm.

Sau khi remote có đủ nhánh:

```powershell
git fetch origin
git switch feature/frontend
git merge origin/develop
# sửa file, chạy test, review diff
git add <file-thuoc-task>
git commit -m "feat: implement HTTP inspector"
git push -u origin feature/frontend
```

Thay tên nhánh theo TV. PR feature → develop, ít nhất một người khác review và test đạt. develop → main khi demo toàn hệ thống đạt. Không force push nhánh chung. Admin ngang nhau vẫn tuân thủ review; chưa bật branch protection, không tuyên bố đang được cưỡng chế.

Commit prefixes: feat, fix, test, docs, refactor, chore. PR ghi task, thay đổi, cách kiểm thử/kết quả thật, ảnh UI nếu có, ảnh hưởng module khác. Bắt đầu mỗi phiên bằng fetch/merge; có conflict thì owner hai bên cùng giải quyết. Không commit .env, .local-secret, db.sqlite3, token, log, venv; luôn commit migrations và requirements đã pin.

Tài khoản owner NguyenThanhTuan-AT. Repo xuất hiện trong phiên người dùng với trạng thái public/rỗng; trợ lý đã đổi private theo yêu cầu, readback private/main và push baseline + 6 refs. Quan sát lời mời canhhtungg đang chờ chấp nhận; không coi pending là có quyền. Chưa xác minh/cấp Admin cho đủ 4 người. Cần danh tính, email và mapping TV1–4. Với repo thuộc tài khoản cá nhân, chưa được giả định mọi collaborator có quyền quản trị bằng owner; cần kiểm tra effective permission thực tế. Nếu cần mô hình 4 admin, xem xét repo thuộc organization sau khi nhóm cung cấp đích hợp lệ.
