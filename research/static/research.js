'use strict';
const $ = id => document.getElementById(id);
const api = '/api/research/';
const results = [];
const groupLabel = code => ({TN01:'Methods, CRUD và query',TN02:'Kiểm tra dữ liệu JSON',TN03:'Định dạng và nén dữ liệu',TN04:'Bảo mật HTTP'}[code] || code);
function validateHeaders(headers) {
  if (!headers || Array.isArray(headers) || typeof headers !== 'object')
    throw Error('Headers phải là JSON object, ví dụ {"Content-Type":"application/json"}; không dùng mảng, null, số hoặc chuỗi.');
  const seen = new Set();
  for (const [key, value] of Object.entries(headers)) {
    if (!/^(content-type|authorization|x-lab-note|if-none-match|prefer)$/i.test(key))
      throw Error('Tên header không được hỗ trợ hoặc gõ sai. Chỉ dùng Content-Type, Authorization, X-Lab-Note, If-None-Match, Prefer; không thêm khoảng trắng trong tên.');
    if (seen.has(key.toLowerCase())) throw Error('Một header bị lặp với cách viết hoa/thường khác nhau. Chỉ giữ một tên cho mỗi header.');
    seen.add(key.toLowerCase());
    if (typeof value !== 'string') throw Error('Giá trị của mỗi header phải là chuỗi trong dấu nháy kép, kể cả khi để rỗng.');
    if (/[\x00-\x1f\x7f]/.test(value)) throw Error('Giá trị header không được chứa ký tự điều khiển hoặc xuống dòng.');
    if (/[^\x00-\xff]/.test(value)) throw Error('Giá trị header chứa ký tự trình duyệt không gửi được. Dùng chữ không dấu trong header; đặt nội dung tiếng Việt trong body hoặc query.');
  }
  return headers;
}
function parseHeadersInput() {
  const raw = $('headers').value.trim();
  if (!raw) return {};
  let headers;
  try { headers = JSON.parse(raw); }
  catch { throw Error('Headers sai cú pháp JSON. Kiểm tra dấu nháy kép, dấu hai chấm, dấu phẩy và cặp ngoặc {}; không đặt dấu phẩy sau phần tử cuối.'); }
  return validateHeaders(headers);
}
function updateHeaderFeedback() {
  try {
    const headers = parseHeadersInput();
    $('headers').setAttribute('aria-invalid', 'false');
    $('headers-feedback').className = 'hint';
    let note = Object.keys(headers).length ? '' : 'Ô trống: không thêm header tùy chỉnh.';
    if (['POST','PUT','PATCH'].includes($('method').value) && !Object.keys(headers).some(k=>k.toLowerCase()==='content-type'))
      note += ' Chưa khai báo Content-Type: application/json; body dạng chuỗi có thể được trình duyệt gửi là text/plain và API trả 415.';
    $('headers-feedback').textContent = note;
    return headers;
  } catch (err) {
    $('headers').setAttribute('aria-invalid', 'true');
    $('headers-feedback').className = 'hint feedback-error';
    $('headers-feedback').textContent = err.message;
    return null;
  }
}
function updateBodyFeedback() {
  const field = $('body'), note = $('body-note');
  field.setAttribute('aria-invalid', 'false');note.className = 'hint';
  if (field.disabled) {note.textContent = `${$('method').value} không gửi request body; ô này được tạm khóa.`;return;}
  let message = '';
  let invalid = false;
  if (!field.value.trim()) {message = 'Request body đang trống. Vẫn có thể gửi để xem server xử lý dữ liệu rỗng.';invalid = true;}
  else {try {JSON.parse(field.value);} catch {invalid = true;message = 'Request body sai cú pháp JSON. Kiểm tra dấu nháy kép, dấu hai chấm, dấu phẩy và cặp ngoặc {}; không đặt dấu phẩy sau phần tử cuối.';}}
  field.setAttribute('aria-invalid', String(invalid));note.className = invalid ? 'hint feedback-error' : 'hint';note.textContent = message;
}
function setRequestStatus(message, kind='') {
  $('request-status').textContent = message;
  $('request-status').className = 'request-status' + (kind ? ' feedback-'+kind : '');
}
$('headers').addEventListener('input', ()=>{setRequestStatus('');updateHeaderFeedback();});
['endpoint','body'].forEach(id=>$(id).addEventListener('input',()=>setRequestStatus('')));
$('body').addEventListener('input',updateBodyFeedback);
let inspectorResponse = null;
let inspectorRequest = null;
const httpReason = {200:'OK',201:'Created',204:'No Content',304:'Not Modified',400:'Bad Request',401:'Unauthorized',403:'Forbidden',404:'Not Found',405:'Method Not Allowed',409:'Conflict',413:'Payload Too Large',415:'Unsupported Media Type',429:'Too Many Requests',500:'Internal Server Error'};
function updateInspectorBadge(status) {
  const badge = $('inspector-badge');
  if (!badge) return;
  if (!status) { badge.hidden = true; badge.textContent = ''; badge.className = 'inspector-badge'; return; }
  badge.hidden = false;
  badge.textContent = String(status);
  badge.className = 'inspector-badge ' + (status < 300 ? 'status-ok' : status < 400 ? 'status-warn' : 'status-err');
}
function renderRequestView() {
  if (!inspectorRequest) return;
  const rawMode = Boolean($('raw-http-toggle')?.checked);
  if ($('request-view-title')) $('request-view-title').textContent = rawMode ? 'Request đã gửi · Raw HTTP/1.1' : 'Request đã gửi';
  if (rawMode) {
    const reqTarget = inspectorRequest.path + (inspectorRequest.query ? '?[redacted]' : '');
    const host = (typeof location !== 'undefined' && location.host) ? location.host : '127.0.0.1:8000';
    const hdrLines = [`Host: ${host}`, ...Object.entries(inspectorRequest.headers_configured || {}).map(([k, v]) => `${k}: ${v}`)];
    const bodyText = inspectorRequest.body !== null && inspectorRequest.body !== undefined ? '\n\n' + inspectorRequest.body : '';
    $('request-view').textContent = `${inspectorRequest.method} ${reqTarget} HTTP/1.1\n${hdrLines.join('\n')}${bodyText}`;
  } else {
    $('request-view').textContent = inspectorRequest.structuredJson;
    resizeJSONDisplay($('request-view'));
  }
}
function renderResponseHeaders() {
  if (!inspectorResponse || !inspectorResponse.headers) return;
  const rawMode = Boolean($('raw-http-toggle')?.checked);
  const lines = Object.entries(inspectorResponse.headers).map(([key, value]) => `${key}: ${value}`).join('\n');
  if (rawMode) {
    const reason = httpReason[inspectorResponse.status] || '';
    $('response-headers').textContent = `HTTP/1.1 ${inspectorResponse.status}${reason ? ' ' + reason : ''}\n${lines}`;
  } else {
    $('response-headers').textContent = lines;
  }
}
function renderResponseBody() {
  if (!inspectorResponse) return;
  renderResponseHeaders();
  const {text, status, size, contentType, method, path} = inspectorResponse;
  const protectedText = text;
  let displayed = protectedText;
  let formatted = false;
  if ($('pretty-json').checked && /\bjson\b/i.test(contentType) && size) {
    try { JSON.parse(text); displayed = $('response-body').style?.height && $('response-body').getBoundingClientRect().height < 80 ? compactJSON(text) : formatJSON(text); formatted = true; } catch { /* Keep invalid JSON exactly as received. */ }
  }
  $('response-body-title').textContent = formatted ? 'Response body · JSON dễ đọc' : 'Response body nguyên văn';
  $('response-body').textContent = displayed;
  $('response-note').textContent = !size ? 'Body rỗng.' : formatted ? 'Bỏ tích để xem nguyên văn.' : '';
}
$('pretty-json').addEventListener('change', renderResponseBody);
$('raw-http-toggle')?.addEventListener('change', () => { renderRequestView(); renderResponseBody(); });
function formatJSON(text) {
  // Preserve every token, including large integers; only change outside-string whitespace.
  const tokens=text.match(/"(?:\\.|[^"\\])*"|[^\s]/g)||[];
  let out='',depth=0;
  tokens.forEach((token,i)=>{
    if(token==='{'||token==='[') {out+=token;depth++;if(!['}',']'].includes(tokens[i+1]))out+='\n'+'  '.repeat(depth);}
    else if(token==='}'||token===']') {depth--;if(!['{','['].includes(tokens[i-1]))out+='\n'+'  '.repeat(depth);out+=token;}
    else if(token===',')out+=',\n'+'  '.repeat(depth);
    else out+=token===':'?': ':token;
  });
  return out;
}
function resizeJSONEditor(field) {
  relativeEditorWidth(field);
  if (!field.getBoundingClientRect || field.disabled) return;
  const height = field.getBoundingClientRect().height;
  if (!height) return; // Hidden pages do not change the editor's content.
  const expanded = height >= 80;
  field.classList.toggle('json-expanded', expanded);
  if (!field.value.trim()) return;
  try { JSON.parse(field.value); } catch { return; }
  // Keep original tokens: large integers, escapes and strings must not change.
  const displayed = expanded ? formatJSON(field.value)
    : compactJSON(field.value);
  if (displayed !== field.value) {
    const start = field.selectionStart, end = field.selectionEnd;
    field.value = displayed;
    field.scrollLeft = 0;
    field.scrollTop = 0;
    if (document.activeElement === field && field.setSelectionRange)
      field.setSelectionRange(Math.min(start, displayed.length), Math.min(end, displayed.length));
  }
}
function relativeEditorWidth(field) {
  if (!field.style?.width?.endsWith('px') || !field.parentElement?.clientWidth) return;
  const percent = field.getBoundingClientRect().width / field.parentElement.clientWidth * 100;
  field.style.width = Math.min(100, percent).toFixed(3) + '%';
}
function compactJSON(text) {
  return (text.match(/"(?:\\.|[^"\\])*"|[^\s]/g) || []).join('');
}
function resizeJSONDisplay(field) {
  if (!field.style?.height || !field.getBoundingClientRect().height) return;
  try { JSON.parse(field.textContent); } catch { return; }
  field.textContent = field.getBoundingClientRect().height >= 80
    ? formatJSON(field.textContent) : compactJSON(field.textContent);
}
function formatJSONEditors() {
  ['headers','body','json-body'].forEach(id => resizeJSONEditor($(id)));
}
if (typeof ResizeObserver !== 'undefined') {
  const editorResize = new ResizeObserver(entries => {
    entries.forEach(({target}) => resizeJSONEditor(target));
  });
  ['headers','body','json-body'].forEach(id => {
    const field = $(id);
    editorResize.observe(field);
    field.addEventListener('blur', () => resizeJSONEditor(field));
  });
  const displayResize = new ResizeObserver(entries => entries.forEach(({target}) => {
    relativeEditorWidth(target);
    if (!target.style.height) return;
    target.classList.add('json-manually-sized');
    if (target.id === 'response-body') renderResponseBody();
    else resizeJSONDisplay(target);
  }));
  ['response-body','request-view'].forEach(id => displayResize.observe($(id)));
}
let itemId = null;
const methodDefaults = {
 GET:{body:'',note:'Đọc danh sách hoặc thêm ID vào đường dẫn. Query: ?q=HTTP&min_quantity=2.'},
 POST:{body:'{"name":"Mẫu HTTP","quantity":2}',note:'Tạo tại /api/research/items/. Body: name (1–80 ký tự), quantity (số nguyên 0–1000).'},
 PUT:{body:'{"name":"Mẫu HTTP đã sửa","quantity":4}',note:'Cập nhật theo ID; gửi đủ name và quantity.'},
 PATCH:{body:'{"quantity":7}',note:'Cập nhật theo ID; gửi trường muốn sửa: name hoặc quantity.'},
 DELETE:{body:'',note:'Xóa theo ID. Mặc định trả 200 OK kèm JSON; thêm ?no_content=1 hoặc header Prefer: return=minimal để nhận 204 No Content.'}
};
function applyMethodDefaults() {
  const method = $('method').value;
  const preset = methodDefaults[method];
  const detail = ['PUT','PATCH','DELETE'].includes(method);
  $('endpoint').value = detail ? `${api}items/${itemId ?? '{id}'}/` : api+'items/';
  $('headers').value = JSON.stringify(['GET','DELETE'].includes(method)
    ? {'X-Lab-Note':'demo'} : {'Content-Type':'application/json','X-Lab-Note':'demo'});
  $('body').value = preset.body;
  $('body').disabled = ['GET','DELETE'].includes(method);
  if ($('body').disabled && $('body').style) {
    $('body').style.height = '';
    $('body').style.width = '';
  }
  $('body').placeholder = $('body').disabled ? `${method} không gửi request body.` : '';
  $('body-note').textContent = $('body').disabled ? `${method} không gửi request body; ô này được tạm khóa.` : 'Gửi JSON nguyên văn. Content-Type phải là application/json.';
  $('method-note').textContent = preset.note + (detail ? (itemId === null
    ? ' Chưa có ID trong phiên: hãy GET danh sách hoặc POST tạo mẫu rồi thay {id} bằng ID thật.'
    : ` Mẫu đang dùng ID ${itemId} đã nhận từ server trong phiên; kiểm tra đúng bản ghi trước khi gửi.`) : '');
  $('notice').textContent = '';
  setRequestStatus('');
  updateHeaderFeedback();
  updateBodyFeedback();
  formatJSONEditors();
}
$('method').addEventListener('change', applyMethodDefaults);
$('request-form').addEventListener('reset', e=>{e.preventDefault();applyMethodDefaults();});
applyMethodDefaults();
const sensitive = /authorization|cookie|token|password|secret|api.?key/i;
function redact(value) {
  if (typeof value==='string') {
    // The raw Headers editor is transported as a JSON string inside the helper body.
    try {const nested=JSON.parse(value);if(nested && typeof nested==='object')return JSON.stringify(redact(nested));} catch { /* Plain text. */ }
    return value.replace(/Bearer\s+[^\s"<>]+/gi,'Bearer [REDACTED]');
  }
  if (Array.isArray(value)) return value.map(redact);
  if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,sensitive.test(k)?'[REDACTED]':redact(v)]));
  return value;
}
function protectText(text) {
  try {const parsed=JSON.parse(text), masked=redact(parsed);if(JSON.stringify(parsed)!==JSON.stringify(masked))return JSON.stringify(masked);}
  catch { /* Non-JSON stays text; mask common credential patterns below. */ }
  return text.replace(/Bearer\s+[^\s"<>]+/gi,'Bearer [REDACTED]')
    .replace(/("(?:password|token|secret|authorization|api[_-]?key)"\s*:\s*")[^"\r\n]*("?)/gi,'$1[REDACTED]$2');
}
function safeBody(text) {return protectText(text);}

function setActiveNav(selector) {
  document.querySelectorAll('aside nav button, aside nav a.nav-link').forEach(item => {
    const active = Boolean(selector && item.matches?.(selector));
    item.classList?.toggle('active', active);
    if (active) item.setAttribute?.('aria-current', item.tagName === 'A' ? 'location' : 'page');
    else item.removeAttribute?.('aria-current');
  });
}
function showPage(name) {
  document.querySelectorAll('.page').forEach(p=>p.hidden=p.id!==name);
  setActiveNav(`button[data-page="${name}"]`);
  if (typeof history !== 'undefined' && typeof location !== 'undefined' && location.hash) {
    history.replaceState(null, '', (location.pathname || '/') + (location.search || ''));
  }
  // Return to the workspace after visiting the journal or guide below it.
  if (typeof window !== 'undefined' && window.scrollTo) window.scrollTo({top:0,behavior:'auto'});
}
document.querySelectorAll('[data-page]').forEach(b=>b.addEventListener('click',()=>showPage(b.dataset.page)));
function clearInspector(message) {
  inspectorResponse = null;
  inspectorRequest = null;
  $('metrics').textContent = message;
  $('request-view').textContent = 'Không có request HTTP mới được xác nhận.';
  $('response-headers').textContent = '';
  $('response-body').textContent = '';
  $('response-body-title').textContent = 'Response body';
  $('response-note').textContent = message;
}
function safeResearchURL(path) {
  // Inspect raw pathname before URL canonicalization can hide dot/encoded segments.
  if(typeof path!=='string' || !path.startsWith('/api/research/') || path.includes('\\') || path.includes('#'))
    throw Error('Bị chặn ở client: chỉ đường dẫn tương đối trong /api/research/. Không có HTTP status từ server.');
  const rawPath=path.split('?')[0];
  if(/[\s%]/.test(rawPath) || rawPath.includes('//') || rawPath.split('/').some(p=>['.','..','admin'].includes(p.toLowerCase())))
    throw Error('Bị chặn ở client: không dùng encoding, backslash hoặc traversal trong đường dẫn. Không có HTTP status từ server.');
  const target=new URL(path,location.origin);
  if(target.origin!==location.origin || !target.pathname.startsWith('/api/research/') || target.pathname!==rawPath || target.username || target.password)
    throw Error('Bị chặn ở client: đường dẫn sau chuẩn hóa vượt phạm vi. Không có HTTP status từ server.');
  return target;
}
async function send(method,path,body=null,headers={}) {
  clearInspector('Đang chuẩn bị yêu cầu; chưa có response HTTP mới.');
  let target;
  try {target=safeResearchURL(path);validateHeaders(headers);}
  catch(err) {clearInspector(err.message);throw err;}
  headers={...headers,'X-Lab-Request':'research'};
  const options={method,headers,credentials:'omit',redirect:'error',cache:'no-store'};
  if(!['GET','DELETE'].includes(method)&&body!==null) options.body=body;
  const redactedHeaders = redact(headers);
  const safeReqBody = options.body !== undefined ? (typeof options.body === 'string' ? safeBody(options.body) : `[binary ${options.body.byteLength ?? options.body.length ?? 0} bytes]`) : null;
  const requestView=JSON.stringify({method,path:target.pathname,query:target.search?'[giá trị query không hiển thị]':'',
    headers_configured:redactedHeaders,browser_headers:'Host, Cookie, Content-Length, Accept-Encoding và các header khác do browser quản lý/không quan sát được',
    body:safeReqBody},null,2);
  inspectorRequest = {method, path:target.pathname, query:target.search, headers_configured:redactedHeaders, body:safeReqBody, structuredJson:requestView};
  renderRequestView();
  $('metrics').textContent=`${method} · Đang gửi yêu cầu…`;
  const start=performance.now();
  let response,bytes;
  try {
    response=await fetch(target,options);
    bytes=new Uint8Array(await response.arrayBuffer());
  } catch(err) {
    clearInspector('Không nhận được response HTTP: lỗi mạng, đọc body hoặc redirect bị từ chối. Không có HTTP status để hiển thị.');
    $('request-view').textContent=requestView+'\nĐã thử gửi; không xác nhận được response.';
    throw Error('Không nhận được response HTTP. Kiểm tra server/kết nối; redirect không được theo.');
  }
  const elapsed=performance.now()-start;
  const text=new TextDecoder().decode(bytes);
  let data;try{data=JSON.parse(text);}catch{data=null;}
  if(target.pathname.startsWith(api+'items/') && response.ok) {
    if(data && Number.isInteger(data.id)) itemId=data.id;
    else if(Array.isArray(data?.items) && data.items.length) itemId=data.items[0].id;
    if(method==='DELETE' && target.pathname===`${api}items/${itemId}/`) itemId=null;
  }
  const rh=Object.fromEntries(response.headers.entries());
  $('metrics').textContent=`${method} · ${response.status} · ${elapsed.toFixed(2)} ms trình duyệt · ${bytes.length} bytes đã giải nén · ${rh['x-lab-server-ms']||'—'} ms server`;
  $('response-headers').textContent=Object.entries(rh).map(([key,value])=>`${key}: ${value}`).join('\n');
  inspectorResponse={text,status:response.status,size:bytes.length,contentType:rh['content-type']||'',method,path:target.pathname,headers:rh};
  updateInspectorBadge(response.status);
  renderResponseBody();
  return {status:response.status,path:target.pathname,data,text,headers:rh,latency_ms:+elapsed.toFixed(3),size_bytes:bytes.length};
}
$('request-form').addEventListener('submit',async e=>{
  e.preventDefault();const button=e.submitter;button.disabled=true;$('notice').textContent='';setRequestStatus('');clearInspector('Đang chuẩn bị yêu cầu; chưa có response HTTP mới.');
  try {
    safeResearchURL($('endpoint').value);
    const headers = updateHeaderFeedback();
    updateBodyFeedback();
    if (headers === null) {
      const r = await send('POST',api+'headers/validate/',JSON.stringify({headers_raw:$('headers').value}),{'Content-Type':'application/json'});
      setRequestStatus('Kiểm tra Headers tại /api/research/headers/validate/; API đích không được gọi.');
      await refreshEvents();return;
    }
    if ($('endpoint').value.includes('{id}')) {clearInspector('Bị chặn ở client: thay {id} bằng ID thật. Không có HTTP status từ server.');setRequestStatus('Thay {id} trong endpoint bằng ID thật từ GET hoặc POST.', 'error');return;}
    const method = $('method').value, path = $('endpoint').value;
    const r = await send(method,path,$('body').value,headers);
    if (typeof loadCrudItems === 'function' && path.startsWith(api + 'items/')) await loadCrudItems();
    await refreshEvents();
  } catch(err) {
    if(err.message.startsWith('Bị chặn ở client:')) clearInspector(err.message);
    setRequestStatus(err.message, 'error');
    if($('response-note').textContent==='Đang chờ response từ server.') {
      $('metrics').textContent='Không nhận được response';
      $('response-note').textContent='Không nhận được response từ server. Kiểm tra kết nối trước khi thử lại.';
    }
  } finally {button.disabled=false;}
});
function addRow(group,name,expected,response,extra=true,note='') {
  const row={group:'TN0'+group,case:name,expected,actual:response.status,passed:response.status===expected&&extra,method:response.method||'',latency_ms:response.latency_ms,size_bytes:response.size_bytes,note};
  results.push(row);return row;
}
function table(group,rows) {
  const holder=$('results-'+group);holder.replaceChildren();const wrap=document.createElement('div');wrap.className='panel table-wrap';const t=document.createElement('table');
  const head=document.createElement('tr');['Ca kiểm chứng','Expected','Actual','Kết quả','ms','Body bytes','Ghi chú'].forEach(v=>{const th=document.createElement('th');th.textContent=v;head.append(th);});t.append(head);
  rows.forEach(r=>{const tr=document.createElement('tr');[r.case,r.expected,r.actual,r.passed?'PASS':'FAIL',r.latency_ms,r.size_bytes,r.note].forEach((v,i)=>{const td=document.createElement('td');td.textContent=v;if(i===3)td.className=r.passed?'pass':'fail';tr.append(td);});t.append(tr);});wrap.append(t);holder.append(wrap);
}
async function call(group,rows,name,method,path,body,expected,check=()=>true,headers={}) {
  const r=await send(method,path,body,{'Content-Type':'application/json',...headers});r.method=method;
  rows.push(addRow(group,name,typeof expected==='function'?expected(r):expected,r,check(r)));return r;
}
async function refreshEvents(){try{const r=await fetch(api+'events/',{credentials:'omit'});if(!r.ok)throw Error('Không đọc được nhật ký.');const rows=await r.json();$('events').replaceChildren();$('monitor-summary').textContent=`${rows.length} request gần nhất · ${rows.filter(x=>x.status>=400).length} phản hồi lỗi · trung bình server ${rows.length?(rows.reduce((n,x)=>n+x.latency_ms,0)/rows.length).toFixed(2):'—'} ms (cả response lỗi)`;rows.slice(0,30).forEach(row=>{const tr=document.createElement('tr');[row.method,row.path,row.status,row.latency_ms,row.size_bytes].forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td);});$('events').append(tr);});}catch(err){$('notice').textContent=err.message;}}
$('refresh-events').addEventListener('click',refreshEvents);
$('export-results').addEventListener('click',()=>{const keys=['group','case','expected','actual','passed','method','latency_ms','size_bytes','note'];const cell=v=>'"'+String(v??'').replaceAll('"','""')+'"';const csv='\ufeff'+[keys,...results.map(r=>keys.map(k=>k==='group'?groupLabel(r[k]):r[k]))].map(r=>r.map(cell).join(',')).join('\r\n');const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='http-experiments.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
refreshEvents();

async function loadCrudItems() {
  const tbody = $('crud-items');
  if (!tbody) return;
  try {
    const r = await fetch(api + 'items/', {credentials: 'omit', cache: 'no-store'});
    if (!r.ok) return;
    const data = await r.json();
    const list = Array.isArray(data?.items) ? data.items : [];
    if ($('crud-items-count')) $('crud-items-count').textContent = `· ${list.length} bản ghi`;
    tbody.replaceChildren();
    if (!list.length) {
      const tr = document.createElement('tr'), td = document.createElement('td');
      td.colSpan = 4; td.textContent = 'Chưa có bản ghi nào. Hãy chọn POST phía trên để tạo bản ghi đầu tiên.';
      tr.append(td); tbody.append(tr); return;
    }
    list.forEach(item => {
      const tr = document.createElement('tr');
      [item.id, item.name, item.quantity].forEach(val => {
        const td = document.createElement('td'); td.textContent = val; tr.append(td);
      });
      const tdAct = document.createElement('td');
      const wrap = document.createElement('div'); wrap.className = 'crud-row-actions';
      [['GET', 'Xem'], ['PATCH', 'Sửa'], ['DELETE', 'Xóa']].forEach(([m, label]) => {
        const btn = document.createElement('button');
        btn.type = 'button'; btn.textContent = `${label} (${m})`;
        btn.addEventListener('click', () => {
          itemId = item.id;
          $('method').value = m;
          applyMethodDefaults();
          $('endpoint').value = `${api}items/${item.id}/`;
          if (m === 'PATCH') $('body').value = JSON.stringify({quantity: item.quantity + 1});
          updateHeaderFeedback(); updateBodyFeedback(); formatJSONEditors();
          setRequestStatus(`Đã điền nhanh ${m} cho bản ghi #${item.id} (${item.name}). Bấm "Gửi yêu cầu" để thực thi.`);
        });
        wrap.append(btn);
      });
      tdAct.append(wrap); tr.append(tdAct); tbody.append(tr);
    });
  } catch { /* Non-fatal helper refresh. */ }
}
$('crud-refresh')?.addEventListener('click', loadCrudItems);
document.querySelectorAll('[data-page="workbench"]').forEach(b => b.addEventListener('click', loadCrudItems));

// A single Inspector is placed in the shared workspace directly by the template.

const samples={valid:'{"name":"Mẫu JSON","quantity":2}',malformed:'{"name":"Mẫu JSON",',type:'{"name":"Mẫu JSON","quantity":"abc"}',missing:'{"name":"Mẫu JSON"}'};
$('json-sample').addEventListener('change',()=>{$('json-body').value=samples[$('json-sample').value];resizeJSONEditor($('json-body'));});
$('json-form').addEventListener('reset',()=>{setTimeout(()=>{$('json-body').value=samples.valid;resizeJSONEditor($('json-body'));},0);});
$('json-form').addEventListener('submit',async e=>{
  e.preventDefault();const b=e.submitter;b.disabled=true;
  const rawBody=$('json-body').value;
  try{
    const before=(await send('GET',api+'items/')).data.items;
    const r=await send('POST',api+'items/',rawBody,{'Content-Type':'application/json'});
    // Capture the request result before the verification GET updates the inspector.
    const snapshot=['metrics','request-view','response-headers','response-body','response-note'].map(id=>[id,$(id).textContent]);
    const postResponse = inspectorResponse;
    const after=(await send('GET',api+'items/')).data.items;
    snapshot.forEach(([id,text])=>{$(id).textContent=text;});
    inspectorResponse = postResponse;
    renderResponseBody();
    const unchanged=JSON.stringify(before)===JSON.stringify(after);
    $('json-verdict').textContent=`Đối chiếu Item: ${before.length} → ${after.length}; ${unchanged?'không thay đổi':'có thay đổi'}.`;
    results.push({group:'TN02',case:'Body tự nhập',expected:'201 hoặc lỗi backend',actual:r.status,passed:r.status===201||unchanged,latency_ms:r.latency_ms,size_bytes:r.size_bytes,note:unchanged?'DB không đổi':'DB thay đổi'});
    await refreshEvents();
  }catch(err){$('notice').textContent=err.message;}finally{b.disabled=false;}
});
const measurements=[];
const datasetSlots=[
  {key:'json:identity',rep:'json',enc:'identity',label:'JSON · Không nén'},
  {key:'json:gzip',rep:'json',enc:'gzip',label:'JSON · GZip'},
  {key:'csv:identity',rep:'csv',enc:'identity',label:'CSV · Không nén'},
  {key:'csv:gzip',rep:'csv',enc:'gzip',label:'CSV · GZip'}
];
function formatBytesShort(bytes){
  if(bytes>=1024)return (bytes/1024).toFixed(bytes>=10240?1:2)+' KB';
  return bytes+' B';
}
function svgEl(tag,attrs={}){
  const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [k,v] of Object.entries(attrs))node.setAttribute(k,String(v));
  return node;
}
function renderDatasetChart(datasetSig){
  const holder=$('dataset-chart');
  if(!holder)return;
  const latestBySlot=new Map();
  let meta=null;
  for(const item of measurements){
    if(item.datasetSig!==datasetSig)continue;
    latestBySlot.set(item.slotKey,item);
    meta=item;
  }
  if(!latestBySlot.size){holder.hidden=true;holder.replaceChildren();return;}
  holder.hidden=false;
  holder.replaceChildren();
  const header=document.createElement('div');
  header.className='chart-header';
  const title=document.createElement('span');
  title.className='chart-title';
  title.textContent=`So sánh kích thước truyền tải · ${meta.count} bản ghi (${meta.name})`;
  const legend=document.createElement('span');
  legend.className='chart-legend';
  [['chart-dot-raw','Không nén'],['chart-dot-gzip','GZip (đã nén)']].forEach(([cls,text])=>{
    const item=document.createElement('span');item.className='chart-legend-item';
    const dot=document.createElement('span');dot.className='chart-dot '+cls;
    item.append(dot,document.createTextNode(text));legend.append(item);
  });
  header.append(title,legend);
  holder.append(header);

  const maxBytes=Math.max(1,...[...latestBySlot.values()].flatMap(x=>[x.raw,x.encoded]));
  const labelW=126,plotW=340,rightW=174,totalW=labelW+plotW+rightW;
  const rowH=38,topPad=10,axisH=24,totalH=topPad+datasetSlots.length*rowH+axisH;
  const svg=svgEl('svg',{viewBox:`0 0 ${totalW} ${totalH}`,role:'img','aria-label':'Biểu đồ so sánh kích thước JSON và CSV trước và sau nén GZip'});

  for(let i=0;i<=4;i++){
    const frac=i/4,x=labelW+plotW*frac,val=Math.round(maxBytes*frac);
    svg.append(svgEl('line',{x1:x,y1:topPad,x2:x,y2:topPad+datasetSlots.length*rowH-6,class:'chart-grid-line'}));
    const tick=svgEl('text',{x,y:totalH-6,'text-anchor':i===0?'start':i===4?'end':'middle',class:'chart-axis-text'});
    tick.textContent=formatBytesShort(val);
    svg.append(tick);
  }

  datasetSlots.forEach((slot,index)=>{
    const y=topPad+index*rowH;
    const barY=y+6,barH=22;
    const label=svgEl('text',{x:labelW-10,y:barY+15,'text-anchor':'end',class:'chart-row-label'});
    label.textContent=slot.label;
    svg.append(label);
    svg.append(svgEl('rect',{x:labelW,y:barY,width:plotW,height:barH,rx:4,class:'chart-track'}));
    const item=latestBySlot.get(slot.key);
    if(!item){
      const empty=svgEl('text',{x:labelW+plotW+10,y:barY+15,class:'chart-val-empty'});
      empty.textContent='Chưa đo';
      svg.append(empty);
      return;
    }
    const rawW=Math.max(3,Math.round(item.raw/maxBytes*plotW));
    const encW=Math.max(3,Math.round(item.encoded/maxBytes*plotW));
    if(slot.enc==='gzip'){
      svg.append(svgEl('rect',{x:labelW,y:barY,width:rawW,height:barH,rx:4,class:'chart-ghost-raw'}));
      const bar=svgEl('rect',{x:labelW,y:barY,width:encW,height:barH,rx:4,class:'chart-bar-gzip'});
      const tip=svgEl('title');tip.textContent=`${slot.label}: ${item.encoded} B sau nén / ${item.raw} B gốc (tiết kiệm ${item.savedPct.toFixed(1)}%) · ${item.latency_ms} ms`;
      bar.append(tip);svg.append(bar);
      const val=svgEl('text',{x:labelW+plotW+10,y:barY+15,class:'chart-val-saved'});
      val.textContent=`${item.encoded.toLocaleString('en-US')} B (−${item.savedPct.toFixed(1)}%)`;
      svg.append(val);
    }else{
      const bar=svgEl('rect',{x:labelW,y:barY,width:encW,height:barH,rx:4,class:'chart-bar-raw'});
      const tip=svgEl('title');tip.textContent=`${slot.label}: ${item.encoded} B · ${item.latency_ms} ms`;
      bar.append(tip);svg.append(bar);
      const val=svgEl('text',{x:labelW+plotW+10,y:barY+15,class:'chart-val-text'});
      val.textContent=`${item.encoded.toLocaleString('en-US')} B · ${item.latency_ms} ms`;
      svg.append(val);
    }
  });
  holder.append(svg);
}
function renderDatasetTable(){
  const holder=$('dataset-results');holder.replaceChildren();
  const t=document.createElement('table');
  for(const values of [['Cấu hình dataset / định dạng','Entity / decoded / tiết kiệm','Latency ms'],...measurements.map(x=>{const q=new URLSearchParams(x.case);return [q.get('count')+' hàng · '+q.get('name')+' · quantity '+q.get('quantity')+' · '+q.get('representation').toUpperCase()+' · '+(q.get('encoding')==='gzip'?'GZip':'Không nén'),x.note,x.latency_ms];})]){const tr=document.createElement('tr');values.forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td);});t.append(tr);}
  holder.append(t);
}
async function measureDataset(representation,encoding){
  const count=$('dataset-count').value,name=$('dataset-name').value,quantity=$('dataset-quantity').value;
  const query=new URLSearchParams({count,name,quantity,representation,encoding});
  const r=await send('GET',api+'dataset/?'+query);
  if(r.status!==200)return null;
  const raw=Number(r.headers['x-lab-uncompressed-bytes']),encoded=Number(r.headers['x-lab-encoded-bytes']);
  const savedPct=(1-encoded/raw)*100;
  const datasetSig=`${count}|${name}|${quantity}`;
  const row={group:'TN03',case:query.toString(),expected:200,actual:r.status,passed:raw===r.size_bytes,latency_ms:r.latency_ms,size_bytes:r.size_bytes,note:`entity ${encoded} B; decoded ${raw} B; tiết kiệm ${savedPct.toFixed(2)}%`,count,name,quantity,raw,encoded,savedPct,datasetSig,slotKey:`${representation}:${encoding}`};
  results.push(row);measurements.push(row);if(measurements.length>20)measurements.shift();
  renderDatasetChart(datasetSig);
  renderDatasetTable();
  return row;
}
function setDatasetBusy(busy){
  $('dataset-form').querySelectorAll('button').forEach(btn=>{btn.disabled=busy;});
}
$('dataset-form').addEventListener('submit',async e=>{
  e.preventDefault();setDatasetBusy(true);
  try{
    await measureDataset($('dataset-format').value,$('dataset-encoding').value);
    await refreshEvents();
  }catch(err){$('notice').textContent=err.message;}finally{setDatasetBusy(false);}
});
$('dataset-compare-all')?.addEventListener('click',async()=>{
  if(!$('dataset-form').reportValidity())return;
  setDatasetBusy(true);
  try{
    for(const slot of datasetSlots){
      $('dataset-format').value=slot.rep;
      $('dataset-encoding').value=slot.enc;
      await measureDataset(slot.rep,slot.enc);
    }
    await refreshEvents();
  }catch(err){$('notice').textContent=err.message;}finally{setDatasetBusy(false);}
});

