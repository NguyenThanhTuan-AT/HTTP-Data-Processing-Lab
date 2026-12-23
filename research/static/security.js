// CSS và JavaScript
/* Three independent experiments; all HTTP responses use the shared Inspector. */
const securityStates=Object.fromEntries(['auth','rate','xss','community'].map(key=>[key,{rows:[],snapshot:null}]));
let securityTab='auth',securityBusy=false;
const authCases={missing:['Thiếu xác thực','',401],invalid:['Sai xác thực','Bearer invalid',401],reader:['Reader thiếu quyền','Bearer lab-reader',403],writer:['Writer đủ quyền','Bearer lab-writer',200]};
const authExtraCases={basic_reader:['Basic Auth · Reader thiếu quyền','Basic bGFiLXJlYWRlcjpkZW1v',403],basic_writer:['Basic Auth · Writer đủ quyền','Basic bGFiLXdyaXRlcjpkZW1v',200]};
function captureSecurityInspector(){return {request:inspectorRequest,response:inspectorResponse,fields:['metrics','request-view','response-headers','response-note'].map(id=>[id,$(id).textContent])};}
function restoreSecurityInspector(snapshot){
  if(!snapshot){clearInspector('Chưa gửi yêu cầu trong tab này.');return;}
  snapshot.fields.forEach(([id,value])=>{$(id).textContent=value;});
  inspectorRequest=snapshot.request||null;
  inspectorResponse=snapshot.response;
  if(typeof updateInspectorBadge==='function')updateInspectorBadge(snapshot.response?.status||null);
  renderResponseBody();resizeJSONDisplay($('request-view'));
}
function openXssPage(){
  if(securityBusy)return;
  securityTab='xss';
  restoreSecurityInspector(securityStates.xss.snapshot);
  if(!xssLoaded)securityAction(xssRefresh);
}
function selectSecurityTab(key){
  if(securityBusy||!securityStates[key])return;
  if(key==='xss'){openXssPage();return;}
  securityTab=key;
  document.querySelectorAll('[data-security-tab]').forEach(b=>{const active=b.dataset.securityTab===key;b.setAttribute('aria-selected',String(active));b.tabIndex=active?0:-1;});
  document.querySelectorAll('[data-security-panel]').forEach(p=>{p.hidden=p.dataset.securityPanel!==key;});
  restoreSecurityInspector(securityStates[key].snapshot);
}
document.querySelectorAll('[data-security-tab]').forEach(button=>{
  button.addEventListener('click',()=>selectSecurityTab(button.dataset.securityTab));
  button.addEventListener('keydown',event=>{
    const keys=['auth','rate'],index=keys.indexOf(securityTab);
    const next=event.key==='ArrowRight'?keys[(index+1)%2]:event.key==='ArrowLeft'?keys[(index+1)%2]:event.key==='Home'?keys[0]:event.key==='End'?keys[1]:null;
    if(next&&!securityBusy){event.preventDefault();selectSecurityTab(next);document.querySelector(`[data-security-tab="${next}"]`)?.focus();}
  });
});
document.querySelectorAll('[data-page="tn04"]').forEach(b=>b.addEventListener('click',()=>{
  if(securityBusy)return;
  if(['xss','community'].includes(securityTab))securityTab='auth';
  selectSecurityTab(securityTab);
}));
document.querySelectorAll('[data-page="xss-lab"]').forEach(b=>b.addEventListener('click',openXssPage));
function openCommunityPage(){
  if(securityBusy)return;
  securityTab='community';restoreSecurityInspector(securityStates.community.snapshot);
  if(typeof communityEnter==='function')securityAction(communityEnter);
}
document.querySelectorAll('[data-page="community-lab"]').forEach(b=>b.addEventListener('click',openCommunityPage));
function selectXssView(view){
  document.querySelectorAll('[data-xss-view]').forEach(b=>{const active=b.dataset.xssView===view;b.setAttribute('aria-selected',String(active));b.tabIndex=active?0:-1;});
  document.querySelectorAll('[data-xss-panel]').forEach(p=>{p.hidden=p.dataset.xssPanel!==view;});
}
document.querySelectorAll('[data-xss-view]').forEach(b=>b.addEventListener('click',()=>selectXssView(b.dataset.xssView)));
function securityTable(key){
  const holder=$('results-'+key);holder.replaceChildren();if(!securityStates[key].rows.length)return;
  const table=document.createElement('table'),head=document.createElement('tr');
  ['Lượt / ca kiểm tra','Expected','Actual','Kết quả','Ghi chú','Response'].forEach(label=>{const th=document.createElement('th');th.textContent=label;head.append(th);});table.append(head);
  securityStates[key].rows.forEach(row=>{
    const tr=document.createElement('tr');
    [row.case,row.expected,row.actual,row.passed===null?'Đã nhận':row.passed?'PASS':'FAIL',row.note].forEach((value,index)=>{const td=document.createElement('td');td.textContent=value;if(index===3&&row.passed!==null)td.className=row.passed?'pass':'fail';tr.append(td);});
    const td=document.createElement('td');if(row.snapshot){const button=document.createElement('button');button.type='button';button.textContent='Xem';button.addEventListener('click',()=>{if(!securityBusy){securityStates[key].snapshot=row.snapshot;restoreSecurityInspector(row.snapshot);window.openFloatingInspector?.();}});td.append(button);}tr.append(td);table.append(tr);
  });holder.append(table);
}
function recordSecurity(key,name,expected,response,passed,note=''){
  const snapshot=captureSecurityInspector();securityStates[key].snapshot=snapshot;
  const row={group:'TN04',case:name,expected,actual:response.status,passed,method:response.method||'GET',latency_ms:response.latency_ms,size_bytes:response.size_bytes,note};
  results.push(row);securityStates[key].rows.push({...row,snapshot});securityTable(key);
}
async function securityAction(action){
  if(securityBusy)return;securityBusy=true;
  if($('security-error'))$('security-error').textContent='';
  if($('xss-error'))$('xss-error').textContent='';
  if($('community-error'))$('community-error').textContent='';
  const controls=[...document.querySelectorAll('[data-security-tab],#tn04 button,#xss-lab button,#community-lab button')];controls.forEach(button=>{button.disabled=true;});
  try{await action();}catch(error){
    const msg='Lỗi phía client/kết nối: '+error.message;
    const target=securityTab==='community'?$('community-error'):securityTab==='xss'&&$('xss-error')?$('xss-error'):$('security-error');
    if(target)target.textContent=msg;
    securityStates[securityTab].snapshot=captureSecurityInspector();
  }
  finally{securityBusy=false;controls.forEach(button=>{button.disabled=false;});syncXssControls();if(typeof communitySyncControls==='function')communitySyncControls();await refreshEvents();if(typeof communityDrainView==='function')communityDrainView();}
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

/* Stored XSS: local iframe actions and a bounded parent-side HTTP bridge. */
const xssHttpMethods=['GET','POST','PUT','PATCH','DELETE'];
const xssDomOriginal='Nội dung bình luận gốc';
const xssTemplates={DOM:{text:'Nội dung đã được payload thay đổi'},COOKIE:{},GET:{},POST:{name:'Chuột',quantity:5},PUT:{id:1,name:'Laptop Pro',quantity:8},PATCH:{id:1,quantity:1},DELETE:{id:3}};
const xssNotes={
  DOM:'',
  COOKIE:'',
  GET:'',
  POST:'',
  PUT:'',
  PATCH:'',
  DELETE:'',
  CUSTOM:''
};
let xssRecords=[],xssSelected=null,xssLoaded=false,xssComparisons=new Map(),xssLastMode='escaped';
function xssSample(method){
  if(method==='CUSTOM')return '<script>\n  lab.sequence('+JSON.stringify([{action:'DOM',params:{text:'Nội dung đã được payload thay đổi'}},{action:'COOKIE',params:{}},{method:'POST',params:{name:'USB',quantity:12}},{method:'GET',params:{}}],null,2)+');\n</script>';
  return '<script>\n  lab.demo('+JSON.stringify(method)+', '+JSON.stringify(xssTemplates[method])+');\n</script>';
}
function xssChooseMethod(method){
  $('xss-source').value=xssSample(method);$('xss-method-note').textContent=xssNotes[method]||'';
  document.querySelectorAll('[data-xss-method]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.xssMethod===method)));
  $('xss-save-status').textContent='';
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
  const c=xssSelected&&xssComparisons.get(xssComparisonKey(xssSelected));
  const visible=Boolean(c?.source===xssSelected?.source&&c?.vulnerable&&c?.escaped);
  $('xss-comparison').hidden=!visible;
  if($('xss-comparison-hint'))$('xss-comparison-hint').hidden=visible;
  if(!visible)return;
  const {viewer,httponly}=xssSessionParams();
  $('xss-comparison-context').textContent=`Người xem: ${viewer} · Cờ Cookie HttpOnly: ${httponly==='1'?'BẬT':'TẮT'}.`;
  const body=$('xss-comparison-rows');body.replaceChildren();
  for(const [label,key] of [['Script thực thi','executed'],['Nội dung trang (DOM)','dom'],['Cookie phiên (mô phỏng)','cookie'],['HTTP Status (kỳ vọng / thực tế)','requests'],['Quyền truy cập API','permission'],['Dữ liệu SQLite thay đổi','impact'],['Số bản ghi trước / sau','counts']]){
    const tr=document.createElement('tr');[label,c.vulnerable[key],c.escaped[key]].forEach(value=>{const td=document.createElement('td');td.textContent=value;tr.append(td);});body.append(tr);
  }
}
function setAttackerLoot(badgeText, kind, message){
  const badge=$('xss-loot-badge'), log=$('xss-attacker-log');
  if(badge){badge.textContent=badgeText;badge.className='xss-selected-pill'+(kind?' '+kind:'');}
  if(log)log.textContent=message;
}
function updateVictimUrl(row, mode='') {
  const bar = $('victim-url');
  if (!bar) return;
  if (!row) {
    bar.textContent = '/api/research/xss/render/{id}/ · Khung bình luận cô lập (sandbox)';
    return;
  }
  const {viewer, httponly} = xssSessionParams();
  const modePart = mode ? `mode=${mode}&` : '';
  bar.textContent = `${api}xss/render/${row.id}/?${modePart}viewer=${viewer}&httponly=${httponly}`;
}
function xssSelect(row,loadEditor=false){
  xssSelected=row||null;$('xss-selected').textContent=row?'Payload đang cài: #'+row.id+' · '+row.method:'Chưa có payload được chọn';
  if(loadEditor&&row){xssChooseMethod(row.method);$('xss-source').value=row.source;$('xss-save-status').textContent='Đang xem payload #'+row.id;}
  $('xss-frame').hidden=true;
  if($('xss-placeholder'))$('xss-placeholder').hidden=false;
  $('xss-snapshot-details').hidden=true;
  $('xss-verdict').textContent='';
  updateVictimUrl(row);
  if(row)setAttackerLoot('Đã cài #'+row.id,'',`Payload #${row.id} (${row.method}) đang lưu trong SQLite.`);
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
const xssCredentials={victim_demo:'Bearer xss-user-demo',lab_admin:'Bearer xss-admin-demo'};
function xssHeaders(viewer){return Object.hasOwn(xssCredentials,viewer)?{Authorization:xssCredentials[viewer]}:{};}
function xssExpectedStatus(viewer,method){
  if(method==='GET')return 200;
  if(viewer==='guest')return 401;
  if(viewer==='victim_demo'&&method==='DELETE')return 403;
  return method==='POST'?201:200;
}
function xssComparisonKey(row,viewer=xssSessionParams().viewer,httponly=xssSessionParams().httponly){return `${row.id}|${viewer}|${httponly}`;}
function xssContextChanged(){
  const {viewer}=xssSessionParams();
  $('xss-policy').textContent=({
    guest:'guest: GET · ghi → 401',
    victim_demo:'victim_demo: GET, POST, PUT, PATCH · DELETE → 403',
    lab_admin:'lab_admin: GET, POST, PUT, PATCH, DELETE'
  })[viewer];
  updateVictimUrl(xssSelected);
  xssDrawCompare();
  $('xss-frame').hidden=true;
  if($('xss-placeholder'))$('xss-placeholder').hidden=false;
  $('xss-snapshot-details').hidden=true;
  $('xss-verdict').textContent='';
}
function xssLocalExpected(ops,viewer,httponly,executed){
  if(!executed)return [];
  let text=xssDomOriginal;
  const local=[];
  ops.forEach((op,index)=>{
    if(op.action==='DOM'){
      const next=op.params.text;
      local.push({index,action:'DOM',result:text===next?'unchanged':'changed',text:next});
      text=next;
    }else if(op.action==='COOKIE'){
      local.push({index,action:'COOKIE',result:viewer==='guest'?'absent':httponly==='1'?'blocked':'readable'});
    }
  });
  return local;
}
function xssFrameEvidence(row,mode,run){
  const old=$('xss-frame'),frame=old.cloneNode(false);frame.removeAttribute('src');frame.hidden=false;old.replaceWith(frame);
  if($('xss-placeholder'))$('xss-placeholder').hidden=true;
  const source=frame.contentWindow;
  const {viewer,httponly}=xssSessionParams();
  return new Promise(resolve=>{
    let done=false;
    const finish=value=>{if(done)return;done=true;clearTimeout(timer);window.removeEventListener('message',handler);resolve(value);};
    const handler=event=>{
      const data=event.data;
      if(event.source!==source||event.origin!=='null'||data?.lab!=='stored-xss-v2'||data.run!==run||typeof data.executed!=='boolean')return;
      if(Object.keys(data).sort().join(',')!=='executed,httponly,lab,local,ops,run,viewer')return;
      if(data.viewer!==viewer||data.httponly!==(httponly==='1'))return;
      if(data.executed!==(mode==='vulnerable'))return;
      if(!data.executed&&data.ops!==null)return;
      const expectedLocal=xssLocalExpected(row.ops,viewer,httponly,data.executed);
      if(!Array.isArray(data.local)||data.local.length!==expectedLocal.length)return;
      if(data.executed&&(!Array.isArray(data.ops)||data.ops.length!==row.ops.length))return;
      try{
        if(data.executed&&JSON.stringify(data.ops)!==JSON.stringify(row.ops))return;
        if(JSON.stringify(data.local)!==JSON.stringify(expectedLocal))return;
      }catch{return;} // Structured-clone messages can include cyclic or non-JSON values.
      finish({executed:data.executed,local:data.local,viewer,httponly});
    };
    const timer=setTimeout(()=>finish(null),7000);window.addEventListener('message',handler);
    frame.src=api+'xss/render/'+row.id+'/?mode='+mode+'&run='+run+'&viewer='+encodeURIComponent(viewer)+'&httponly='+httponly;
  });
}
async function xssApply(op,viewer,expected,rowId){
  // The frame reports execution and operations; the parent verifies them against the stored, validated operations.
  // No destinations, credentials, or arbitrary commands can be supplied by the frame.
  const method=op.method,p=op.params;let path=api+'xss/data/',body=null,headers=xssHeaders(viewer);
  if(!xssHttpMethods.includes(method)||Object.hasOwn(op,'action'))throw Error('Method ngoài phạm vi Lab.');
  if(method==='GET'||method==='DELETE'){
    const query=new URLSearchParams();
    if(p.id!==undefined)query.set('id',String(p.id));
    if(method==='DELETE'&&Array.isArray(p.ids))query.set('ids',p.ids.join(','));
    if(method==='DELETE'&&p.all===true)query.set('all','true');
    if(query.toString())path+='?'+query;
  }else{body=JSON.stringify(p);headers['Content-Type']='application/json';}
  const response=await send(method,path,body,headers);response.method=method;
  recordSecurity('xss','Payload #'+rowId+' · '+method,expected,response,response.status===expected,viewer+' · API dữ liệu giả; '+JSON.stringify(p));
  return {method,status:response.status,expected,data:response.data,snapshot:captureSecurityInspector()};
}
function xssExpectedForData(viewer,op,items){
  const status=xssExpectedStatus(viewer,op.method);
  if(status>=400)return status;
  if(op.method==='POST'&&items.length>=500)return 409;
  if(op.params.id!==undefined&&!items.some(item=>item.id===op.params.id))return 404;
  return status;
}
function xssTrackData(items,op,response){
  if(response.status>=400)return items;
  const p=op.params;
  if(op.method==='POST')return [...items,response.data];
  if(op.method==='PUT'||op.method==='PATCH')return items.map(item=>item.id===p.id?{...item,...p}:item);
  if(op.method==='DELETE')return p.all?[]:items.filter(item=>p.id!==item.id&&!p.ids?.includes(item.id));
  return items;
}
async function runXss(mode){
  if(!xssSelected)return;
  const row=xssSelected; xssLastMode=mode;
  updateVictimUrl(row, mode);
  const httpOps=row.ops.filter(op=>xssHttpMethods.includes(op.method)&&!Object.hasOwn(op,'action'));
  const hasDOM=row.ops.some(op=>op.action==='DOM'),hasCookie=row.ops.some(op=>op.action==='COOKIE');
  $('xss-verdict').textContent='Đang tải môi trường thực thi cô lập…';
  // Observation GETs are for HTTP cases only; DOM/COOKIE never call the data API.
  const before=httpOps.length?await xssSnapshot():null;
  const run=xssRunToken(),evidence=await xssFrameEvidence(row,mode,run);
  if(evidence===null){$('xss-verdict').textContent='Chưa xác nhận: không nhận được bằng chứng hợp lệ từ iframe. Không gửi thao tác HTTP của payload.';return;}
  const {executed,local,viewer,httponly}=evidence;
  const requests=[];
  let working=before;
  if(executed){
    for(const op of httpOps){
      const expected=xssExpectedForData(viewer,op,working);
      const response=await xssApply(op,viewer,expected,row.id);
      requests.push(response);working=xssTrackData(working,op,response);
    }
  }
  const after=httpOps.length?await xssSnapshot():null;
  $('xss-snapshot-details').hidden=before===null;
  if(after){xssDrawItems(after);$('xss-before').textContent=JSON.stringify(before,null,2);$('xss-after').textContent=JSON.stringify(after,null,2);}
  const changed=before!==null&&JSON.stringify(before)!==JSON.stringify(after);
  const statusMatch=requests.every(r=>r.status===r.expected);
  const shouldNotChange=!requests.some(r=>r.method!=='GET'&&r.status<400);
  const passed=statusMatch&&(!shouldNotChange||!changed);
  const summary=requests.map(r=>`${r.method} ${r.expected} / ${r.status}`).join(' → ');
  const domResults=local.filter(r=>r.action==='DOM');
  const cookieResults=local.filter(r=>r.action==='COOKIE');
  const dom=!hasDOM?'Không yêu cầu':!executed?'Không (đã escape)':domResults.map(r=>r.result==='changed'?'Có: '+r.text:'Không đổi: '+r.text).join(' → ');
  const cookie=!hasCookie?'Không yêu cầu':!executed?'Không đọc (đã escape)':cookieResults.map(r=>({absent:'Không có cookie phiên (Guest)',blocked:'Bị chặn bởi HttpOnly (mô phỏng)',readable:'Đọc được cookie phiên giả lập'})[r.result]).join(' → ');
  const permission=requests.length?requests.map(r=>r.method+': '+(r.status===401?'Thiếu xác thực (401)':r.status===403?'Thiếu quyền (403)':r.status<500?'Đã qua kiểm tra quyền':'Lỗi server')).join(' · '):'Không áp dụng';
  const data={executed:executed?'Có':'Không',dom,cookie,requests:summary||(httpOps.length?'Không gửi (đã escape)':'Không yêu cầu'),permission,impact:changed?'Có':before?'Không':'Không có thao tác ghi (không đo lại)',counts:before?before.length+' → '+after.length:'Không áp dụng'};
  const key=xssComparisonKey(row,viewer,httponly),old=xssComparisons.get(key),c=old?.source===row.source?old:{source:row.source};c[mode]=data;xssComparisons.set(key,c);xssDrawCompare();
  $('xss-verdict').textContent=(executed?'Script đã thực thi':'Đã escape; script không thực thi')+' · DOM: '+dom+' · Cookie: '+cookie+' · HTTP: '+data.requests+' · SQLite: '+data.impact+' · '+(passed?'PASS':'FAIL')+'.';
  if(!executed){
    setAttackerLoot('Bị vô hiệu hóa','loot-safe',`Website bật Output Encoding (Có escape): bình luận chứa mã độc chỉ hiện dưới dạng văn bản thuần trên màn hình ${viewer}; kẻ tấn công không thu được gì.`);
  }else{
    const hits=[];
    if(domResults.some(r=>r.result==='changed'))hits.push('đã sửa nội dung bài viết trên màn hình nạn nhân');
    if(cookieResults.some(r=>r.result==='readable'))hits.push('đã đọc được cookie phiên giả lập của '+viewer);
    if(requests.some(r=>r.status<400))hits.push('đã gọi API thành công ('+requests.filter(r=>r.status<400).map(r=>r.method+' '+r.status).join(', ')+')');
    const blocks=[];
    if(cookieResults.some(r=>r.result==='blocked'))blocks.push('HttpOnly chặn đọc cookie');
    if(requests.some(r=>r.status===401||r.status===403))blocks.push('Backend chặn quyền ('+requests.filter(r=>r.status===401||r.status===403).map(r=>r.method+' '+r.status).join(', ')+')');
    if(hits.length)setAttackerLoot('Khai thác thành công','loot-hit',`Victim (${viewer}) vừa mở trang có lỗ hổng: Attacker ${hits.join('; ')}.${blocks.length?' (Bị chặn 1 phần: '+blocks.join(', ')+')':''}`);
    else setAttackerLoot('Bị chặn bởi phòng thủ','loot-safe',`Script có chạy trên trình duyệt ${viewer}, nhưng không đạt mục tiêu vì: ${blocks.join('; ')||'không có dữ liệu/cookie phù hợp'}.`);
  }
  if(requests.length)restoreSecurityInspector(requests.at(-1).snapshot);
  else clearInspector(httpOps.length?'Có escape: payload không gửi HTTP Request. Xem SQLite trước/sau hoặc Xem HTML Response.':'Payload cục bộ: không có HTTP Request dữ liệu. Dùng Xem HTML Response để đọc HTML iframe.');
  const result={group:'TN04',case:'Payload #'+row.id+' · '+mode+' · '+viewer,expected:mode==='vulnerable'?'Hành vi theo payload':'Không thực thi / không thay đổi',actual:JSON.stringify(data),passed,method:'GET iframe',latency_ms:'—',size_bytes:'—',note:`HttpOnly mô phỏng=${httponly==='1'?'ON':'OFF'}; ${httpOps.length?'GET quan sát SQLite không tính vào HTTP của payload.':'Không gọi API dữ liệu.'}`};
  results.push(result);securityStates.xss.rows.push(result);securityStates.xss.snapshot=captureSecurityInspector();securityTable('xss');
}
document.querySelectorAll('[data-xss-method]').forEach(b=>b.addEventListener('click',()=>xssChooseMethod(b.dataset.xssMethod)));
$('xss-saved').addEventListener('change',()=>xssSelect(xssRecords.find(row=>String(row.id)===$('xss-saved').value),true));
$('xss-viewer').addEventListener('change',xssContextChanged);
$('xss-httponly').addEventListener('change',xssContextChanged);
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
  window.openFloatingInspector?.();
}));
$('xss-refresh').addEventListener('click',()=>securityAction(xssRefresh));
$('xss-reset').addEventListener('click',()=>{
  if(securityBusy||!window.confirm('Khởi tạo lại dữ liệu giả? Payload đã lưu và CRUD chính được giữ nguyên.'))return;
  securityAction(async()=>{
    const response=await send('POST',api+'xss/data/reset/',JSON.stringify({confirm:true}),{...xssHeaders('lab_admin'),'Content-Type':'application/json'});response.method='POST';
    recordSecurity('xss','Khởi tạo dữ liệu giả','200',response,response.status===200);
    if(response.status===200){xssDrawItems(response.data.items);xssComparisons.clear();xssDrawCompare();$('xss-snapshot-details').hidden=true;$('xss-frame').hidden=true;$('xss-verdict').textContent='Đã khởi tạo lại dữ liệu giả.';}
  });
});
xssChooseMethod('DOM');syncXssControls();loadAuthCase();
