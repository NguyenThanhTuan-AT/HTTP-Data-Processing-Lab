(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('register-form');
    const alertBox = document.getElementById('register-alert');
    const submitBtn = document.getElementById('register-submit');
    const statusBadge = document.getElementById('reg-status-badge');
    const durationEl = document.getElementById('reg-duration');
    const responseBox = document.getElementById('reg-response-body');

    form.addEventListener('submit', async function (event) {
      event.preventDefault();
      HttpLab.showAlert(alertBox, 'info', '');
      submitBtn.disabled = true;

      const payload = {
        username: document.getElementById('reg-username').value.trim(),
        email: document.getElementById('reg-email').value.trim(),
        fullname: document.getElementById('reg-fullname').value.trim(),
        password: document.getElementById('reg-password').value,
      };

      try {
        const res = await HttpLab.apiRequest('/api/user/', {
          method: 'POST',
          auth: false,
          body: payload,
        });

        statusBadge.className = HttpLab.getStatusBadgeClass(res.status);
        statusBadge.textContent = res.status + ' ' + res.statusText;
        durationEl.textContent = 'Thời gian: ' + res.durationMs + ' ms';
        responseBox.textContent = res.data ? JSON.stringify(res.data, null, 2) : (res.rawText || '(Trống)');

        if (res.status === 201) {
          HttpLab.showAlert(
            alertBox,
            'success',
            'Đăng ký thành công tài khoản "' + (res.data && res.data.username ? res.data.username : payload.username) + '". Bạn có thể chuyển sang trang Đăng nhập.'
          );
          document.getElementById('reg-password').value = '';
        } else {
          HttpLab.showAlert(alertBox, 'danger', HttpLab.formatApiError(res.status, res.data));
        }
      } catch (err) {
        HttpLab.showAlert(alertBox, 'danger', 'Lỗi kết nối khi gửi yêu cầu đăng ký: ' + err.message);
      } finally {
        submitBtn.disabled = false;
      }
    });
  });
})();