function currentDatasetQuery(){
  return new URLSearchParams({
    count:$('dataset-count').value,
    name:$('dataset-name').value,
    quantity:$('dataset-quantity').value,
    representation:$('dataset-format').value,
    encoding:$('dataset-encoding').value
  });
}
function renderEtagChart(firstRun,secondRun){
  const holder=$('etag-chart');
  if(!holder||!firstRun||!secondRun){if(holder){holder.hidden=true;holder.replaceChildren();}return;}
  holder.hidden=false;
  holder.replaceChildren();
  const header=document.createElement('div');
  header.className='chart-header';
  const title=document.createElement('span');
  title.className='chart-title';
  title.textContent=`Đối chiếu ETag · ${firstRun.rep.toUpperCase()} (${firstRun.enc==='gzip'?'GZip':'Không nén'})`;
  const legend=document.createElement('span');
  legend.className='chart-legend';
  [['chart-dot-raw','200 OK (tải đầy đủ)'],['chart-dot-gzip','304 Not Modified (0 B)']].forEach(([cls,text])=>{
    const item=document.createElement('span');item.className='chart-legend-item';
    const dot=document.createElement('span');dot.className='chart-dot '+cls;
    item.append(dot,document.createTextNode(text));legend.append(item);
  });
  header.append(title,legend);
  holder.append(header);

  const maxBytes=Math.max(1,firstRun.encoded,secondRun.encoded);
  const labelW=136,plotW=330,rightW=174,totalW=labelW+plotW+rightW;
  const rowH=38,topPad=10,axisH=22,totalH=topPad+2*rowH+axisH;
  const svg=svgEl('svg',{viewBox:`0 0 ${totalW} ${totalH}`,role:'img','aria-label':'Biểu đồ so sánh kích thước response 200 OK và 304 Not Modified'});
  for(let i=0;i<=4;i++){
    const frac=i/4,x=labelW+plotW*frac,val=Math.round(maxBytes*frac);
    svg.append(svgEl('line',{x1:x,y1:topPad,x2:x,y2:topPad+2*rowH-6,class:'chart-grid-line'}));
    const tick=svgEl('text',{x,y:totalH-5,'text-anchor':i===0?'start':i===4?'end':'middle',class:'chart-axis-text'});
    tick.textContent=formatBytesShort(val);
    svg.append(tick);
  }
  [{label:`Lần 1 · ${firstRun.status}`,run:firstRun},{label:`Lần 2 · ${secondRun.status}`,run:secondRun}].forEach(({label,run},index)=>{
    const y=topPad+index*rowH,barY=y+6,barH=22;
    const lbl=svgEl('text',{x:labelW-10,y:barY+15,'text-anchor':'end',class:'chart-row-label'});
    lbl.textContent=label;svg.append(lbl);
    svg.append(svgEl('rect',{x:labelW,y:barY,width:plotW,height:barH,rx:4,class:'chart-track'}));
    if(run.status===304){
      svg.append(svgEl('rect',{x:labelW,y:barY,width:plotW,height:barH,rx:4,class:'chart-ghost-raw'}));
      svg.append(svgEl('rect',{x:labelW,y:barY,width:4,height:barH,rx:2,class:'chart-bar-gzip'}));
      const val=svgEl('text',{x:labelW+plotW+10,y:barY+15,class:'chart-val-saved'});
      val.textContent=`0 B (−100%) · ${run.latency_ms} ms`;
      svg.append(val);
    }else{
      const barW=Math.max(3,Math.round(run.encoded/maxBytes*plotW));
      svg.append(svgEl('rect',{x:labelW,y:barY,width:barW,height:barH,rx:4,class:'chart-bar-raw'}));
      const val=svgEl('text',{x:labelW+plotW+10,y:barY+15,class:'chart-val-text'});
      val.textContent=`${run.encoded.toLocaleString('en-US')} B · ${run.latency_ms} ms`;
      svg.append(val);
    }
  });
  holder.append(svg);
}
$('etag-compare')?.addEventListener('click',async()=>{
  if(!$('dataset-form').reportValidity())return;
  const button=$('etag-compare');
  button.disabled=true;
  try{
    const q=currentDatasetQuery();
    const rep=q.get('representation'),enc=q.get('encoding');
    const r1=await send('GET',api+'dataset/?'+q);
    const etag=r1.headers['etag']||'';
    const b1=Number(r1.headers['x-lab-encoded-bytes']??r1.size_bytes);
    const first={status:r1.status,encoded:b1,latency_ms:r1.latency_ms,rep,enc,etag};
    results.push({group:'TN03',case:'ETag · Lần 1 (200)',expected:200,actual:r1.status,passed:r1.status===200&&Boolean(etag),method:'GET',latency_ms:r1.latency_ms,size_bytes:r1.size_bytes,note:`ETag=${etag}; entity ${b1} B`});
    const r2=await send('GET',api+'dataset/?'+q,null,etag?{'If-None-Match':etag}:{});
    const b2=Number(r2.headers['x-lab-encoded-bytes']??r2.size_bytes);
    const second={status:r2.status,encoded:b2,latency_ms:r2.latency_ms,rep,enc,etag};
    results.push({group:'TN03',case:'ETag · Lần 2 (304)',expected:304,actual:r2.status,passed:r2.status===304&&b2===0,method:'GET',latency_ms:r2.latency_ms,size_bytes:r2.size_bytes,note:`If-None-Match=${etag}; entity ${b2} B`});
    const badge=$('etag-badge');
    if(badge){
      badge.hidden=false;
      badge.textContent=r2.status===304?'304 HIT · 0 B':`${r2.status} · ${b2} B`;
      badge.className='etag-badge'+(r2.status===304?' hit':'');
    }
    $('etag-status').textContent=`Lần 1: 200 OK (${b1.toLocaleString('en-US')} B, ETag ${etag}) → Lần 2 gửi If-None-Match: ${r2.status} Not Modified (${b2} B, tiết kiệm 100%).`;
    renderEtagChart(first,second);
    await refreshEvents();
  }catch(err){$('notice').textContent=err.message;}finally{button.disabled=false;}
});

