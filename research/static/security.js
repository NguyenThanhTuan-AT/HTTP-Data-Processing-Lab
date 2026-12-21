// CSS và JavaScript
/* Three independent experiments; all HTTP responses use the shared Inspector. */
const securityStates=Object.fromEntries(['auth','rate','xss'].map(key=>[key,{rows:[],snapshot:null}]));
let securityTab='auth',securityBusy=false;
const authCases={missing:['Thiếu xác thực','',401],invalid:['Sai xác thực','Bearer invalid',401],reader:['Reader thiếu quyền','Bearer lab-reader',403],writer:['Writer đủ quyền','Bearer lab-writer',200]};
const authExtraCases={basic_reader:['Basic Auth · Reader thiếu quyền','Basic bGFiLXJlYWRlcjpkZW1v',403],basic_writer:['Basic Auth · Writer đủ quyền','Basic bGFiLXdyaXRlcjpkZW1v',200]};
function captureSecurityInspector(){return {response:inspectorResponse,fields:['metrics','request-view','response-headers','response-note'].map(id=>[id,$(id).textContent])};}
function restoreSecurityInspector(snapshot){
  if(!snapshot){clearInspector('Chưa gửi yêu cầu trong tab này.');return;}
  snapshot.fields.forEach(([id,value])=>{$(id).textContent=value;});inspectorResponse=snapshot.response;renderResponseBody();resizeJSONDisplay($('request-view'));
}
function selectSecurityTab(key){
  if(securityBusy||!securityStates[key])return;
  securityTab=key;
  document.querySelectorAll('[data-security-tab]').forEach(b=>{const active=b.dataset.securityTab===key;b.setAttribute('aria-selected',String(active));b.tabIndex=active?0:-1;});
  document.querySelectorAll('[data-security-panel]').forEach(p=>{p.hidden=p.dataset.securityPanel!==key;});
  restoreSecurityInspector(securityStates[key].snapshot);
  if(key==='xss'&&!xssLoaded)securityAction(xssRefresh);
}
document.querySelectorAll('[data-security-tab]').forEach(button=>{
  button.addEventListener('click',()=>selectSecurityTab(button.dataset.securityTab));
  button.addEventListener('keydown',event=>{
    const keys=['auth','rate','xss'],index=keys.indexOf(securityTab);
    const next=event.key==='ArrowRight'?keys[(index+1)%3]:event.key==='ArrowLeft'?keys[(index+2)%3]:event.key==='Home'?keys[0]:event.key==='End'?keys[2]:null;
    if(next&&!securityBusy){event.preventDefault();selectSecurityTab(next);document.querySelector(`[data-security-tab="${next}"]`).focus();}
  });
});
document.querySelector('[data-page="tn04"]').addEventListener('click',()=>{if(!securityBusy)restoreSecurityInspector(securityStates[securityTab].snapshot);});
function securityTable(key){
  const holder=$('results-'+key);holder.replaceChildren();if(!securityStates[key].rows.length)return;
  const table=document.createElement('table'),head=document.createElement('tr');
  ['Lượt / ca kiểm tra','Expected','Actual','Kết quả','Ghi chú','Response'].forEach(label=>{const th=document.createElement('th');th.textContent=label;head.append(th);});table.append(head);
  securityStates[key].rows.forEach(row=>{
    const tr=document.createElement('tr');
    [row.case,row.expected,row.actual,row.passed===null?'Đã nhận':row.passed?'PASS':'FAIL',row.note].forEach((value,index)=>{const td=document.createElement('td');td.textContent=value;if(index===3&&row.passed!==null)td.className=row.passed?'pass':'fail';tr.append(td);});
    const td=document.createElement('td');if(row.snapshot){const button=document.createElement('button');button.type='button';button.textContent='Xem';button.addEventListener('click',()=>{if(!securityBusy){securityStates[key].snapshot=row.snapshot;restoreSecurityInspector(row.snapshot);}});td.append(button);}tr.append(td);table.append(tr);
  });holder.append(table);
}
function recordSecurity(key,name,expected,response,passed,note=''){
  const snapshot=captureSecurityInspector();securityStates[key].snapshot=snapshot;
  const row={group:'TN04',case:name,expected,actual:response.status,passed,method:response.method||'GET',latency_ms:response.latency_ms,size_bytes:response.size_bytes,note};
  results.push(row);securityStates[key].rows.push({...row,snapshot});securityTable(key);
}
async function securityAction(action){
  if(securityBusy)return;securityBusy=true;$('security-error').textContent='';
  const controls=[...document.querySelectorAll('[data-security-tab],#tn04 button')];controls.forEach(button=>{button.disabled=true;});
  try{await action();}catch(error){$('security-error').textContent='Lỗi phía client/kết nối: '+error.message;securityStates[securityTab].snapshot=captureSecurityInspector();}
  finally{securityBusy=false;controls.forEach(button=>{button.disabled=false;});syncXssControls();await refreshEvents();}
}
function authPreview(){const value=$('auth-authorization').value;$('auth-headers').textContent=JSON.stringify(value?{Authorization:value}:{},null,2);}
function loadAuthCase(){ const entry=authCases[$('auth-case').value]||authExtraCases[$('auth-case').value]||authCases.missing; $('auth-authorization').value=entry[1];authPreview(); }
$('auth-case').addEventListener('change',loadAuthCase);$('auth-authorization').addEventListener('input',authPreview);
$('auth-form').addEventListener('reset',()=>setTimeout(loadAuthCase,0));
async function sendAuth(name,value,expected){
  const response=await send('GET',api+'probe/',null,value?{Authorization:value}:{});
  recordSecurity('auth',name,expected,response,response.status===expected);
}
$('auth-form').addEventListener('submit',event=>{
  event.preventDefault();const value=$('auth-authorization').value;
  // Fetch strips HTTP whitespace at the ends of a header value.
  const normalized=value.replace(/^[\t ]+|[\t ]+$/g,'');
  const expected=(normalized==='Bearer lab-writer'||normalized==='Basic bGFiLXdyaXRlcjpkZW1v')?200:(normalized==='Bearer lab-reader'||normalized==='Basic bGFiLXJlYWRlcjpkZW1v')?403:401;
  securityAction(()=>sendAuth('Authorization tự chọn',value,expected));
});
$('auth-all').addEventListener('click',()=>securityAction(async()=>{for(const [name,value,expected] of Object.values(authCases))await sendAuth(name,value,expected);}));
async function sendRate(count,identity){
  for(let index=0;index<count;index++){
    const response=await send('GET',api+'rate/',null,{Authorization:'Bearer '+identity});
    const note=response.status===200?`${identity}; request=${response.data?.request}; limit=${response.data?.limit}`:`${identity}; Retry-After=${response.headers['retry-after']??'—'}; kiểm tra body/headers thực tế`;
    recordSecurity('rate','Rate '+(securityStates.rate.rows.length+1),'Theo cache hiện tại',response,null,note);
  }
}
$('rate-form').addEventListener('submit',event=>{
  event.preventDefault();const identity=$('rate-identity').value;
  const count=event.submitter?.id==='rate-one'?1:Math.max(1,Math.min(8,Math.trunc(Number($('rate-count').value)||1)));
  securityAction(()=>sendRate(count,identity));
});

