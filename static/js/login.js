(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('login-form');
    const loginAlert = document.getElementById('login-alert');
    const tokenAlert = document.getElementById('token-alert');
    const submitBtn = document.getElementById('login-submit');
    const refreshBtn = document.getElementById('refresh-token-btn');
    const clearBtn = document.getElementById('clear-token-btn');
    const accessState = document.getElementById('token-access-state');
    const accessExp = document.getElementById('token-access-exp');
    const refreshState = document.getElementById('token-refresh-state');
    const responseBox = document.getElementById('login-response-box');

    function renderTokenStatus() {
      const tokens = HttpLab.getTokens();
      if (tokens.access) {
        accessState.textContent = 'Đã lưu cục bộ (độ dài ' + tokens.access.length + ' ký tự, đã che giá trị)';
        const expDate = HttpLab.decodeJwtExpiry(tokens.access);
        accessExp.textContent = expDate ? expDate.toLocaleString('vi-VN') : 'Không xác định';
      } else {
        accessState.textContent = 'Chưa có';
        accessExp.textContent = '—';
      }
      refreshState.textContent = tokens.refresh
        ? 'Đã lưu cục bộ (độ dài ' + tokens.refresh.length + ' ký tự)'
        : 'Chưa có';
    }

    renderTokenStatus();
    window.onHttpLabLogout = renderTokenStatus;

    form.addEventListener('submit', async function (event) {
      event.preventDefault();
      HttpLab.showAlert(loginAlert, 'info', '');
      submitBtn.disabled = true;

      const username = document.getElementById('login-username').value.trim();
      const password = document.getElementById('login-password').value;

      try {
        const res = await HttpLab.apiRequest('/api/login/', {
          method: 'POST',
          auth: false,
          body: { username: username, password: password },
        });

        if (res.status === 200 && res.data && res.data.access) {
          await HttpLab.establishBrowserSession(res.data.access, res.data.refresh || '');
          const profileRes = await HttpLab.apiRequest('/api/update-profile/', {
            method: 'GET',
            autoRefresh: false,
          });
          if (profileRes.ok && profileRes.data) {
            HttpLab.setCachedUser(profileRes.data);
          }
          renderTokenStatus();
          responseBox.textContent = JSON.stringify(
            {
              status: res.status,
              duration_ms: res.durationMs,
              access: '*** (đã lưu an toàn vào trình duyệt)',
              refresh: '*** (đã lưu an toàn vào trình duyệt)',
              user: profileRes.data || null,
            },
            null,
            2
          );
          HttpLab.showAlert(loginAlert, 'success', 'Đăng nhập thành công! Bạn có thể truy cập Hồ sơ, HTTP Inspector hoặc Dashboard.');
          document.getElementById('login-password').value = '';
        } else {
          responseBox.textContent = res.data ? JSON.stringify(res.data, null, 2) : (res.rawText || '(Trống)');
          HttpLab.showAlert(loginAlert, 'danger', HttpLab.formatApiError(res.status, res.data));
        }
      } catch (err) {
        HttpLab.showAlert(loginAlert, 'danger', 'Lỗi kết nối: ' + err.message);
      } finally {
        submitBtn.disabled = false;
      }
    });

    refreshBtn.addEventListener('click', async function () {
      const tokens = HttpLab.getTokens();
      if (!tokens.refresh) {
        HttpLab.showAlert(tokenAlert, 'warning', 'Chưa có Refresh Token để làm mới.');
        return;
      }
      refreshBtn.disabled = true;
      try {
        const res = await HttpLab.apiRequest('/api/token/refresh/', {
          method: 'POST',
          auth: false,
          body: { refresh: tokens.refresh },
        });
        if (res.status === 200 && res.data && res.data.access) {
          HttpLab.setTokens(res.data.access, tokens.refresh);
          renderTokenStatus();
          HttpLab.showAlert(tokenAlert, 'success', 'Làm mới Access Token thành công (HTTP 200).');
          responseBox.textContent = JSON.stringify(
            {
              endpoint: '/api/token/refresh/',
              status: res.status,
              duration_ms: res.durationMs,
              access: '*** (đã cập nhật)',
            },
            null,
            2
          );
        } else {
          HttpLab.showAlert(tokenAlert, 'danger', HttpLab.formatApiError(res.status, res.data));
        }
      } catch (err) {
        HttpLab.showAlert(tokenAlert, 'danger', 'Lỗi khi làm mới token: ' + err.message);
      } finally {
        refreshBtn.disabled = false;
      }
    });

    clearBtn.addEventListener('click', function () {
      HttpLab.clearSession();
      renderTokenStatus();
      HttpLab.showAlert(tokenAlert, 'info', 'Đã xóa JWT khỏi trình duyệt.');
      responseBox.textContent = 'Đã xóa token cục bộ khỏi trình duyệt.';
    });
  });
})();