async function gzipBytesClient(text) {
  if (typeof CompressionStream === 'undefined') throw Error('Trình duyệt hiện tại không hỗ trợ CompressionStream("gzip").');
  const stream = new Blob([text]).stream().pipeThrough(new CompressionStream('gzip'));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}
async function runGzipRequestCase(kind) {
  const buttons = ['gzip-req-valid', 'gzip-req-bad', 'gzip-req-bomb'].map(id => $(id)).filter(Boolean);
  buttons.forEach(b => { b.disabled = true; });
  try {
    let rawBytes, bodyBytes, label;
    if (kind === 'valid') {
      const jsonText = JSON.stringify({name: 'JSON nén GZip', quantity: 5});
      rawBytes = new TextEncoder().encode(jsonText);
      bodyBytes = await gzipBytesClient(jsonText);
      label = 'Gửi JSON nén GZip hợp lệ';
    } else if (kind === 'bad') {
      rawBytes = new TextEncoder().encode('not-a-valid-gzip-stream');
      bodyBytes = rawBytes;
      label = 'Gửi luồng GZip hỏng';
    } else {
      const bombText = JSON.stringify({name: 'A'.repeat(17500), quantity: 1});
      rawBytes = new TextEncoder().encode(bombText);
      bodyBytes = await gzipBytesClient(bombText);
      label = 'Thử GZip Bomb vượt ngưỡng';
    }
    const headers = {'Content-Type': 'application/json', 'Content-Encoding': 'gzip', 'X-Lab-Request': 'research'};
    const target = new URL(api + 'items/', location.origin);
    const reqSummary = JSON.stringify({
      method: 'POST', path: target.pathname, query: '',
      headers_configured: headers,
      browser_headers: 'Body được nén GZip nhị phân từ phía trình duyệt',
      body: `[gzip binary ${bodyBytes.length} B (gốc ${rawBytes.length} B)]`
    }, null, 2);
    inspectorRequest = {method: 'POST', path: target.pathname, query: '', headers_configured: headers, body: `[gzip binary ${bodyBytes.length} B]`, structuredJson: reqSummary};
    renderRequestView();
    $('metrics').textContent = 'POST · Đang gửi body nén GZip…';
    const start = performance.now();
    const resp = await fetch(target, {method: 'POST', headers, body: bodyBytes, credentials: 'omit', redirect: 'error', cache: 'no-store'});
    const respBytes = new Uint8Array(await resp.arrayBuffer());
    const elapsed = performance.now() - start;
    const text = new TextDecoder().decode(respBytes);
    const rh = Object.fromEntries(resp.headers.entries());
    $('metrics').textContent = `POST · ${resp.status} · ${elapsed.toFixed(2)} ms trình duyệt · ${respBytes.length} bytes · ${rh['x-lab-server-ms'] || '—'} ms server`;
    inspectorResponse = {text, status: resp.status, size: respBytes.length, contentType: rh['content-type'] || '', method: 'POST', path: target.pathname, headers: rh};
    updateInspectorBadge(resp.status);
    renderResponseBody();
    const badge = $('gzip-req-badge');
    if (badge) {
      badge.hidden = false;
      badge.textContent = `HTTP ${resp.status} · gửi ${bodyBytes.length} B`;
      badge.className = 'etag-badge' + (resp.status === 201 || resp.status === 413 || resp.status === 400 ? ' hit' : '');
    }
    const extra = kind === 'valid'
      ? `Server tự động giải nén (${rh['x-lab-request-decompressed'] || rawBytes.length} B) và tạo bản ghi thành công (201).`
      : kind === 'bad'
        ? 'Middleware bắt lỗi giải nén và chặn ngay với 400 Bad Request.'
        : `Nén ${rawBytes.length.toLocaleString('en-US')} B xuống chỉ còn ${bodyBytes.length} B; middleware ngắt đọc và chặn GZip bomb bằng 413 Payload Too Large.`;
    if ($('gzip-req-status')) $('gzip-req-status').textContent = `${label} → HTTP ${resp.status}. ${extra}`;
    results.push({group: 'TN03', case: label, expected: kind === 'valid' ? 201 : kind === 'bad' ? 400 : 413, actual: resp.status, passed: resp.status === (kind === 'valid' ? 201 : kind === 'bad' ? 400 : 413), method: 'POST', latency_ms: +elapsed.toFixed(3), size_bytes: respBytes.length, note: `gzip ${bodyBytes.length} B / raw ${rawBytes.length} B`});
    if (resp.status === 201) await loadCrudItems();
    await refreshEvents();
  } catch (err) {
    if ($('gzip-req-status')) $('gzip-req-status').textContent = 'Lỗi: ' + err.message;
  } finally {
    buttons.forEach(b => { b.disabled = false; });
  }
}
$('gzip-req-valid')?.addEventListener('click', () => runGzipRequestCase('valid'));
$('gzip-req-bad')?.addEventListener('click', () => runGzipRequestCase('bad'));
$('gzip-req-bomb')?.addEventListener('click', () => runGzipRequestCase('bomb'));
function syncThemeButton() {
  const button = $('theme');
  if (!button) return;
  const dark = document.documentElement.dataset.theme === 'dark';
  const label = dark ? 'Chế độ sáng' : 'Chế độ tối';
  const span = button.querySelector?.('.nav-label');
  if (span) span.textContent = label;
  button.setAttribute('title', label);
  button.setAttribute('aria-label', label);
  button.setAttribute('data-tooltip', label);
}
$('theme').addEventListener('click',()=>{
  document.documentElement.dataset.theme=document.documentElement.dataset.theme==='dark'?'light':'dark';
  try { localStorage.setItem('http-theme',document.documentElement.dataset.theme); } catch { /* Theme still works without storage. */ }
  syncThemeButton();
});
document.documentElement.dataset.theme=localStorage.getItem('http-theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');
syncThemeButton();

