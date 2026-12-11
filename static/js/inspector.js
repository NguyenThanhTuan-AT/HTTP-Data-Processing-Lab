(function () {
  'use strict';

  const METHODS = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'];

  const ALLOWLIST = [
    {
      id: 'register',
      method: 'POST',
      path: '/api/user/',
      role: 'Public',
      shortTitle: 'Đăng ký tài khoản',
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
      role: 'Public',
      shortTitle: 'Đăng nhập JWT',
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
      role: 'Refresh',
      shortTitle: 'Làm mới Access Token',
      desc: 'Gửi refresh token hợp lệ để nhận access token mới.',
      sampleBody: {
        refresh: '<nhap-refresh-token-hoac-dung-phien-hien-tai>',
      },
    },
    {
      id: 'logout',
      method: 'POST',
      path: '/api/logout/',
      role: 'User',
      shortTitle: 'Đăng xuất (thu hồi Refresh JWT)',
      desc: 'Yêu cầu Bearer JWT. Đưa refresh token vào blacklist phía server.',
      sampleBody: {
        refresh: '<nhap-refresh-token-can-thu-hoi>',
      },
    },
    {
      id: 'profile_get',
      method: 'GET',
      path: '/api/update-profile/',
      role: 'User',
      shortTitle: 'Xem hồ sơ cá nhân',
      desc: 'Yêu cầu Bearer JWT hợp lệ. Trả về thông tin tài khoản hiện tại.',
      sampleBody: null,
    },
    {
      id: 'profile_patch',
      method: 'PATCH',
      path: '/api/update-profile/',
      role: 'User',
      shortTitle: 'Cập nhật một phần hồ sơ',
      desc: 'Yêu cầu Bearer JWT. Gửi một phần trường cần sửa (vd: thử gửi is_staff để kiểm chứng read-only).',
      sampleBody: {
        fullname: 'Họ tên mới qua Inspector',
        is_staff: true,
      },
    },
    {
      id: 'profile_put',
      method: 'PUT',
      path: '/api/update-profile/',
      role: 'User',
      shortTitle: 'Cập nhật toàn phần hồ sơ',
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
      role: 'Admin',
      shortTitle: 'Danh sách người dùng',
      desc: 'Chỉ Admin (is_staff=true). Hỗ trợ phân trang ?page=.',
      hasPage: true,
      sampleBody: null,
    },
    {
      id: 'users_delete',
      method: 'DELETE',
      path: '/api/user/{id}/',
      role: 'Admin',
      shortTitle: 'Xóa user thường',
      desc: 'Chỉ Admin. Không cho phép xóa admin/superuser (trả 403).',
      hasId: true,
      sampleBody: null,
    },
    {
      id: 'monitoring_logs',
      method: 'GET',
      path: '/api/monitoring/logs/',
      role: 'Admin',
      shortTitle: 'Nhật ký HTTP',
      desc: 'Chỉ Admin. Trả danh sách metadata HTTP phân trang.',
      hasPage: true,
      sampleBody: null,
    },
    {
      id: 'monitoring_export',
      method: 'GET',
      path: '/api/monitoring/logs/export/',
      role: 'Admin',
      shortTitle: 'Xuất nhật ký CSV (text/csv)',
      desc: 'Chỉ Admin. Trả dữ liệu định dạng text/csv kèm Content-Disposition.',
      sampleBody: null,
    },
    {
      id: 'monitoring_stats',
      method: 'GET',
      path: '/api/monitoring/stats/',
      role: 'Admin',
      shortTitle: 'Thống kê HTTP',
      desc: 'Chỉ Admin. Tổng request, latency TB, nhóm method và status_code.',
      sampleBody: null,
    },
    {
      id: 'monitoring_prune',
      method: 'POST',
      path: '/api/monitoring/prune/',
      role: 'Admin',
      shortTitle: 'Dọn log cũ (Retention)',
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
      role: 'Admin',
      shortTitle: 'Trạng thái Security Lab',
      desc: 'Chỉ Admin. Trả trạng thái sẵn sàng của Security Lab và số bản ghi giả lập.',
      sampleBody: null,
    },
    {
      id: 'security_lab_entries',
      method: 'GET',
      path: '/lab/entries/',
      role: 'Admin',
      shortTitle: 'Dữ liệu giả Security Lab',
      desc: 'Chỉ Admin. Xem danh sách bản ghi giả lập và bản preview đã escape.',
      sampleBody: null,
    },
  ];

  document.addEventListener('DOMContentLoaded', function () {
    const endpointSelect = document.getElementById('insp-endpoint');
    const methodSelect = document.getElementById('insp-method');
    const authModeSelect = document.getElementById('insp-auth-mode');
    const descEl = document.getElementById('insp-endpoint-desc');
    const idWrap = document.getElementById('insp-id-wrap');
    const idInput = document.getElementById('insp-path-id');
    const pageWrap = document.getElementById('insp-page-wrap');
    const pageInput = document.getElementById('insp-query-page');
    const noParamsNote = document.getElementById('insp-no-params-note');
    const bodyTextarea = document.getElementById('insp-body');
    const fillValidBtn = document.getElementById('insp-fill-valid-btn');
    const fillBrokenBtn = document.getElementById('insp-fill-broken-btn');
    const form = document.getElementById('inspector-form');
    const sendBtn = document.getElementById('insp-send-btn');
    const alertBox = document.getElementById('inspector-alert');

    const methodTrigger = document.getElementById('pm-method-trigger');
    const methodLabel = document.getElementById('pm-method-label');
    const methodMenu = document.getElementById('pm-method-menu');
    const endpointTrigger = document.getElementById('pm-endpoint-trigger');
    const endpointPathEl = document.getElementById('pm-endpoint-path');
    const endpointHintEl = document.getElementById('pm-endpoint-hint');
    const endpointMenu = document.getElementById('pm-endpoint-menu');

    const dotReqBody = document.getElementById('dot-req-body');
    const dotReqAuth = document.getElementById('dot-req-auth');
    const dotReqParams = document.getElementById('dot-req-params');

    const statusBadge = document.getElementById('insp-status-badge');
    const durationEl = document.getElementById('insp-duration');
    const sizeEl = document.getElementById('insp-size');
    const resBodyBox = document.getElementById('insp-res-body-box');
    const resHeadersBox = document.getElementById('insp-res-headers-box');
    const reqRawBox = document.getElementById('insp-req-raw-box');
    const historyTbody = document.getElementById('insp-history-tbody');

    const historyItems = [];

    function closeAllDropdowns() {
      methodMenu.classList.add('hidden');
      endpointMenu.classList.add('hidden');
      methodTrigger.setAttribute('aria-expanded', 'false');
      endpointTrigger.setAttribute('aria-expanded', 'false');
    }

    function setMethodDisplay(method) {
      methodSelect.value = method;
      methodLabel.textContent = method;
      methodLabel.className = 'method-' + method;
      methodMenu.querySelectorAll('.pm-dropdown-item').forEach(function (item) {
        item.classList.toggle('selected', item.getAttribute('data-method') === method);
      });
    }

    function updateIndicators() {
      const spec = getSelectedSpec();
      dotReqBody.classList.toggle('hidden', bodyTextarea.value.trim() === '');
      dotReqAuth.classList.toggle('hidden', authModeSelect.value === 'none');
      dotReqParams.classList.toggle('hidden', !(spec.hasId || spec.hasPage));
    }

    function getSelectedSpec() {
      return ALLOWLIST.find(function (item) {
        return item.id === endpointSelect.value;
      }) || ALLOWLIST[0];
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

    function updateEndpointDisplay() {
      const spec = getSelectedSpec();
      endpointPathEl.textContent = buildTargetUrl(spec);
      endpointHintEl.textContent = spec.shortTitle + ' · ' + spec.role;
      endpointMenu.querySelectorAll('.pm-dropdown-item').forEach(function (item) {
        item.classList.toggle('selected', item.getAttribute('data-endpoint-id') === spec.id);
      });
    }

    function applySpecDefaults() {
      const spec = getSelectedSpec();
      descEl.textContent = spec.desc;
      setMethodDisplay(spec.method);
      idWrap.classList.toggle('hidden', !spec.hasId);
      pageWrap.classList.toggle('hidden', !spec.hasPage);
      noParamsNote.classList.toggle('hidden', Boolean(spec.hasId || spec.hasPage));

      if (spec.id === 'refresh' || spec.id === 'logout') {
        const refresh = HttpLab.getTokens().refresh;
        bodyTextarea.value = JSON.stringify({ refresh: refresh || '' }, null, 2);
      } else if (spec.sampleBody) {
        bodyTextarea.value = JSON.stringify(spec.sampleBody, null, 2);
      } else {
        bodyTextarea.value = '';
      }

      updateEndpointDisplay();
      updateIndicators();
    }

    // Build custom Postman-style Method dropdown
    METHODS.forEach(function (m) {
      const btn = HttpLab.createEl('button', {
        className: 'pm-dropdown-item method-' + m,
        text: m,
        attrs: { type: 'button', role: 'option', 'data-method': m },
      });
      btn.addEventListener('click', function () {
        setMethodDisplay(m);
        closeAllDropdowns();
      });
      methodMenu.appendChild(btn);
    });

    // Build native select + custom Endpoint dropdown
    ALLOWLIST.forEach(function (item) {
      endpointSelect.appendChild(HttpLab.createEl('option', {
        text: item.method + ' ' + item.path,
        attrs: { value: item.id },
      }));

      const btn = HttpLab.createEl('button', {
        className: 'pm-dropdown-item',
        attrs: { type: 'button', role: 'option', 'data-endpoint-id': item.id },
      });
      const left = HttpLab.createEl('span', { className: 'pm-endpoint-option-left' });
      left.appendChild(HttpLab.createEl('span', {
        className: 'pm-endpoint-option-method method-' + item.method,
        text: item.method,
      }));
      left.appendChild(HttpLab.createEl('span', { text: item.path }));
      btn.appendChild(left);
      btn.appendChild(HttpLab.createEl('span', {
        className: 'pm-endpoint-option-desc',
        text: item.shortTitle + ' (' + item.role + ')',
      }));
      btn.addEventListener('click', function () {
        endpointSelect.value = item.id;
        applySpecDefaults();
        closeAllDropdowns();
      });
      endpointMenu.appendChild(btn);
    });

    methodTrigger.addEventListener('click', function (e) {
      e.stopPropagation();
      const willOpen = methodMenu.classList.contains('hidden');
      closeAllDropdowns();
      if (willOpen) {
        methodMenu.classList.remove('hidden');
        methodTrigger.setAttribute('aria-expanded', 'true');
      }
    });

    endpointTrigger.addEventListener('click', function (e) {
      e.stopPropagation();
      const willOpen = endpointMenu.classList.contains('hidden');
      closeAllDropdowns();
      if (willOpen) {
        endpointMenu.classList.remove('hidden');
        endpointTrigger.setAttribute('aria-expanded', 'true');
      }
    });

    document.addEventListener('click', closeAllDropdowns);
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeAllDropdowns();
    });

    // Request tabs switching
    document.querySelectorAll('.req-tab-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        document.querySelectorAll('.req-tab-btn').forEach(function (b) { b.classList.remove('active'); });
        btn.classList.add('active');
        const target = btn.getAttribute('data-req-tab');
        document.getElementById('pane-req-body').classList.toggle('hidden', target !== 'req-body');
        document.getElementById('pane-req-auth').classList.toggle('hidden', target !== 'req-auth');
        document.getElementById('pane-req-params').classList.toggle('hidden', target !== 'req-params');
      });
    });

    // Response tabs switching
    document.querySelectorAll('.res-tab-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        document.querySelectorAll('.res-tab-btn').forEach(function (b) { b.classList.remove('active'); });
        btn.classList.add('active');
        const target = btn.getAttribute('data-tab');
        document.getElementById('tab-res-body').classList.toggle('hidden', target !== 'res-body');
        document.getElementById('tab-res-headers').classList.toggle('hidden', target !== 'res-headers');
        document.getElementById('tab-req-raw').classList.toggle('hidden', target !== 'req-raw');
      });
    });

    endpointSelect.addEventListener('change', applySpecDefaults);
    methodSelect.addEventListener('change', () => { setMethodDisplay(methodSelect.value); updateIndicators(); });
    bodyTextarea.addEventListener('input', updateIndicators);
    authModeSelect.addEventListener('change', updateIndicators);
    idInput.addEventListener('input', updateEndpointDisplay);
    pageInput.addEventListener('input', updateEndpointDisplay);

    fillValidBtn.addEventListener('click', function () {
      const spec = getSelectedSpec();
      if (spec.id === 'refresh') {
        bodyTextarea.value = JSON.stringify({ refresh: HttpLab.getTokens().refresh || '' }, null, 2);
      } else if (spec.sampleBody) {
        bodyTextarea.value = JSON.stringify(spec.sampleBody, null, 2);
      } else {
        bodyTextarea.value = '{}';
      }
      updateIndicators();
    });

    fillBrokenBtn.addEventListener('click', function () {
      bodyTextarea.value = '{broken_json';
      updateIndicators();
    });

    function formatBytes(bytes) {
      if (!bytes) return '0 B';
      if (bytes < 1024) return bytes + ' B';
      return (bytes / 1024).toFixed(2) + ' KB';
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
        testing: true,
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
        if (res.ok && res.data && (spec.id === 'login' || spec.id === 'refresh')) {
          HttpLab.setTokens(res.data.access, res.data.refresh || HttpLab.getTokens().refresh);
        }
        statusBadge.className = HttpLab.getStatusBadgeClass(res.status);
        statusBadge.textContent = res.status + ' ' + res.statusText;
        durationEl.textContent = res.durationMs + ' ms';
        const byteSize = new Blob([res.rawText || '']).size;
        sizeEl.textContent = formatBytes(byteSize);

        resBodyBox.textContent = res.data
          ? JSON.stringify(HttpLab.redactForDisplay(res.data), null, 2)
          : (res.rawText || '(Không có Response Body — HTTP ' + res.status + ')');
        resHeadersBox.textContent = JSON.stringify(HttpLab.redactForDisplay(res.responseHeaders), null, 2);

        const maskedBodyDisplay = (['login', 'register', 'refresh', 'logout'].includes(spec.id))
          ? '(Body chứa thông tin nhạy cảm/password — kiểm tra trực tiếp trong khung nhập)'
          : (() => {
              if (!res.requestBodyText) return '(Trống)';
              try { return JSON.stringify(HttpLab.redactForDisplay(JSON.parse(res.requestBodyText)), null, 2); }
              catch (_) { return '(Body thô không có cấu trúc — đã ẩn để tránh lộ bí mật)'; }
            })();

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

    endpointSelect.value = 'profile_get';
    const initialPreset = new URLSearchParams(window.location.search).get('endpoint');
    if (initialPreset && ALLOWLIST.some(function (item) { return item.id === initialPreset; })) {
      endpointSelect.value = initialPreset;
    }
    applySpecDefaults();
  });
})();
