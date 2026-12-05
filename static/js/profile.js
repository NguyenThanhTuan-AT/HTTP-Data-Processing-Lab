(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    const alertBox = document.getElementById('profile-alert');
    const unauthBox = document.getElementById('profile-unauth-box');
    const contentBox = document.getElementById('profile-content');
    const reloadBtn = document.getElementById('reload-profile-btn');
    const form = document.getElementById('profile-form');
    const saveBtn = document.getElementById('profile-save-btn');
    const jsonBox = document.getElementById('profile-json-box');
    const avatarHolder = document.getElementById('profile-avatar-holder');

    let originalUser = null;

    function renderAvatar(user) {
      HttpLab.clearNode(avatarHolder);
      if (HttpLab.isSafeHttpUrl(user.avatar)) {
        const img = HttpLab.createEl('img', {
          className: 'avatar-img',
          attrs: { src: user.avatar, alt: 'Ảnh đại diện người dùng' },
        });
        img.referrerPolicy = 'no-referrer';
        img.onerror = function () { HttpLab.clearNode(avatarHolder); avatarHolder.appendChild(HttpLab.createEl('div', {className: 'avatar-fallback', text: (user.username || '?').charAt(0)})); };
        avatarHolder.appendChild(img);
      } else {
        const initial = (user.fullname || user.username || '?').trim().charAt(0).toUpperCase();
        avatarHolder.appendChild(HttpLab.createEl('div', { className: 'avatar-fallback', text: initial }));
      }
    }

    function fillProfile(user) {
      originalUser = user;
      HttpLab.setCachedUser(user);
      renderAvatar(user);
      document.getElementById('profile-display-name').textContent = user.fullname || user.username;
      document.getElementById('profile-display-role').textContent = (user.is_staff && user.is_superuser)
        ? 'Quản trị tối cao (Super Admin)'
        : (user.is_staff ? 'Quản trị viên (Admin)' : 'Người dùng thường (User)');
      document.getElementById('prof-id').value = user.id;
      document.getElementById('prof-username').value = user.username;
      document.getElementById('prof-active').textContent = user.is_active ? 'Đang hoạt động' : 'Bị khóa';
      document.getElementById('prof-staff').textContent = user.is_staff ? 'Có (true)' : 'Không (false)';

      document.getElementById('prof-email').value = user.email || '';
      document.getElementById('prof-fullname').value = user.fullname || '';
      document.getElementById('prof-avatar').value = user.avatar || '';
      document.getElementById('prof-cover').value = user.cover_image || '';
      jsonBox.textContent = JSON.stringify(user, null, 2);
    }

    async function loadProfile() {
      const tokens = HttpLab.getTokens();
      if (!tokens.access) {
        contentBox.classList.add('hidden');
        unauthBox.classList.remove('hidden');
        HttpLab.showAlert(alertBox, 'warning', 'Chưa có JWT Access Token. Vui lòng đăng nhập.');
        return;
      }

      try {
        const res = await HttpLab.apiRequest('/api/update-profile/', { method: 'GET' });
        if (res.status === 200 && res.data) {
          unauthBox.classList.add('hidden');
          contentBox.classList.remove('hidden');
          fillProfile(res.data);
          HttpLab.showAlert(alertBox, 'info', 'Đã tải hồ sơ từ GET /api/update-profile/ (' + res.durationMs + ' ms).');
        } else if (res.status === 401) {
          contentBox.classList.add('hidden');
          unauthBox.classList.remove('hidden');
          HttpLab.showAlert(alertBox, 'danger', HttpLab.formatApiError(res.status, res.data));
        } else {
          HttpLab.showAlert(alertBox, 'danger', HttpLab.formatApiError(res.status, res.data));
        }
      } catch (err) {
        HttpLab.showAlert(alertBox, 'danger', 'Lỗi kết nối: ' + err.message);
      }
    }

    form.addEventListener('submit', async function (event) {
      event.preventDefault();
      saveBtn.disabled = true;
      const method = document.getElementById('prof-method').value;

      const currentValues = {
        email: document.getElementById('prof-email').value.trim(),
        fullname: document.getElementById('prof-fullname').value.trim(),
        avatar: document.getElementById('prof-avatar').value.trim(),
        cover_image: document.getElementById('prof-cover').value.trim(),
      };

      let body = currentValues;
      if (method === 'PATCH' && originalUser) {
        body = {};
        Object.keys(currentValues).forEach(function (field) {
          if (currentValues[field] !== (originalUser[field] || '')) {
            body[field] = currentValues[field];
          }
        });
      }

      try {
        const res = await HttpLab.apiRequest('/api/update-profile/', {
          method: method,
          body: body,
        });
        jsonBox.textContent = res.data ? JSON.stringify(res.data, null, 2) : (res.rawText || '(Trống)');
        if (res.status === 200 && res.data) {
          fillProfile(res.data);
          HttpLab.showAlert(alertBox, 'success', 'Cập nhật hồ sơ bằng ' + method + ' thành công (' + res.durationMs + ' ms).');
        } else {
          HttpLab.showAlert(alertBox, 'danger', HttpLab.formatApiError(res.status, res.data));
        }
      } catch (err) {
        HttpLab.showAlert(alertBox, 'danger', 'Lỗi kết nối khi cập nhật: ' + err.message);
      } finally {
        saveBtn.disabled = false;
      }
    });

    reloadBtn.addEventListener('click', loadProfile);
    window.onHttpLabLogout = loadProfile;
    loadProfile();
  });
})();