// One layout preference shared by every experiment, independent of HTTP data.
function initWorkspaceDivider(workspace, divider, storage) {
  if (!workspace || !divider) return;
  const key = 'http-workspace-left-ratio';
  const initial = 59, min = 35, max = 65;
  let ratio = initial, drag = null;
  function setRatio(value, persist = false) {
    ratio = Math.round(Math.max(min, Math.min(max, Number.isFinite(value) ? value : initial)));
    workspace.style.setProperty('--workspace-left', `${ratio}fr`);
    workspace.style.setProperty('--workspace-right', `${100 - ratio}fr`);
    divider.setAttribute('aria-valuenow', String(ratio));
    divider.setAttribute('aria-valuetext', `Trái ${ratio}%, phải ${100 - ratio}%`);
    if (persist) {
      try { storage.setItem(key, String(ratio)); } catch { /* Layout still works without storage. */ }
    }
  }
  let saved = initial;
  try { saved = Number.parseFloat(storage.getItem(key)); } catch { /* Use default. */ }
  setRatio(saved);

  divider.addEventListener('pointerdown', event => {
    const width = workspace.clientWidth - divider.offsetWidth;
    if (event.button !== 0 || drag || !divider.offsetWidth || width <= 0) return;
    event.preventDefault();
    divider.focus({preventScroll: true});
    divider.setPointerCapture(event.pointerId);
    drag = {id: event.pointerId, x: event.clientX, ratio, width};
    workspace.classList.add('is-resizing');
  });
  function move(event) {
    if (!drag || event.pointerId !== drag.id) return;
    setRatio(drag.ratio + (event.clientX - drag.x) / drag.width * 100);
  }
  function finish(event) {
    if (!drag || event.pointerId !== drag.id) return;
    if (event.type === 'pointerup') move(event);
    drag = null;
    workspace.classList.remove('is-resizing');
    setRatio(ratio, true);
  }
  divider.addEventListener('pointermove', move);
  ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(type => divider.addEventListener(type, finish));
  divider.addEventListener('dblclick', () => setRatio(initial, true));
  divider.addEventListener('keydown', event => {
    const step = event.shiftKey ? 10 : 5;
    const next = {ArrowLeft: ratio - step, ArrowRight: ratio + step, Home: min, End: max, Enter: initial};
    if (!Object.hasOwn(next, event.key)) return;
    event.preventDefault();
    setRatio(next[event.key], true);
  });
}
initWorkspaceDivider($('lab-workspace'), $('workspace-divider'), localStorage);

