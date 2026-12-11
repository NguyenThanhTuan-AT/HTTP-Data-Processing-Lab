(function () {
  'use strict';
  const el = id => document.getElementById('practice-' + id);
  const topic = document.getElementById('learning-practice').dataset.topic;
  const panel = {practice:'playground', fuzzing:'suite', rate:'suite', access:'suite', stored_xss:'xss', reflected_xss:'xss', history:'history', security_monitor:'monitor'}[topic];
  document.querySelectorAll('[data-practice-panel]').forEach(node => { node.hidden = node.dataset.practicePanel !== panel; });
  document.querySelectorAll('[data-suite]').forEach(node => { node.hidden = node.dataset.suite !== ({access:'security'}[topic] || topic); });
  document.querySelectorAll('[data-xss]').forEach(node => { node.hidden = node.dataset.xss !== (topic === 'stored_xss' ? 'stored' : 'reflected'); });
  if (topic !== 'security_monitor') document.getElementById('practice-admin').removeAttribute('data-auth-nav');
  el('stored').hidden = topic !== 'stored_xss';
  const suiteDescription = document.querySelector('[data-suite-description]');
  if (suiteDescription) suiteDescription.hidden = true;
  const methodHelp = {GET:'Đọc dữ liệu; không cần body.',POST:'Tạo dữ liệu (data) hoặc kiểm tra JSON (validate).',PUT:'Thay toàn bộ: cần name và quantity.',PATCH:'Sửa một phần: chỉ gửi trường cần thay đổi.',DELETE:'Xóa bản ghi giả riêng; không cần body.'};
  const note = document.createElement('p');
  el('method').parentNode.appendChild(note);
  function sample() {
    const method = el('method').value;
    note.textContent = methodHelp[method];
    el('body').value = ['GET','DELETE'].includes(method) ? '' : method === 'PATCH' ? '{"quantity":2}' : '{"name":"Demo student","quantity":1}';
  }
  el('method').addEventListener('change', sample);
  el('target').addEventListener('change', () => {
    const target = el('target').value;
    el('method').value = target.endsWith('/validate/') ? 'POST' : 'GET'; sample();
  });
  sample();
  let busy = false;
  let historyRows = [];
  function table(id, headers, rows) {
    const host = el(id);
    host.replaceChildren();
    const table = document.createElement('table'); table.className = 'data-table';
    const head = document.createElement('thead');
    const hr = document.createElement('tr');
    headers.forEach(value => { const th = document.createElement('th'); th.scope = 'col'; th.textContent = value; hr.appendChild(th); });
    head.appendChild(hr); table.appendChild(head);
    const body = document.createElement('tbody');
    rows.forEach(values => { const tr = document.createElement('tr'); values.forEach(value => {
      const td = document.createElement('td'); td.textContent = String(value); tr.appendChild(td);
    }); body.appendChild(tr); });
    table.appendChild(body); host.appendChild(table);
  }
  const verdict = passed => passed === true ? 'PASS' : passed === false ? 'FAIL' : 'Chưa đánh giá';

  function renderHistory() {
    const kind = el('filter-kind').value;
    const result = el('filter-result').value;
    const rows = historyRows.filter(row => (!kind || row.kind === kind) && (!result ||
      (result === 'pass' ? row.passed === true : result === 'fail' ? row.passed === false : row.status_code >= 400 && row.status_code < 500)));
    table('history-table', ['Thời điểm', 'Loại', 'Method', 'Endpoint', 'HTTP', 'ms', 'Kết quả'], rows.map(row => [new Date(row.created_at).toLocaleString('vi-VN'), row.kind, row.method, row.target, row.status_code, row.duration_ms, verdict(row.passed)]));
    el('history').textContent = rows.length ? JSON.stringify(rows, null, 2) : 'Không có kết quả phù hợp.';
  }
  el('filter-kind').addEventListener('change', renderHistory);
  el('filter-result').addEventListener('change', renderHistory);
  async function call(path, body) {
    const result = await HttpLab.apiRequest('/api/practice/' + path + '/',
      body === undefined ? {} : {method: 'POST', body: body});
    if (!result.ok) throw new Error(JSON.stringify(result.data || result.rawText));
    return result.data;
  }
  async function history() {
    historyRows = await call('history'); renderHistory();
  }
  let challenge = null;
  let observed = {};
  window.addEventListener('message', event => {
    const data = event.data;
    if (panel !== 'xss') return;
    const side = event.source === el('preview').contentWindow ? 'before' :
      event.source === el('protected').contentWindow ? 'after' : null;
    if (!side || event.origin !== 'null' || !data || data.lab !== 'xss-demo' ||
        !challenge || data.challenge !== challenge || typeof data.executed !== 'boolean') return;
    observed[side] = data.executed;
    el('verification').textContent = 'Trước phòng vệ: ' + (observed.before === undefined ? 'đang chờ' : observed.before ? 'script đã chạy' : 'script không chạy') +
      ' · Sau escape: ' + (observed.after === undefined ? 'đang chờ' : observed.after ? 'script đã chạy' : 'script không chạy') +
      ' · ' + (observed.before === undefined || observed.after === undefined ? 'CHỜ' : observed.before && !observed.after ? 'PASS' : 'FAIL');
  });
  function preview(result) {
    el('xss').textContent = JSON.stringify({mode: result.mode, stored_marker: result.stored_marker,
      payload: result.payload, escaped: result.escaped, expected: result.expected}, null, 2);
    challenge = result.challenge || null;
    observed = {};
    el('verification').textContent = challenge ? 'Đang kiểm chứng trong hai khung cô lập…' : 'Chưa có stored demo trong phiên này.';
    el('preview').srcdoc = result.before_document || '';
    el('protected').srcdoc = result.after_document || '';
  }
  async function run(action) {
    if (busy) return;
    busy = true;
    el('alert').textContent = 'Đang xử lý…';
    document.querySelectorAll('main button').forEach(b => { b.disabled = true; });
    try { await action(); if (topic === 'history') await history(); el('alert').textContent = 'Đã xử lý.'; }
    catch (error) { el('alert').textContent = 'Không thể xử lý: ' + error.message; }
    finally {
      busy = false;
      document.querySelectorAll('main button').forEach(b => { b.disabled = false; });
    }
  }
  el('form').addEventListener('submit', event => {
    event.preventDefault();
    run(async () => {
      const result = await call('execute', {target: el('target').value, method: el('method').value,
        body: el('body').value, headers: JSON.parse(el('headers').value),
        query: el('query').value, auth: el('auth').value});
      el('response').textContent = 'Status: ' + result.status + ' · Thời gian: ' + result.time_ms + ' ms\nHeaders mô tả phản hồi; Body chứa dữ liệu hoặc chi tiết lỗi.\n' + JSON.stringify(result, null, 2);
    });
  });
  document.querySelectorAll('[data-suite]').forEach(button => button.addEventListener('click', () => run(async () => {
    const result = await call('suite', {kind: button.dataset.suite});
    el('suite-summary').textContent = result.count + ' ca · ' + verdict(result.passed) + ' — Actual là mã HTTP thực nhận.';
    const labels = {'Malformed JSON':'JSON sai cú pháp','Missing required name':'Thiếu trường name','Wrong type':'Sai kiểu quantity','Negative boundary':'quantity âm','Upper boundary':'quantity vượt 1000','Unsupported media':'Content-Type không hỗ trợ','Missing credentials':'Thiếu xác thực','Invalid JWT':'JWT không hợp lệ','Current identity':'Danh tính hiện tại','Backend staff permission':'Kiểm tra quyền Admin'};
    table('suite-table', ['Ca kiểm thử','Expected (mong đợi)','Actual (thực tế)','Kết quả','ms'], result.results.map(row => [labels[row.case] || row.case.replace('Bounded request','Yêu cầu số'), row.expected, row.status, verdict(row.passed), row.time_ms]));
    el('suite').textContent = JSON.stringify(result, null, 2);
  })));
  document.querySelectorAll('[data-xss]').forEach(button => button.addEventListener('click', () => run(async () => {
    const result = await call('xss', {mode: button.dataset.xss});
    preview(result);
  })));
  el('stored').addEventListener('click', () => run(async () => {
    preview(await call('xss'));
  }));
  el('refresh').addEventListener('click', () => run(history));
  el('monitor').addEventListener('click', () => run(async () => {
    el('monitoring').textContent = JSON.stringify(await call('monitoring'), null, 2);
  }));
  if (topic === 'history') history().catch(error => { el('alert').textContent = error.message; });
})();
