(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    const alertBox = document.getElementById('dash-alert');
    const refreshBtn = document.getElementById('dash-refresh-btn');
    const exportBtn = document.getElementById('dash-export-btn');
    const filterMethod = document.getElementById('dash-filter-method');
    const filterStatus = document.getElementById('dash-filter-status');
    const filterBtn = document.getElementById('dash-filter-btn');
    const kpiCount = document.getElementById('kpi-total-count');
    const kpiAvg = document.getElementById('kpi-avg-duration');
    const kpiMethods = document.getElementById('kpi-method-types');
    const kpiStatuses = document.getElementById('kpi-status-types');
    const chartMethod = document.getElementById('chart-by-method');
    const chartStatus = document.getElementById('chart-by-status');
    const logsTbody = document.getElementById('dash-logs-tbody');
    const pageInfo = document.getElementById('dash-page-info');
    const prevBtn = document.getElementById('dash-prev-btn');
    const nextBtn = document.getElementById('dash-next-btn');

    let currentPage = 1;

    function renderBars(container, items, labelKey, totalCount, isStatusChart) {
      HttpLab.clearNode(container);
      if (!Array.isArray(items) || items.length === 0) {
        container.appendChild(HttpLab.createEl('p', {
          className: 'muted small',
          text: 'Chưa có bản ghi HTTP nào trong cơ sở dữ liệu.',
        }));
        return;
      }

      const maxCount = Math.max.apply(null, items.map(function (i) { return i.count || 0; })) || 1;
      items.forEach(function (item) {
        const row = HttpLab.createEl('div', { className: 'bar-item' });
        const labelVal = item[labelKey];
        const countVal = item.count || 0;
        const pct = totalCount > 0 ? Math.round((countVal / totalCount) * 100) : 0;
        const widthPct = Math.max(4, Math.round((countVal / maxCount) * 100));

        const labelEl = HttpLab.createEl('span', {
          className: isStatusChart ? HttpLab.getStatusBadgeClass(labelVal) : HttpLab.getMethodBadgeClass(labelVal),
          text: labelVal,
        });
        const labelWrap = document.createElement('div');
        labelWrap.appendChild(labelEl);

        const track = HttpLab.createEl('div', { className: 'bar-track' });
        let fillClass = 'bar-fill';
        if (isStatusChart) {
          const code = Number(labelVal);
          if (code >= 200 && code < 300) fillClass += ' status-2xx';
          else if (code >= 400 && code < 500) fillClass += ' status-4xx';
          else if (code >= 500) fillClass += ' status-5xx';
        }
        const fill = HttpLab.createEl('div', { className: fillClass });
        fill.style.width = widthPct + '%';
        track.appendChild(fill);

        const valueEl = HttpLab.createEl('span', {
          className: 'small mono',
          text: countVal + ' (' + pct + '%)',
        });

        row.appendChild(labelWrap);
        row.appendChild(track);
        row.appendChild(valueEl);
        container.appendChild(row);
      });
    }

    function renderLogsTable(payload) {
      const results = Array.isArray(payload.results) ? payload.results : [];
      HttpLab.clearNode(logsTbody);
      if (results.length === 0) {
        const tr = document.createElement('tr');
        tr.appendChild(HttpLab.createEl('td', {
          className: 'muted',
          text: 'Chưa có nhật ký HTTP nào.',
          attrs: { colspan: '6' },
        }));
        logsTbody.appendChild(tr);
        return;
      }

      results.forEach(function (row) {
        const tr = document.createElement('tr');
        tr.appendChild(HttpLab.createEl('td', { className: 'mono', text: row.id }));

        const createdDate = row.created_at ? new Date(row.created_at) : null;
        const timeStr = createdDate && !isNaN(createdDate.getTime())
          ? createdDate.toLocaleString('vi-VN')
          : (row.created_at || '—');
        tr.appendChild(HttpLab.createEl('td', { className: 'small', text: timeStr }));

        const methodTd = document.createElement('td');
        methodTd.appendChild(HttpLab.createEl('span', {
          className: HttpLab.getMethodBadgeClass(row.method),
          text: row.method,
        }));
        tr.appendChild(methodTd);

        tr.appendChild(HttpLab.createEl('td', { className: 'mono small', text: '/' + String(row.route || '').replace(/^\/+/, '') }));

        const statusTd = document.createElement('td');
        statusTd.appendChild(HttpLab.createEl('span', {
          className: HttpLab.getStatusBadgeClass(row.status_code),
          text: row.status_code,
        }));
        tr.appendChild(statusTd);

        const dur = typeof row.duration_ms === 'number' ? row.duration_ms.toFixed(2) : row.duration_ms;
        tr.appendChild(HttpLab.createEl('td', { className: 'mono', text: dur }));
        logsTbody.appendChild(tr);
      });
    }

    function resetUnavailable(message) {
      kpiCount.textContent = '—';
      kpiAvg.textContent = '—';
      kpiMethods.textContent = '—';
      kpiStatuses.textContent = '—';
      HttpLab.clearNode(chartMethod);
      HttpLab.clearNode(chartStatus);
      chartMethod.appendChild(HttpLab.createEl('p', { className: 'muted small', text: message }));
      chartStatus.appendChild(HttpLab.createEl('p', { className: 'muted small', text: message }));
      HttpLab.clearNode(logsTbody);
      const tr = document.createElement('tr');
      tr.appendChild(HttpLab.createEl('td', { className: 'muted', text: message, attrs: { colspan: '6' } }));
      logsTbody.appendChild(tr);
      prevBtn.disabled = true;
      nextBtn.disabled = true;
    }

    function buildFilterQuery(page) {
      const params = new URLSearchParams();
      if (page) params.set('page', String(page));
      if (filterMethod && filterMethod.value) params.set('method', filterMethod.value);
      if (filterStatus && filterStatus.value.trim()) params.set('status_code', filterStatus.value.trim());
      const qs = params.toString();
      return qs ? '?' + qs : '';
    }

    async function loadDashboard(page) {
      currentPage = page || 1;
      const tokens = HttpLab.getTokens();
      if (!tokens.access) {
        resetUnavailable('Chưa đăng nhập (HTTP 401).');
        HttpLab.showAlert(alertBox, 'warning', 'HTTP 401: Cần đăng nhập bằng tài khoản quản trị (is_staff=true) để xem Dashboard.');
        return;
      }

      try {
        const results = await Promise.all([
          HttpLab.apiRequest('/api/monitoring/stats/', { method: 'GET' }),
          HttpLab.apiRequest('/api/monitoring/logs/' + buildFilterQuery(currentPage), { method: 'GET' }),
        ]);
        const statsRes = results[0];
        const logsRes = results[1];

        if (statsRes.status !== 200 || logsRes.status !== 200) {
          const failed = statsRes.status !== 200 ? statsRes : logsRes;
          resetUnavailable('Không truy cập được dữ liệu (HTTP ' + failed.status + ').');
          HttpLab.showAlert(alertBox, 'danger', HttpLab.formatApiError(failed.status, failed.data));
          return;
        }

        const stats = statsRes.data || {};
        const logs = logsRes.data || {};
        const total = stats.count || 0;
        const avgMs = typeof stats.average_duration_ms === 'number' ? stats.average_duration_ms.toFixed(2) : '0.00';

        kpiCount.textContent = total;
        kpiAvg.textContent = avgMs + ' ms';
        kpiMethods.textContent = Array.isArray(stats.by_method) ? stats.by_method.length : 0;
        kpiStatuses.textContent = Array.isArray(stats.by_status) ? stats.by_status.length : 0;

        renderBars(chartMethod, stats.by_method || [], 'method', total, false);
        renderBars(chartStatus, stats.by_status || [], 'status_code', total, true);
        renderLogsTable(logs);

        pageInfo.textContent = 'Trang ' + currentPage + ' — Tổng nhật ký: ' + (logs.count || 0);
        prevBtn.disabled = !logs.previous;
        nextBtn.disabled = !logs.next;

        HttpLab.showAlert(alertBox, 'info', 'Đã cập nhật dữ liệu thật từ máy chủ (stats: ' + statsRes.durationMs + ' ms, logs: ' + logsRes.durationMs + ' ms).');
      } catch (err) {
        resetUnavailable('Lỗi kết nối.');
        HttpLab.showAlert(alertBox, 'danger', 'Lỗi kết nối: ' + err.message);
      }
    }

    refreshBtn.addEventListener('click', function () {
      loadDashboard(currentPage);
    });
    if (filterBtn) {
      filterBtn.addEventListener('click', function () {
        loadDashboard(1);
      });
    }
    if (exportBtn) {
      exportBtn.addEventListener('click', async function () {
        const tokens = HttpLab.getTokens();
        if (!tokens.access) {
          HttpLab.showAlert(alertBox, 'warning', 'HTTP 401: Cần đăng nhập bằng tài khoản Admin để xuất CSV.');
          return;
        }
        try {
          const res = await HttpLab.apiRequest('/api/monitoring/logs/export/' + buildFilterQuery(null), {
            method: 'GET',
            headers: { Accept: 'text/csv' },
          });
          if (res.status === 200) {
            const blob = new Blob([res.rawText], { type: 'text/csv;charset=utf-8;' });
            const url = URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.download = 'http_logs.csv';
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            URL.revokeObjectURL(url);
            HttpLab.showAlert(alertBox, 'success', 'Đã xuất tệp http_logs.csv (' + res.durationMs + ' ms).');
          } else {
            HttpLab.showAlert(alertBox, 'danger', HttpLab.formatApiError(res.status, res.data));
          }
        } catch (err) {
          HttpLab.showAlert(alertBox, 'danger', 'Lỗi khi xuất CSV: ' + err.message);
        }
      });
    }
    prevBtn.addEventListener('click', function () {
      if (currentPage > 1) loadDashboard(currentPage - 1);
    });
    nextBtn.addEventListener('click', function () {
      loadDashboard(currentPage + 1);
    });

    window.onHttpLabLogout = function () {
      loadDashboard(1);
    };
    loadDashboard(1);
  });
})();