// Full-width vertical resize handles, separate from the code and its scrollbar.
function initInspectorResize(field, handle) {
  if (!field || !handle) return;
  const min = 42, max = 2400;
  let drag = null;
  const height = () => field.getBoundingClientRect().height;
  function syncValue() {
    const current = Math.round(height());
    if (current) {
      handle.setAttribute('aria-valuenow', String(current));
      handle.setAttribute('aria-valuetext', current + ' pixel');
    }
  }
  function setHeight(value) {
    field.style.height = Math.round(Math.max(min, Math.min(max, value))) + 'px';
    syncValue();
  }
  function reset() {
    field.style.height = '';
    syncValue();
    if (field.id === 'response-body') renderResponseBody();
    if (field.id === 'request-view') {
      try { JSON.parse(field.textContent); field.textContent = formatJSON(field.textContent); } catch { /* Keep non-JSON as-is. */ }
    }
  }
  handle.addEventListener('pointerdown', event => {
    if (event.button !== 0 || drag || !height()) return;
    event.preventDefault();
    handle.focus({preventScroll:true});
    handle.setPointerCapture(event.pointerId);
    drag = {id:event.pointerId, y:event.clientY, height:height()};
    handle.classList.add('is-dragging');
  });
  function move(event) {
    if (drag && event.pointerId === drag.id) setHeight(drag.height + event.clientY - drag.y);
  }
  function finish(event) {
    if (!drag || event.pointerId !== drag.id) return;
    if (event.type === 'pointerup') move(event);
    drag = null;
    handle.classList.remove('is-dragging');
  }
  handle.addEventListener('pointermove', move);
  ['pointerup','pointercancel','lostpointercapture'].forEach(type => handle.addEventListener(type, finish));
  handle.addEventListener('dblclick', reset);
  handle.addEventListener('keydown', event => {
    const step = event.shiftKey ? 48 : 16;
    if (event.key === 'Enter') { event.preventDefault(); reset(); return; }
    const next = {ArrowUp:height()-step, ArrowDown:height()+step, Home:min, End:max};
    if (!Object.hasOwn(next,event.key)) return;
    event.preventDefault();
    setHeight(next[event.key]);
  });
  if (typeof ResizeObserver !== 'undefined') new ResizeObserver(syncValue).observe(field);
  syncValue();
}
['request-view','response-headers','response-body'].forEach(id => initInspectorResize($(id), $(id+'-resize')));


