(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    const alertBox = document.getElementById('users-alert');
    const tbody = document.getElementById('users-tbody');
    const pageInfo = document.getElementById('users-page-info');
    const prevBtn = document.getElementById('users-prev-btn');
    const nextBtn = document.getElementById('users-next-btn');
    const refreshBtn = document.getElementById('users-refresh-btn');
    const deleteByIdInput = document.getElementById('delete-by-id-input');
    const deleteByIdBtn = document.getElementById('delete-by-id-btn');

    let currentPage = 1;

    function renderEmptyRow(message) {
      HttpLab.clearNode(tbody);
      const tr = document.createElement('tr');
      const td = HttpLab.createEl('td', {
        className: 'muted',
        text: message,
        attrs: { colspan: '7' },
      });
      tr.appendChild(td);
      tbody.appendChild(tr);
    }

    async function deleteUserById(userId, labelText) {
      if (!userId) return;
      if (!window.confirm('Xác nhận gửi DELETE /api/user/' + userId + '/ (' + labelText + ')?')) {
        return;
      }
      try {
        const res = await HttpLab.apiRequest('/api/user/' + encodeURIComponent(userId) + '/', {
          method: 'DELETE',
        });
        if (res.status === 204) {
          HttpLab.showAlert(alertBox, 'success', 'Đã xóa tài khoản ID ' + userId + ' (HTTP 204 No Content).');
          loadUsers(currentPage);
        } else {
          HttpLab.showAlert(alertBox, 'danger', HttpLab.formatApiError(res.status, res.data));
        }
      } catch (err) {
        HttpLab.showAlert(alertBox, 'danger', 'Lỗi kết nối khi xóa: ' + err.message);
      }
    }

    function renderUsersTable(payload) {
      const results = Array.isArray(payload.results) ? payload.results : [];
      if (results.length === 0) {
        renderEmptyRow('Chưa có người dùng nào ở trang này.');
        return;
      }

      HttpLab.clearNode(tbody);
      results.forEach(function (user) {
        const tr = document.createElement('tr');
        tr.appendChild(HttpLab.createEl('td', { className: 'mono', text: user.id }));
        tr.appendChild(HttpLab.createEl('td', { className: 'mono', text: user.username }));
        tr.appendChild(HttpLab.createEl('td', { text: user.email || '—' }));
        tr.appendChild(HttpLab.createEl('td', { text: user.fullname || '—' }));

        const roleTd = document.createElement('td');
        const isSuperAdmin = Boolean(user.is_staff && user.is_superuser);
        roleTd.appendChild(HttpLab.createEl('span', {
          className: user.is_staff ? 'badge badge-4xx' : 'badge badge-2xx',
          text: isSuperAdmin ? 'Super Admin' : (user.is_staff ? 'Admin' : 'User'),
        }));
        tr.appendChild(roleTd);

        const activeTd = document.createElement('td');
        activeTd.appendChild(HttpLab.createEl('span', {
          className: user.is_active ? 'badge badge-2xx' : 'badge badge-5xx',
          text: user.is_active ? 'Hoạt động' : 'Khóa',
        }));
        tr.appendChild(activeTd);

        const actionTd = document.createElement('td');
        const isProtected = Boolean(user.is_staff || user.is_superuser);
        const delBtn = HttpLab.createEl('button', {
          className: isProtected ? 'btn btn-secondary btn-sm' : 'btn btn-danger btn-sm',
          text: isProtected ? 'Bảo vệ' : 'Xóa',
          attrs: isProtected
            ? { type: 'button', disabled: 'disabled', title: 'Tài khoản quản trị được bảo vệ, không thể xóa qua API này.' }
            : { type: 'button' },
        });
        if (!isProtected) {
          delBtn.addEventListener('click', function () {
            deleteUserById(user.id, user.username);
          });
        }
        actionTd.appendChild(delBtn);
        tr.appendChild(actionTd);

        tbody.appendChild(tr);
      });
    }

    async function loadUsers(page) {
      currentPage = page || 1;
      const tokens = HttpLab.getTokens();
      if (!tokens.access) {
        renderEmptyRow('Chưa đăng nhập (HTTP 401).');
        prevBtn.disabled = true;
        nextBtn.disabled = true;
        HttpLab.showAlert(alertBox, 'warning', 'HTTP 401: Bạn cần đăng nhập bằng tài khoản quản trị (is_staff=true) để xem danh sách.');
        return;
      }

      try {
        const res = await HttpLab.apiRequest('/api/user/?page=' + currentPage, { method: 'GET' });
        if (res.status === 200 && res.data) {
          renderUsersTable(res.data);
          const total = res.data.count || 0;
          pageInfo.textContent = 'Trang ' + currentPage + ' — Tổng số: ' + total + ' tài khoản';
          prevBtn.disabled = !res.data.previous;
          nextBtn.disabled = !res.data.next;
          HttpLab.showAlert(alertBox, 'info', 'Đã tải danh sách tài khoản từ GET /api/user/?page=' + currentPage + ' (' + res.durationMs + ' ms).');
        } else {
          renderEmptyRow('Không có quyền hoặc không tải được dữ liệu (HTTP ' + res.status + ').');
          prevBtn.disabled = true;
          nextBtn.disabled = true;
          HttpLab.showAlert(alertBox, 'danger', HttpLab.formatApiError(res.status, res.data));
        }
      } catch (err) {
        renderEmptyRow('Lỗi kết nối.');
        HttpLab.showAlert(alertBox, 'danger', 'Lỗi kết nối: ' + err.message);
      }
    }

    prevBtn.addEventListener('click', function () {
      if (currentPage > 1) loadUsers(currentPage - 1);
    });
    nextBtn.addEventListener('click', function () {
      loadUsers(currentPage + 1);
    });
    refreshBtn.addEventListener('click', function () {
      loadUsers(currentPage);
    });
    deleteByIdBtn.addEventListener('click', function () {
      const idVal = deleteByIdInput.value.trim();
      if (!idVal) {
        HttpLab.showAlert(alertBox, 'warning', 'Vui lòng nhập ID cần xóa.');
        return;
      }
      deleteUserById(idVal, 'ID ' + idVal);
    });

    window.onHttpLabLogout = function () {
      loadUsers(1);
    };
    loadUsers(1);
  });
})();