/* Stored XSS V2: hidden opaque-origin frame, and a bounded parent-side API bridge. */
const xssTemplates={GET:{},POST:{name:'Chuột',quantity:5},PUT:{id:1,name:'Laptop Pro',quantity:8},PATCH:{id:1,quantity:1},DELETE:{id:3}};
const xssNotes={GET:'Đọc danh sách hoặc thêm id để đọc một bản ghi.',POST:'Tạo bản ghi mới; ID tự tăng, dữ liệu cộng dồn.',PUT:'Thay thế name và quantity theo id.',PATCH:'Cập nhật name hoặc quantity theo id.',DELETE:'Xóa theo id; dùng ids: [1, 2] hoặc all: true để xóa dữ liệu giả.',CUSTOM:'Chuỗi tối đa 20 thao tác với method và params. Chỉ cú pháp Lab, không chạy JavaScript tùy ý.'};
let xssRecords=[],xssSelected=null,xssLoaded=false,xssComparisons=new Map(),xssLastMode='escaped';
function xssSample(method){
  if(method==='CUSTOM')return '<script>\n  lab.sequence('+JSON.stringify([{method:'GET',params:{}},{method:'POST',params:{name:'USB',quantity:12}},{method:'GET',params:{}}],null,2)+');\n</script>';
  return '<script>\n  lab.demo('+JSON.stringify(method)+', '+JSON.stringify(xssTemplates[method])+');\n</script>';
}
function xssChooseMethod(method){
  $('xss-source').value=xssSample(method);$('xss-method-note').textContent=xssNotes[method];
  document.querySelectorAll('[data-xss-method]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.xssMethod===method)));
  $('xss-save-status').textContent='Đang soạn mẫu '+method+'; nội dung đã lưu không đổi.';
}
function syncXssControls(){
  ['xss-unsafe','xss-safe','xss-html'].forEach(id=>{$(id).disabled=securityBusy||!xssSelected;});
  $('xss-saved').disabled=securityBusy;$('xss-source').disabled=securityBusy;
  if($('xss-viewer'))$('xss-viewer').disabled=securityBusy;
  if($('xss-httponly'))$('xss-httponly').disabled=securityBusy;
}
function xssDrawItems(items){
  if(!Array.isArray(items))throw Error('Không nhận được dữ liệu Item thử nghiệm.');
  const body=$('xss-items');body.replaceChildren();
  for(const row of items){
    const tr=document.createElement('tr');
    [row.id,row.name,row.quantity].forEach(value=>{const td=document.createElement('td');td.textContent=value;tr.append(td);});
    body.append(tr);
  }
  if(!items.length){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=3;td.textContent='Không có bản ghi. Chọn POST để tạo dữ liệu.';tr.append(td);body.append(tr);}
  $('xss-count').textContent='· '+items.length+' bản ghi';
}
function xssDrawSaved(){
  const select=$('xss-saved');select.replaceChildren();
  const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent='Payload đã lưu ('+xssRecords.length+')';select.append(placeholder);
  for(const row of xssRecords){const opt=document.createElement('option');opt.value=String(row.id);opt.textContent='#'+row.id+' · '+row.method;select.append(opt);}
  select.value=xssSelected?String(xssSelected.id):'';
}
function xssDrawCompare(){
  const c=xssSelected&&xssComparisons.get(xssSelected.id);
  const visible=Boolean(c?.vulnerable&&c?.escaped);$('xss-comparison').hidden=!visible;
  if(!visible)return;
  const body=$('xss-comparison-rows');body.replaceChildren();
  for(const [label,key] of [['Payload thực thi','executed'],['Lộ cookie phiên (mô phỏng)','cookie'],['Request bổ sung','requests'],['Dữ liệu thay đổi','impact'],['Số bản ghi trước / sau','counts']]){
    const tr=document.createElement('tr');[label,c.vulnerable[key],c.escaped[key]].forEach(value=>{const td=document.createElement('td');td.textContent=value;tr.append(td);});body.append(tr);
  }
}
function xssSelect(row,loadEditor=false){
  xssSelected=row||null;$('xss-selected').textContent=row?'#'+row.id+' · '+row.method:'Chưa chọn payload';
  if(loadEditor&&row){xssChooseMethod(row.method);$('xss-source').value=row.source;$('xss-save-status').textContent='Đang xem payload #'+row.id;}
  $('xss-verdict').textContent='Chưa chạy thực nghiệm này.';
  xssDrawSaved();xssDrawCompare();syncXssControls();
}
async function xssRefresh(){
  const response=await send('GET',api+'xss/payloads/');
  if(response.status!==200||!Array.isArray(response.data?.payloads))throw Error('Không tải được payload / dữ liệu SQLite: '+response.status);
  xssRecords=response.data.payloads;xssSelected=xssRecords.find(r=>r.id===xssSelected?.id)||null;
  xssDrawItems(response.data.items);xssDrawSaved();xssDrawCompare();syncXssControls();xssLoaded=true;
  securityStates.xss.snapshot=captureSecurityInspector();
}
async function xssSnapshot(){
  const response=await send('GET',api+'xss/data/');
  if(response.status!==200||!Array.isArray(response.data?.items))throw Error('Không đọc được dữ liệu SQLite: '+response.status);
  return response.data.items;
}
function xssRunToken(){
  return Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join('');
}
function xssSessionParams(){
  const viewer=$('xss-viewer')?.value||'victim_demo';
  const httponly=$('xss-httponly')?.checked?'1':'0';
  return {viewer,httponly};
}
function xssFrameEvidence(row,mode,run){
  const old=$('xss-frame'),frame=old.cloneNode(false);frame.removeAttribute('src');frame.hidden=false;old.replaceWith(frame);
  const source=frame.contentWindow;
  const {viewer,httponly}=xssSessionParams();
  return new Promise(resolve=>{
    let done=false;
    const finish=value=>{if(done)return;done=true;clearTimeout(timer);window.removeEventListener('message',handler);resolve(value);};
    const handler=event=>{
      if(event.source!==source||event.origin!=='null'||event.data?.lab!=='stored-xss-v2'||event.data.run!==run||typeof event.data.executed!=='boolean')return;
      if(event.data.executed&&JSON.stringify(event.data.ops)!==JSON.stringify(row.ops))return;
      if(!event.data.executed&&event.data.ops!==null)return;
      const fallbackCookie=event.data.executed?(viewer==='guest'?'Không có cookie (khách chưa đăng nhập)':httponly==='1'?'Bị chặn bởi cờ HttpOnly':'Lộ sessionid ('+viewer+')'):'Không';
      finish({executed:event.data.executed,cookieLeak:event.data.cookieLeak||fallbackCookie,viewer,httponly});
    };
    const timer=setTimeout(()=>finish(null),7000);window.addEventListener('message',handler);
    frame.src=api+'xss/render/'+row.id+'/?mode='+mode+'&run='+run+'&viewer='+encodeURIComponent(viewer)+'&httponly='+httponly;
  });
}
async function xssApply(op){
  // The frame reports execution and operations; the parent verifies them against the stored, validated operations.
  // No destinations, credentials, or arbitrary commands can be supplied by the frame.
  const method=op.method,p=op.params;let path=api+'xss/data/',body=null,headers={};
  if(!['GET','POST','PUT','PATCH','DELETE'].includes(method))throw Error('Method ngoài phạm vi Lab.');
  if(method==='GET'||method==='DELETE'){
    const query=new URLSearchParams();
    if(p.id!==undefined)query.set('id',String(p.id));
    if(method==='DELETE'&&Array.isArray(p.ids))query.set('ids',p.ids.join(','));
    if(method==='DELETE'&&p.all===true)query.set('all','true');
    if(query.toString())path+='?'+query;
  }else{body=JSON.stringify(p);headers={'Content-Type':'application/json'};}
  const response=await send(method,path,body,headers);response.method=method;
  recordSecurity('xss','Payload #'+xssSelected.id+' · '+method,'HTTP thực tế',response,null,'API dữ liệu giả; '+JSON.stringify(p));
  return method+' '+response.status;
}
async function runXss(mode){
  if(!xssSelected)return;
  const row=xssSelected; xssLastMode=mode;
  $('xss-verdict').textContent='Đang đọc trạng thái SQLite và tải môi trường cô lập…';
  const before=await xssSnapshot(),run=xssRunToken(),evidence=await xssFrameEvidence(row,mode,run);
  if(evidence===null){$('xss-verdict').textContent='Chưa xác nhận: không nhận được bằng chứng từ iframe. Không gửi thao tác phụ.';return;}
  const {executed,cookieLeak,viewer,httponly}=evidence;
  if(executed!==(mode==='vulnerable')){$('xss-verdict').textContent='FAIL: bằng chứng không khớp; không gửi thao tác phụ.';return;}
  const requests=[];
  if(executed){
    for(const op of row.ops)requests.push(await xssApply(op));
  }
  const after=await xssSnapshot();xssDrawItems(after);
  const changed=JSON.stringify(before)!==JSON.stringify(after);
  const data={executed:executed?'Có':'Không',cookie:cookieLeak,requests:requests.join(' → ')||'—',impact:changed?'Có':'Không',counts:before.length+' → '+after.length};
  const c=xssComparisons.get(row.id)||{};c[mode]=data;xssComparisons.set(row.id,c);xssDrawCompare();
  $('xss-verdict').textContent=(executed?`Script đã thực thi dưới phiên ${viewer} (${cookieLeak}) · ${requests.length} request qua trung gian`:`Đã escape (${viewer}) · Không thực thi mã và không lộ cookie`)+' · SQLite '+(changed?'đã thay đổi':'giữ nguyên')+'.';
  const passed=executed===(mode==='vulnerable')&&(executed||!changed);
  const result={group:'TN04',case:'Payload #'+row.id+' · '+mode+' · '+viewer,expected:mode==='vulnerable'?'Script thực thi':'Không thực thi / không thay đổi',actual:JSON.stringify(data),passed,method:'GET iframe',latency_ms:'—',size_bytes:'—',note:`HttpOnly=${httponly==='1'?'ON':'OFF'}; request phụ thực hiện bởi trang chính.`};
  results.push(result);securityStates.xss.rows.push(result);securityStates.xss.snapshot=captureSecurityInspector();securityTable('xss');
}
document.querySelectorAll('[data-xss-method]').forEach(b=>b.addEventListener('click',()=>xssChooseMethod(b.dataset.xssMethod)));
$('xss-saved').addEventListener('change',()=>xssSelect(xssRecords.find(row=>String(row.id)===$('xss-saved').value),true));
$('xss-form').addEventListener('submit',event=>{
  event.preventDefault();const source=$('xss-source').value;
  securityAction(async()=>{
    const response=await send('POST',api+'xss/payloads/',JSON.stringify({source}),{'Content-Type':'application/json'});response.method='POST';
    recordSecurity('xss','Lưu payload','201',response,response.status===201);
    if(response.status!==201){$('xss-save-status').textContent=response.data?.detail||'Không lưu được payload.';return;}
    xssRecords.push(response.data);xssSelect(response.data);$('xss-save-status').textContent='Đã lưu #'+response.data.id+'; chưa thực thi.';
  });
});
$('xss-unsafe').addEventListener('click',()=>securityAction(()=>runXss('vulnerable')));
$('xss-safe').addEventListener('click',()=>securityAction(()=>runXss('escaped')));
$('xss-html').addEventListener('click',()=>securityAction(async()=>{
  if(!xssSelected)return;
  const {viewer,httponly}=xssSessionParams();
  const response=await send('GET',api+'xss/render/'+xssSelected.id+'/?mode='+xssLastMode+'&run='+xssRunToken()+'&viewer='+encodeURIComponent(viewer)+'&httponly='+httponly);
  recordSecurity('xss','Xem HTML (văn bản)','200',response,response.status===200,'Inspector không thực thi HTML.');
}));
$('xss-refresh').addEventListener('click',()=>securityAction(xssRefresh));
$('xss-reset').addEventListener('click',()=>{
  if(securityBusy||!window.confirm('Khởi tạo lại dữ liệu giả? Payload đã lưu và CRUD chính được giữ nguyên.'))return;
  securityAction(async()=>{
    const response=await send('POST',api+'xss/data/reset/',JSON.stringify({confirm:true}),{'Content-Type':'application/json'});response.method='POST';
    recordSecurity('xss','Khởi tạo dữ liệu giả','200',response,response.status===200);
    if(response.status===200){xssDrawItems(response.data.items);xssComparisons.clear();xssDrawCompare();$('xss-verdict').textContent='Đã khởi tạo lại dữ liệu giả.';}
  });
});
xssChooseMethod('PATCH');syncXssControls();loadAuthCase();