function initSidebarToggle(root, toggle, details, storage) {
  if (!root || !toggle) return;
  const key = 'http-sidebar-collapsed';
  function apply(collapsed, persist = false) {
    root.dataset.sidebar = collapsed ? 'collapsed' : 'expanded';
    toggle.setAttribute('aria-expanded', String(!collapsed));
    const label = collapsed ? 'Mở rộng thanh điều hướng' : 'Thu gọn thanh điều hướng';
    toggle.setAttribute('aria-label', label);
    toggle.setAttribute('title', label);
    if (collapsed && details) details.open = true;
    if (persist) {
      try { storage.setItem(key, collapsed ? '1' : '0'); } catch { /* Sidebar toggle still works without storage. */ }
    }
  }
  let saved = false;
  try { saved = storage.getItem(key) === '1'; } catch { /* Use expanded default. */ }
  apply(saved);
  toggle.addEventListener('click', () => apply(root.dataset.sidebar !== 'collapsed', true));
}
initSidebarToggle(document.documentElement, $('sidebar-toggle'), $('sidebar-experiments'), localStorage);

function initInspectorToggle(root, toggle, storage) {
  if (!root || !toggle) return;
  const key = 'http-inspector-hidden';
  function apply(hidden, persist = false) {
    root.dataset.inspector = hidden ? 'hidden' : 'visible';
    toggle.setAttribute('aria-pressed', String(hidden));
    const label = hidden ? 'Hiện HTTP Inspector' : 'Ẩn HTTP Inspector';
    const shortLabel = hidden ? 'Hiện Inspector' : 'Ẩn Inspector';
    const span = toggle.querySelector?.('.nav-label');
    if (span) span.textContent = shortLabel;
    toggle.setAttribute('aria-label', label);
    toggle.setAttribute('title', label);
    toggle.setAttribute('data-tooltip', label);
    if (persist) {
      try { storage.setItem(key, hidden ? '1' : '0'); } catch { /* Inspector toggle still works without storage. */ }
    }
  }
  let saved = false;
  try { saved = storage.getItem(key) === '1'; } catch { /* Use visible default. */ }
  apply(saved);
  toggle.addEventListener('click', () => apply(root.dataset.inspector !== 'hidden', true));
}
initInspectorToggle(document.documentElement, $('inspector-toggle'), localStorage);

