# Git workflow

Đích: repo private HTTP-Data-Processing-Lab; main ổn định, develop tích hợp, feature/backend, feature/frontend, feature/security, feature/monitoring. Hiện remote chưa được tạo/xác minh. Không ghi URL dự đoán thành kết quả.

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

Tạo repo và mời thành viên: tài khoản đang kết nối NguyenThanhTuan-AT; cần đăng nhập browser để tạo repo vì connector không có thao tác tạo repository. Sau tạo phải readback private/default branch/6 refs. Cấp Admin cho cả 4 theo yêu cầu, nhưng chỉ sau khi danh tính đã rõ.
