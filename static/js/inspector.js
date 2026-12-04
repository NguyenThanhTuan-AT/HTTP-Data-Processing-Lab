(function () {
  'use strict';

  const ALLOWLIST = [
    {
      id: 'register',
      method: 'POST',
      path: '/api/user/',
      label: 'POST /api/user/ — Đăng ký tài khoản (Public)',
      desc: 'Public. Tạo tài khoản mới với username, email, password, fullname (tùy chọn).',
      sampleBody: {
        username: 'inspector_demo',
        email: 'inspector_demo@example.com',
        fullname: 'Sinh viên Demo',
        password: 'Lab-Demo-9274!',
      },
    },
    {
      id: 'login',
      method: 'POST',
      path: '/api/login/',
      label: 'POST /api/login/ — Đăng nhập lấy JWT (Public)',
      desc: 'Public. Nhận access & refresh token theo username và password.',
      sampleBody: {
        username: 'inspector_demo',
        password: 'Lab-Demo-9274!',
      },
    },
    {
      id: 'refresh',
      method: 'POST',
      path: '/api/token/refresh/',
      label: 'POST /api/token/refresh/ — Làm mới Access Token',
      desc: 'Gửi refresh token hợp lệ để nhận access token mới.',
      sampleBody: {
        refresh: '<nhap-refresh-token-hoac-dung-phien-hien-tai>',
      },
    },
    {
      id: 'profile_get',
      method: 'GET',
      path: '/api/update-profile/',
      label: 'GET /api/update-profile/ — Xem hồ sơ cá nhân (User)',
      desc: 'Yêu cầu Bearer JWT hợp lệ. Trả về thông tin tài khoản hiện tại.',
      sampleBody: null,
    },
    {
      id: 'profile_patch',
      method: 'PATCH',
      path: '/api/update-profile/',
      label: 'PATCH /api/update-profile/ — Cập nhật một phần hồ sơ (User)',
      desc: 'Yêu cầu Bearer JWT. Gửi một phần trường cần sửa (vd: thử thêm is_staff để kiểm chứng read-only).',
      sampleBody: {
        fullname: 'Họ tên mới qua Inspector',
        is_staff: true,
      },
    },
    {
      id: 'profile_put',
      method: 'PUT',
      path: '/api/update-profile/',
      label: 'PUT /api/update-profile/ — Cập nhật toàn phần hồ sơ (User)',
      desc: 'Yêu cầu Bearer JWT. Trường email là bắt buộc khi dùng PUT.',
      sampleBody: {
        email: 'updated@example.com',
        fullname: 'Cập nhật toàn phần',
      },
    },
    {
      id: 'users_list',
      method: 'GET',
      path: '/api/user/',
      label: 'GET /api/user/?page= — Danh sách người dùng (Admin)',
      desc: 'Chỉ Admin (is_staff=true). Hỗ trợ phân trang ?page=.',
      hasPage: true,
      sampleBody: null,
    },
    {
      id: 'users_delete',
      method: 'DELETE',
      path: '/api/user/{id}/',
      label: 'DELETE /api/user/{id}/ — Xóa user thường (Admin)',
      desc: 'Chỉ Admin. Không cho phép xóa admin/superuser (trả 403).',
      hasId: true,
      sampleBody: null,
    },
    {
      id: 'monitoring_logs',
      method: 'GET',
      path: '/api/monitoring/logs/',
      label: 'GET /api/monitoring/logs/?page= — Nhật ký HTTP (Admin)',
      desc: 'Chỉ Admin. Trả danh sách metadata HTTP phân trang.',
      hasPage: true,
      sampleBody: null,
    },
    {
      id: 'monitoring_stats',
      method: 'GET',
      path: '/api/monitoring/stats/',
      label: 'GET /api/monitoring/stats/ — Thống kê HTTP (Admin)',
      desc: 'Chỉ Admin. Tổng request, latency TB, nhóm method và status_code.',
      sampleBody: null,
    },
    {
      id: 'monitoring_prune',
      method: 'POST',
      path: '/api/monitoring/prune/',
      label: 'POST /api/monitoring/prune/ — Dọn log cũ theo retention (Admin)',
      desc: 'Chỉ Admin. Xóa bản ghi HttpLog vượt quá max_rows hoặc cũ hơn max_age_days.',
      sampleBody: {
        max_rows: 5000,
        max_age_days: 30,
      },
    },
    {
      id: 'security_lab',
      method: 'GET',
      path: '/lab/',
      label: 'GET /lab/ — Trạng thái Security Lab (Admin)',
      desc: 'Chỉ Admin. Trả trạng thái sẵn sàng của Security Lab và số bản ghi giả lập.',
      sampleBody: null,
    },
    {
      id: 'security_lab_entries',
      method: 'GET',
      path: '/lab/entries/',
      label: 'GET /lab/entries/ — Danh sách dữ liệu giả Security Lab (Admin)',
      desc: 'Chỉ Admin. Xem danh sách bản ghi giả lập và bản preview đã escape.',
      sampleBody: null,
    },
  ];

  document.addEventListener('DOMContentLoaded', function () {
    const endpointSelect = document.getElementById('insp-endpoint');
    const descEl = document.getElementById('insp-endpoint-desc');
    const methodSelect = document.getElementById('insp-method');
    const authModeSelect = document.getElementById('insp-auth-mode');
    const idWrap = document.getElementById('insp-id-wrap');
    const idInput = document.getElementById('insp-path-id');
    const pageWrap = document.getElementById('insp-page-wrap');
    const pageInput = document.getElementById('insp-query-page');
    const bodyTextarea = document.getElementById('insp-body');
    const fillValidBtn = document.getElementById('insp-fill-valid-btn');
    const fillBrokenBtn = document.getElementById('insp-fill-broken-btn');
    const form = document.getElementById('inspector-form');
    const sendBtn = document.getElementById('insp-send-btn');
    const alertBox = document.getElementById('inspector-alert');

    const statusBadge = document.getElementById('insp-status-badge');
    const durationEl = document.getElementById('insp-duration');
    const resBodyBox = document.getElementById('insp-res-body-box');
    const resHeadersBox = document.getElementById('insp-res-headers-box');
    const reqRawBox = document.getElementById('insp-req-raw-box');
    const historyTbody = document.getElementById('insp-history-tbody');

    const historyItems = [];

    ALLOWLIST.forEach(function (item) {
      endpointSelect.appendChild(HttpLab.createEl('option', {
        text: item.label,
        attrs: { value: item.id },
      }));
    });

    function getSelectedSpec() {
      return ALLOWLIST.find(function (item) {
        return item.id === endpointSelect.value;
      }) || ALLOWLIST[0];
    }

    function applySpecDefaults() {
      const spec = getSelectedSpec();
      descEl.textContent = spec.desc;
      methodSelect.value = spec.method;
      idWrap.classList.toggle('hidden', !spec.hasId);
      pageWrap.classList.toggle('hidden', !spec.hasPage);

      if (spec.id === 'refresh') {
        const refresh = HttpLab.getTokens().refresh;
        bodyTextarea.value = JSON.stringify({ refresh: refresh || '' }, null, 2);
      } else if (spec.sampleBody) {
        bodyTextarea.value = JSON.stringify(spec.sampleBody, null, 2);
      } else {
        bodyTextarea.value = '';
      }
    }

    function buildTargetUrl(spec) {
      let path = spec.path;
      if (spec.hasId) {
        const rawId = parseInt(idInput.value, 10);
        const safeId = Number.isFinite(rawId) && rawId > 0 ? rawId : 1;
        path = path.replace('{id}', String(safeId));
      }
      if (spec.hasPage) {
        const rawPage = parseInt(pageInput.value, 10);
        const safePage = Number.isFinite(rawPage) && rawPage > 0 ? rawPage : 1;
        path += '?page=' + encodeURIComponent(String(safePage));
      }
      return path;
    }

    function renderHistory() {
      HttpLab.clearNode(historyTbody);
      if (historyItems.length === 0) {
        const tr = document.createElement('tr');
        tr.appendChild(HttpLab.createEl('td', {
          className: 'muted',
          text: 'Chưa có request nào trong phiên hiện tại.',
          attrs: { colspan: '5' },
        }));
        historyTbody.appendChild(tr);
        return;
      }

      historyItems.forEach(function (entry) {
        const tr = document.createElement('tr');
        tr.appendChild(HttpLab.createEl('td', { className: 'small muted', text: entry.time }));

        const methodTd = document.createElement('td');
        methodTd.appendChild(HttpLab.createEl('span', {
          className: HttpLab.getMethodBadgeClass(entry.method),
          text: entry.method,
        }));
        tr.appendChild(methodTd);

        tr.appendChild(HttpLab.createEl('td', { className: 'mono small', text: entry.url }));

        const statusTd = document.createElement('td');
        statusTd.appendChild(HttpLab.createEl('span', {
          className: HttpLab.getStatusBadgeClass(entry.status),
          text: entry.status,
        }));
        tr.appendChild(statusTd);

        tr.appendChild(HttpLab.createEl('td', { className: 'mono', text: entry.durationMs + ' ms' }));
        historyTbody.appendChild(tr);
      });
    }

    // Tabs switching
    document.querySelectorAll('.tab-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        document.querySelectorAll('.tab-btn').forEach(function (b) {
          b.classList.remove('active');
        });
        btn.classList.add('active');
        const target = btn.getAttribute('data-tab');
        document.getElementById('tab-res-body').classList.toggle('hidden', target !== 'res-body');
        document.getElementById('tab-res-headers').classList.toggle('hidden', target !== 'res-headers');
        document.getElementById('tab-req-raw').classList.toggle('hidden', target !== 'req-raw');
      });
    });

    endpointSelect.addEventListener('change', applySpecDefaults);
    fillValidBtn.addEventListener('click', function () {
      const spec = getSelectedSpec();
      if (spec.id === 'refresh') {
        bodyTextarea.value = JSON.stringify({ refresh: HttpLab.getTokens().refresh || '' }, null, 2);
      } else if (spec.sampleBody) {
        bodyTextarea.value = JSON.stringify(spec.sampleBody, null, 2);
      } else {
        bodyTextarea.value = '{}';
      }
    });
    fillBrokenBtn.addEventListener('click', function () {
      bodyTextarea.value = '{broken_json';
    });

    form.addEventListener('submit', async function (event) {
      event.preventDefault();
      HttpLab.showAlert(alertBox, 'info', '');
      sendBtn.disabled = true;

      const spec = getSelectedSpec();
      const targetUrl = buildTargetUrl(spec);
      const method = methodSelect.value;
      const authMode = authModeSelect.value;

      const reqOptions = {
        method: method,
        autoRefresh: false,
      };

      if (authMode === 'none') {
        reqOptions.auth = false;
      } else if (authMode === 'invalid') {
        reqOptions.auth = true;
        reqOptions.customToken = 'invalid.jwt.token';
      } else {
        reqOptions.auth = true;
      }

      const rawInput = bodyTextarea.value;
      if (method !== 'GET' && method !== 'DELETE' && rawInput.trim() !== '') {
        reqOptions.rawBody = rawInput;
      }

      try {
        const res = await HttpLab.apiRequest(targetUrl, reqOptions);
        statusBadge.className = HttpLab.getStatusBadgeClass(res.status);
        statusBadge.textContent = res.status + ' ' + res.statusText;
        durationEl.textContent = res.durationMs + ' ms';

        resBodyBox.textContent = res.data
          ? JSON.stringify(res.data, null, 2)
          : (res.rawText || '(Không có Response Body — HTTP ' + res.status + ')');
        resHeadersBox.textContent = JSON.stringify(res.responseHeaders, null, 2);

        const maskedBodyDisplay = (spec.id === 'login' || spec.id === 'register')
          ? '(Body chứa thông tin nhạy cảm/password — kiểm tra trực tiếp trong khung nhập)'
          : (res.requestBodyText || '(Trống)');

        const rawReqLines = [
          method + ' ' + targetUrl + ' HTTP/1.1',
          'Host: ' + window.location.host,
        ];
        Object.keys(res.requestHeadersMasked).forEach(function (key) {
          rawReqLines.push(key + ': ' + res.requestHeadersMasked[key]);
        });
        rawReqLines.push('');
        rawReqLines.push(maskedBodyDisplay);
        reqRawBox.textContent = rawReqLines.join('\n');

        historyItems.unshift({
          time: new Date().toLocaleTimeString('vi-VN'),
          method: method,
          url: targetUrl,
          status: res.status,
          durationMs: res.durationMs,
        });
        if (historyItems.length > 20) historyItems.pop();
        renderHistory();
      } catch (err) {
        HttpLab.showAlert(alertBox, 'danger', 'Lỗi khi gửi request: ' + err.message);
      } finally {
        sendBtn.disabled = false;
      }
    });

    const initialPreset = new URLSearchParams(window.location.search).get('endpoint');
    if (initialPreset && ALLOWLIST.some(function (item) { return item.id === initialPreset; })) {
      endpointSelect.value = initialPreset;
    }
    applySpecDefaults();
  });
})();