// Floating resizable HTTP Inspector window (chatbot-style FAB + Windows-like edge/corner resize).
function initFloatingInspector(host, fab, sidebarToggle, closeBtn, maxBtn, handles, storage) {
  if (!host || !fab) return;
  const openKey = 'http-inspector-open', wKey = 'http-inspector-w', hKey = 'http-inspector-h';
  const defaultW = 560, defaultH = 600, minW = 320, minH = 280;
  function setOpen(open, persist = false) {
    host.hidden = !open;
    fab.setAttribute('aria-expanded', String(open));
    const label = open ? 'Thu nhỏ HTTP Inspector' : 'Mở HTTP Inspector';
    fab.setAttribute('title', label);
    if (sidebarToggle) {
      sidebarToggle.setAttribute('aria-pressed', String(open));
      sidebarToggle.setAttribute('aria-label', label);
      sidebarToggle.setAttribute('title', label);
      sidebarToggle.setAttribute('data-tooltip', label);
      const span = sidebarToggle.querySelector?.('.nav-label');
      if (span) span.textContent = open ? 'Ẩn Inspector' : 'HTTP Inspector';
    }
    if (persist) {
      try { storage.setItem(openKey, open ? '1' : '0'); } catch { /* Works without storage. */ }
    }
  }
  function setSize(w, h, persist = false) {
    const maxW = Math.max(minW, (typeof window !== 'undefined' ? window.innerWidth : 1440) - 28);
    const maxH = Math.max(minH, (typeof window !== 'undefined' ? window.innerHeight : 900) - 96);
    const nw = Math.round(Math.max(minW, Math.min(maxW, Number.isFinite(w) ? w : defaultW)));
    const nh = Math.round(Math.max(minH, Math.min(maxH, Number.isFinite(h) ? h : defaultH)));
    host.style.setProperty('--insp-w', `${nw}px`);
    host.style.setProperty('--insp-h', `${nh}px`);
    if (persist) {
      try { storage.setItem(wKey, String(nw)); storage.setItem(hKey, String(nh)); } catch { /* Works without storage. */ }
    }
  }
  let savedOpen = false, savedW = defaultW, savedH = defaultH;
  try {
    savedOpen = storage.getItem(openKey) === '1';
    const rw = Number.parseFloat(storage.getItem(wKey)), rh = Number.parseFloat(storage.getItem(hKey));
    if (Number.isFinite(rw)) savedW = rw;
    if (Number.isFinite(rh)) savedH = rh;
  } catch { /* Defaults. */ }
  setSize(savedW, savedH);
  setOpen(savedOpen);
  const toggleOpen = () => setOpen(host.hidden, true);
  fab.addEventListener('click', toggleOpen);
  if (sidebarToggle) {
    const cloned = sidebarToggle.cloneNode(true);
    sidebarToggle.replaceWith(cloned);
    sidebarToggle = cloned;
    setOpen(savedOpen);
    sidebarToggle.addEventListener('click', toggleOpen);
  }
  closeBtn?.addEventListener('click', () => setOpen(false, true));
  maxBtn?.addEventListener('click', () => {
    const maximized = host.dataset.maximized !== 'true';
    host.dataset.maximized = String(maximized);
    maxBtn.setAttribute('aria-pressed', String(maximized));
  });
  host.addEventListener('keydown', e => { if (e.key === 'Escape') setOpen(false, true); });
  let drag = null;
  Object.entries(handles || {}).forEach(([dir, el]) => {
    if (!el) return;
    el.addEventListener('pointerdown', event => {
      if (event.button !== 0 || drag) return;
      event.preventDefault();
      host.dataset.maximized = 'false';
      maxBtn?.setAttribute('aria-pressed', 'false');
      el.setPointerCapture?.(event.pointerId);
      const rect = host.getBoundingClientRect();
      drag = {id: event.pointerId, dir, x: event.clientX, y: event.clientY, w: rect.width, h: rect.height};
      host.classList.add('is-resizing');
    });
    const move = event => {
      if (!drag || event.pointerId !== drag.id) return;
      const nw = drag.dir.includes('w') ? drag.w + (drag.x - event.clientX) : drag.w;
      const nh = drag.dir.includes('n') ? drag.h + (drag.y - event.clientY) : drag.h;
      setSize(nw, nh);
    };
    const finish = event => {
      if (!drag || event.pointerId !== drag.id) return;
      if (event.type === 'pointerup') move(event);
      const rect = host.getBoundingClientRect();
      drag = null;
      host.classList.remove('is-resizing');
      setSize(rect.width, rect.height, true);
    };
    el.addEventListener('pointermove', move);
    ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(t => el.addEventListener(t, finish));
    el.addEventListener('dblclick', () => setSize(defaultW, defaultH, true));
  });
  if (typeof window !== 'undefined') {
    window.openFloatingInspector = () => setOpen(true, true);
  }
}
initFloatingInspector(
  $('inspector-host'), $('inspector-fab'), $('inspector-toggle'),
  $('inspector-close'), $('inspector-maximize'),
  {nw: $('inspector-resize-nw'), n: $('inspector-resize-n'), w: $('inspector-resize-w')},
  localStorage
);

