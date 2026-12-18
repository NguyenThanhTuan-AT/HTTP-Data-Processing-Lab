// CSS và JavaScript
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
    if (!/^(content-type|authorization|x-lab-note)$/i.test(key))
      throw Error('Tên header không được hỗ trợ hoặc gõ sai. Chỉ dùng Content-Type, Authorization, X-Lab-Note; không thêm khoảng trắng trong tên.');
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
function renderResponseBody() {
  if (!inspectorResponse) return;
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
 DELETE:{body:'',note:'Xóa theo ID. Kiểm tra đúng ID dữ liệu thử của bạn.'}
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

function showPage(name) {
  document.querySelectorAll('.page').forEach(p=>p.hidden=p.id!==name);
  document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.page===name));
  // Return to the workspace after visiting the journal or guide below it.
  if (typeof window !== 'undefined' && window.scrollTo) window.scrollTo({top:0,behavior:'auto'});
}
document.querySelectorAll('[data-page]').forEach(b=>b.addEventListener('click',()=>showPage(b.dataset.page)));
function clearInspector(message) {
  inspectorResponse = null;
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
  const options={method,headers,credentials:'omit',redirect:'error'};
  if(!['GET','DELETE'].includes(method)&&body!==null) options.body=body;
  const requestView=JSON.stringify({method,path:target.pathname,query:target.search?'[giá trị query không hiển thị]':'',
    headers_configured:redact(headers),browser_headers:'Host, Cookie, Content-Length, Accept-Encoding và các header khác do browser quản lý/không quan sát được',
    body:options.body!==undefined?safeBody(options.body):null},null,2);
    $('request-view').textContent=requestView;
    resizeJSONDisplay($('request-view'));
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
  inspectorResponse={text,status:response.status,size:bytes.length,contentType:rh['content-type']||'',method,path:target.pathname};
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
$('dataset-form').addEventListener('submit',async e=>{
  e.preventDefault();const b=e.submitter;b.disabled=true;
  try{
    const query=new URLSearchParams({count:$('dataset-count').value,name:$('dataset-name').value,quantity:$('dataset-quantity').value,representation:$('dataset-format').value,encoding:$('dataset-encoding').value});
    const r=await send('GET',api+'dataset/?'+query);
    if(r.status!==200){await refreshEvents();return;}
    const raw=Number(r.headers['x-lab-uncompressed-bytes']),encoded=Number(r.headers['x-lab-encoded-bytes']);
    const row={group:'TN03',case:query.toString(),expected:200,actual:r.status,passed:raw===r.size_bytes,latency_ms:r.latency_ms,size_bytes:r.size_bytes,note:`entity ${encoded} B; decoded ${raw} B; tiết kiệm ${((1-encoded/raw)*100).toFixed(2)}%`};
    results.push(row);measurements.push(row);if(measurements.length>20)measurements.shift();
    const holder=$('dataset-results');holder.replaceChildren();const t=document.createElement('table');
    for(const values of [['Cấu hình dataset / định dạng','Entity / decoded / tiết kiệm','Latency ms'],...measurements.map(x=>{const q=new URLSearchParams(x.case);return [q.get('count')+' hàng · '+q.get('name')+' · quantity '+q.get('quantity')+' · '+q.get('representation').toUpperCase()+' · '+(q.get('encoding')==='gzip'?'GZip':'Không nén'),x.note,x.latency_ms];})]){const tr=document.createElement('tr');values.forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td);});t.append(tr);}holder.append(t);await refreshEvents();
  }catch(err){$('notice').textContent=err.message;}finally{b.disabled=false;}
});
$('theme').addEventListener('click',()=>{document.documentElement.dataset.theme=document.documentElement.dataset.theme==='dark'?'light':'dark';localStorage.setItem('http-theme',document.documentElement.dataset.theme);});
document.documentElement.dataset.theme=localStorage.getItem('http-theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');

// One layout preference shared by every experiment, independent of HTTP data.
function initWorkspaceDivider(workspace, divider, storage) {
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

// Navigating to the guide should reveal its contents, not just its summary.
document.querySelector('nav a[href="#usage"]').addEventListener('click', () => { $('usage').open = true; });
if (location.hash === '#usage' || location.hash === '#guide-maintenance') {
  $('usage').open = true;
  if (location.hash === '#guide-maintenance') $('guide-maintenance').open = true;
}

