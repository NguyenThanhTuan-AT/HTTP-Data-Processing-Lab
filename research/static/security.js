/* Three independent experiments; all HTTP responses use the shared Inspector. */
const securityStates=Object.fromEntries(['auth','rate','xss'].map(key=>[key,{rows:[],snapshot:null}]));
let securityTab='auth',securityBusy=false;
const authCases={missing:['Thiếu xác thực','',401],invalid:['Sai xác thực','Bearer invalid',401],reader:['Reader thiếu quyền','Bearer lab-reader',403],writer:['Writer đủ quyền','Bearer lab-writer',200]};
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
  finally{securityBusy=false;controls.forEach(button=>{button.disabled=false;});await refreshEvents();}
}
function authPreview(){const value=$('auth-authorization').value;$('auth-headers').textContent=JSON.stringify(value?{Authorization:value}:{},null,2);}
function loadAuthCase(){ $('auth-authorization').value=authCases[$('auth-case').value][1];authPreview(); }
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
  const expected=normalized==='Bearer lab-writer'?200:normalized==='Bearer lab-reader'?403:401;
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
$('xss-form').addEventListener('submit',event=>{
  event.preventDefault();const message=$('security-message').value;
  securityAction(async()=>{const response=await send('POST',api+'xss/store/',JSON.stringify({fixture:'synthetic',message}),{'Content-Type':'application/json'});response.method='POST';recordSecurity('xss','Lưu fixture','201 tạo / 200 cập nhật',response,[200,201].includes(response.status)&&response.data?.stored===true);});
});
function compareStoredXSS(){
  $('xss-verdict').textContent='Đang chờ bằng chứng từ hai iframe…';
  // New WindowProxy objects prevent delayed messages from an earlier run being reused.
  ['xss-before','xss-after'].forEach(id=>{const old=$(id),frame=old.cloneNode(false);frame.removeAttribute('src');old.replaceWith(frame);});
  const before=$('xss-before').contentWindow,after=$('xss-after').contentWindow,seen={};
  return new Promise(resolve=>{
    let done=false;
    const finish=()=>{
      if(done)return;done=true;clearTimeout(timer);window.removeEventListener('message',handler);
      const complete='before'in seen&&'after'in seen,passed=complete&&seen.before===true&&seen.after===false;
      $('xss-verdict').textContent=passed?'PASS · Trước: thực thi; sau escape: không thực thi.':complete?'FAIL · Bằng chứng trước/sau không khớp.':'Chưa xác nhận · Không nhận đủ bằng chứng từ hai iframe.';
      const row={group:'TN04',case:'Stored XSS trình duyệt',expected:'trước true / sau false',actual:JSON.stringify(seen),passed,method:'GET iframe',latency_ms:'—',size_bytes:'—',note:complete?'Message đúng source/origin từ cả hai iframe':'Thiếu bằng chứng; kiểm tra đã lưu fixture và lỗi tải iframe'};
      results.push(row);securityStates.xss.rows.push(row);securityTable('xss');resolve();
    };
    const handler=event=>{
      if(event.origin!=='null'||event.data?.lab!=='stored-xss'||typeof event.data.executed!=='boolean')return;
      if(event.source===before)seen.before=event.data.executed;else if(event.source===after)seen.after=event.data.executed;else return;
      if('before'in seen&&'after'in seen)finish();
    };
    const timer=setTimeout(finish,7000);window.addEventListener('message',handler);
    const stamp=Date.now();$('xss-before').src=api+'xss/render/?mode=vulnerable&t='+stamp;$('xss-after').src=api+'xss/render/?mode=escaped&t='+stamp;
  });
}
$('xss-compare').addEventListener('click',()=>securityAction(compareStoredXSS));
loadAuthCase();
