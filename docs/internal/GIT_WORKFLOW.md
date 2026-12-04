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

Thay tên nhánh theo TV. PR feature → develop, ít nhất một người khác review và test đạt. develop → main khi demo toàn hệ thống đạt. Không force push nhánh chung. Mọi thành viên tuân thủ review. Quy trình này là thỏa thuận nhóm; không xác nhận quyền quản trị hoặc cơ chế bảo vệ nhánh đã được cấu hình.

Commit prefixes: feat, fix, test, docs, refactor, chore. PR ghi task, thay đổi, cách kiểm thử/kết quả thật, ảnh UI nếu có, ảnh hưởng module khác. Bắt đầu mỗi phiên bằng fetch/merge; có conflict thì owner hai bên cùng giải quyết. Không commit .env, .local-secret, db.sqlite3, token, log, venv; luôn commit migrations và requirements đã pin.
