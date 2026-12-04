(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    const alertBox = document.getElementById('lab-alert');
    const form = document.getElementById('lab-entry-form');
    const aliasInput = document.getElementById('lab-alias');
    const contentInput = document.getElementById('lab-content');
    const submitBtn = document.getElementById('lab-submit-btn');
    const resetBtn = document.getElementById('lab-reset-btn');
    const presetImgBtn = document.getElementById('lab-preset-img-btn');
    const presetScriptBtn = document.getElementById('lab-preset-script-btn');
    const entriesList = document.getElementById('lab-entries-list');
    const safeBtn = document.getElementById('lab-mode-safe-btn');
    const unsafeBtn = document.getElementById('lab-mode-unsafe-btn');
    const modeNote = document.getElementById('lab-mode-note');
    const previewFrame = document.getElementById('lab-preview-frame');

    let currentMode = 'safe';

    function reloadFrame() {
      const cacheBust = '&t=' + Date.now();
      if (currentMode === 'unsafe') {
        previewFrame.src = '/lab/render/?mode=unsafe&confirm=local' + cacheBust;
        modeNote.textContent = 'Đang tải /lab/render/?mode=unsafe&confirm=local (chỉ chạy từ 127.0.0.1/localhost) để quan sát payload thực thi trên biến giả lập.';
      } else {
        previewFrame.src = '/lab/render/?mode=safe' + cacheBust;
        modeNote.textContent = 'Đang tải /lab/render/?mode=safe — Django auto-escaping + CSP ngăn toàn bộ script thực thi.';
      }
    }

    function renderEntries(items) {
      HttpLab.clearNode(entriesList);
      if (!Array.isArray(items) || items.length === 0) {
        entriesList.appendChild(HttpLab.createEl('p', { className: 'muted', text: 'Chưa có bản ghi nào.' }));
        return;
      }

      items.forEach(function (entry) {
        const box = HttpLab.createEl('div', {
          attrs: { style: 'padding: 8px 10px; border: 1px solid var(--border); border-radius: 4px; background: var(--bg-subtle);' },
        });
        const header = HttpLab.createEl('div', { className: 'form-row', attrs: { style: 'margin-bottom: 4px;' } });
        header.appendChild(HttpLab.createEl('strong', { text: entry.author_alias }));
        header.appendChild(HttpLab.createEl('span', {
          className: entry.has_html_markup ? 'badge badge-4xx' : 'badge badge-2xx',
          text: entry.has_html_markup ? 'Có thẻ HTML/Script' : 'Văn bản sạch',
        }));
        box.appendChild(header);
        box.appendChild(HttpLab.createEl('div', { className: 'mono small', text: entry.content }));
        entriesList.appendChild(box);
      });
    }

    async function loadEntries() {
      const tokens = HttpLab.getTokens();
      if (!tokens.access) {
        HttpLab.clearNode(entriesList);
        entriesList.appendChild(HttpLab.createEl('p', { className: 'muted', text: 'Chưa đăng nhập (HTTP 401).' }));
        HttpLab.showAlert(alertBox, 'warning', 'HTTP 401: Vui lòng đăng nhập bằng tài khoản Admin (is_staff=true) để thao tác Security Lab.');
        return;
      }

      try {
        const res = await HttpLab.apiRequest('/lab/entries/', { method: 'GET' });
        if (res.status === 200 && res.data) {
          renderEntries(res.data.results || []);
          HttpLab.showAlert(alertBox, 'info', 'Đã tải ' + (res.data.count || 0) + ' bản ghi giả lập từ Security Lab.');
        } else {
          HttpLab.clearNode(entriesList);
          entriesList.appendChild(HttpLab.createEl('p', { className: 'muted', text: 'Không có quyền Admin (HTTP ' + res.status + ').' }));
          HttpLab.showAlert(alertBox, 'danger', HttpLab.formatApiError(res.status, res.data));
        }
      } catch (err) {
        HttpLab.showAlert(alertBox, 'danger', 'Lỗi kết nối: ' + err.message);
      }
    }

    presetImgBtn.addEventListener('click', function () {
      contentInput.value = '<img src=x onerror="document.getElementById(\'xss-indicator\').textContent=\'CẢNH BÁO: Stored-XSS đã thực thi và đọc biến giả: \' + window.DEMO_SIMULATED_SESSION">';
    });

    presetScriptBtn.addEventListener('click', function () {
      contentInput.value = '<script>document.getElementById("xss-indicator").textContent="CẢNH BÁO: Thẻ <script> đã thực thi trong sandbox!";</' + 'script>';
    });

    safeBtn.addEventListener('click', function () {
      currentMode = 'safe';
      safeBtn.classList.add('active');
      unsafeBtn.classList.remove('active');
      reloadFrame();
    });

    unsafeBtn.addEventListener('click', function () {
      currentMode = 'unsafe';
      unsafeBtn.classList.add('active');
      safeBtn.classList.remove('active');
      reloadFrame();
    });

    form.addEventListener('submit', async function (event) {
      event.preventDefault();
      submitBtn.disabled = true;
      try {
        const res = await HttpLab.apiRequest('/lab/entries/', {
          method: 'POST',
          body: {
            author_alias: aliasInput.value.trim(),
            content: contentInput.value,
          },
        });
        if (res.status === 201) {
          HttpLab.showAlert(alertBox, 'success', 'Đã lưu bản ghi giả lập mới. Hãy quan sát khung xem trước bên phải ở cả hai chế độ!');
          contentInput.value = '';
          await loadEntries();
          reloadFrame();
        } else {
          HttpLab.showAlert(alertBox, 'danger', HttpLab.formatApiError(res.status, res.data));
        }
      } catch (err) {
        HttpLab.showAlert(alertBox, 'danger', 'Lỗi kết nối: ' + err.message);
      } finally {
        submitBtn.disabled = false;
      }
    });

    resetBtn.addEventListener('click', async function () {
      resetBtn.disabled = true;
      try {
        const res = await HttpLab.apiRequest('/lab/reset/', { method: 'POST', body: {} });
        if (res.status === 200) {
          HttpLab.showAlert(alertBox, 'success', 'Đã khôi phục dữ liệu giả lập sạch.');
          await loadEntries();
          reloadFrame();
        } else {
          HttpLab.showAlert(alertBox, 'danger', HttpLab.formatApiError(res.status, res.data));
        }
      } catch (err) {
        HttpLab.showAlert(alertBox, 'danger', 'Lỗi kết nối: ' + err.message);
      } finally {
        resetBtn.disabled = false;
      }
    });

    window.onHttpLabLogout = loadEntries;
    loadEntries();
  });
})();