// Draggable split divider between Attacker (left) and Victim (right) inside Stored XSS page.
function initXssSplitDivider(container, divider, storage) {
  if (!container || !divider) return;
  const key = 'http-xss-left-ratio', initial = 46, min = 34, max = 66;
  let ratio = initial, drag = null;
  function setRatio(value, persist = false) {
    ratio = Math.round(Math.max(min, Math.min(max, Number.isFinite(value) ? value : initial)));
    container.style.setProperty('--xss-left', `${ratio}fr`);
    container.style.setProperty('--xss-right', `${100 - ratio}fr`);
    divider.setAttribute('aria-valuenow', String(ratio));
    divider.setAttribute('aria-valuetext', `Attacker ${ratio}%, Victim ${100 - ratio}%`);
    if (persist) {
      try { storage.setItem(key, String(ratio)); } catch { /* Works without storage. */ }
    }
  }
  let saved = initial;
  try { saved = Number.parseFloat(storage.getItem(key)); } catch { /* Default. */ }
  setRatio(saved);
  divider.addEventListener('pointerdown', event => {
    const width = container.clientWidth - divider.offsetWidth;
    if (event.button !== 0 || drag || !divider.offsetWidth || width <= 0) return;
    event.preventDefault();
    divider.focus({preventScroll: true});
    divider.setPointerCapture?.(event.pointerId);
    drag = {id: event.pointerId, x: event.clientX, ratio, width};
    container.classList.add('is-resizing');
  });
  const move = event => { if (drag && event.pointerId === drag.id) setRatio(drag.ratio + (event.clientX - drag.x) / drag.width * 100); };
  const finish = event => {
    if (!drag || event.pointerId !== drag.id) return;
    if (event.type === 'pointerup') move(event);
    drag = null; container.classList.remove('is-resizing'); setRatio(ratio, true);
  };
  divider.addEventListener('pointermove', move);
  ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(t => divider.addEventListener(t, finish));
  divider.addEventListener('dblclick', () => setRatio(initial, true));
  divider.addEventListener('keydown', event => {
    const step = event.shiftKey ? 10 : 5;
    const next = {ArrowLeft: ratio - step, ArrowRight: ratio + step, Home: min, End: max, Enter: initial};
    if (!Object.hasOwn(next, event.key)) return;
    event.preventDefault(); setRatio(next[event.key], true);
  });
}
initXssSplitDivider($('xss-split'), $('xss-divider'), localStorage);

// Keep sidebar active state synchronized for anchor links (journal & usage guide).
function syncAnchorNav(hash) {
  if (hash === '#usage' || hash === '#guide-maintenance') {
    $('usage').open = true;
    if (hash === '#guide-maintenance') $('guide-maintenance').open = true;
    setActiveNav('a[href="#usage"]');
  } else if (hash === '#journal') {
    setActiveNav('a[href="#journal"]');
  }
}
document.querySelector('nav a[href="#usage"]')?.addEventListener('click', () => {
  $('usage').open = true;
  setActiveNav('a[href="#usage"]');
});
document.querySelector('nav a[href="#journal"]')?.addEventListener('click', () => {
  setActiveNav('a[href="#journal"]');
});
window.addEventListener('hashchange', () => syncAnchorNav(location.hash));
syncAnchorNav(location.hash);

