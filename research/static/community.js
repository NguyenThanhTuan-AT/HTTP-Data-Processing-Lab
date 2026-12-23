/* Trusted comment UI. No user content is assigned to HTML or iframe. */
const communityBase=api+'xss/community/';
let communityTab='session';
let communityCsrf='';
let communityProfile={username:'Guest',role:'guest',authenticated:false};
let communitySelected=null;
let communityRowsCache=null,integrityOverlay=null;
let communityPendingView=null,communityUiImpact=false;
let communityRequestEpoch=0,communityPassiveBusy=false;
const communitySamples={text:'Sản phẩm hoạt động ổn định.',format:'<b>Sản phẩm rất tốt!</b>',special:'Kiểm thử ký tự: < > & " \'',inert:'<script type="text/plain">Mẫu văn bản kiểm thử</script>'};
let communityCatalog={};
const communityTabs=[...document.querySelectorAll('[data-community-tab]')];
const communityPanels=[...document.querySelectorAll('[data-community-panel]')];

function communityShowTab(key){
  if(key!=='comments'&&communityUiImpact)communityClearSelection();
  communityTab=key;
  communityTabs.forEach(button=>{
    const active=button.dataset.communityTab===key;
    button.setAttribute('aria-selected',String(active));button.tabIndex=active?0:-1;
  });
  communityPanels.forEach(panel=>{panel.hidden=panel.dataset.communityPanel!==key;});
}
function communitySelect(key){
  if(securityBusy)return;
  communityShowTab(key);
  securityAction(communityEnter);
}
communityTabs.forEach((button,index)=>{
  button.addEventListener('click',()=>communitySelect(button.dataset.communityTab));
  button.addEventListener('keydown',event=>{
    const next=event.key==='ArrowRight'?(index+1)%communityTabs.length:event.key==='ArrowLeft'?(index+communityTabs.length-1)%communityTabs.length:event.key==='Home'?0:event.key==='End'?communityTabs.length-1:null;
    if(next!==null&&!securityBusy){event.preventDefault();communityTabs[next].focus();communitySelect(communityTabs[next].dataset.communityTab);}
  });
});

async function communitySend(method,path,body=null){
  communityRequestEpoch++;
  const response=await send(method,communityBase+path,body===null?null:JSON.stringify(body),body===null?{}:{'Content-Type':'application/json'},{csrf:communityCsrf});
  if(typeof response.data?.csrf_token==='string')communityCsrf=response.data.csrf_token;
  response.method=method;
  // The Inspector masks secrets; only status and endpoint enter the result log.
  recordSecurity('community','Community '+method+' '+path,'Theo phản hồi',response,null);
  return response;
}
function communityIdentity(data){
  if(!data||typeof data.username!=='string')return;
  if(communityProfile.username!==data.username||communityProfile.authenticated!==data.authenticated){communityPendingView=null;communityClearSelection();$('community-cookie-events-rows').replaceChildren();$('community-cookie-events-status').textContent='';}
  communityProfile=data;
  if(data.authenticated)$('community-session-impact-alert').hidden=true;
  const role={member:'Người dùng',moderator:'Quản trị bình luận',guest:'Chưa đăng nhập'}[data.role]||data.role;
  const message=(data.display_name||data.username)+' — '+role;
  $('community-identity').textContent=message;
  $('community-auth-hint').textContent=data.authenticated?'Chọn bình luận để xem hoặc chọn mẫu mới để đăng.':'Đăng nhập để thêm bình luận. Khách chỉ có quyền đọc.';
  $('community-session-status').textContent=message;
  communitySyncControls();
}
// Only the reader's own ordinary demo session, following the fixed lab observation.
async function communityDemoLogout(row,profile){
  const allowed=['attacker_demo','victim_demo'];
  if(!profile?.authenticated||!allowed.includes(profile.username)||profile.role!=='member'||
     row.sample_kind!=='session'||!allowed.includes(row.author)||row.author===profile.username||
     communityProfile.username!==profile.username||!communityProfile.authenticated)return {applied:false,confirmed:false};
  const response=await communitySend('POST','logout/');
  if(response.status!==200||response.data?.authenticated!==false)return {applied:true,confirmed:false,http:response.status};
  communityIdentity(response.data);
  communityPendingView=null;
  communityShowTab('session');
  $('community-username').value=profile.username;
  const alert=$('community-session-impact-alert');
  alert.hidden=false;alert.textContent='Phiên demo đã được đăng xuất. Đang kiểm tra lại trạng thái máy chủ…';
  let check;
  try{check=await communitySend('GET','session/');}catch(error){
    alert.textContent='Đã nhận phản hồi đăng xuất nhưng chưa xác nhận được phiên qua GET. Vui lòng tải lại trang.';
    return {applied:true,confirmed:false,http:response.status};
  }
  const confirmed=check.status===200&&check.data?.authenticated===false&&check.data?.username==='Guest';
  if(confirmed)communityIdentity(check.data);
  alert.hidden=false;alert.textContent=confirmed?'Thực nghiệm 4: Phiên đăng nhập demo đã kết thúc. Hãy đăng nhập lại để sử dụng quyền gửi, sửa hoặc xóa bình luận.':'Chưa xác nhận được đăng xuất qua GET. Vui lòng tải lại trang để kiểm tra.';
  return {applied:true,confirmed,http:response.status,verification:check.status};
}
function communityPermissions(){
  const authenticated=communityProfile.authenticated===true;
  const owner=authenticated&&communitySelected?.author===communityProfile.username;
  return {POST:authenticated&&!communitySelected,PUT:!!owner,PATCH:!!owner,
    DELETE:!!(communitySelected&&authenticated&&(owner||communityProfile.role==='moderator'))};
}
// Trusted, fixed presentation of a verified sandbox observation. Never execute
// stored code in the main document or grant permission to perform a request.
function communityUiImpactSet(active){
  const bar=$('community-method-actions');
  const order=active?['delete','post','put','patch','unselect']:['post','put','patch','delete','unselect'];
  communityUiImpact=active;
  bar.replaceChildren(...order.map(key=>$('community-'+key)));
  bar.dataset.impact=active?'true':'false';
  $('community-put').hidden=active;
  $('community-patch').hidden=active;
  $('community-post').textContent=active?'Không thể gửi (POST)':'Gửi (POST)';
  $('community-view-status').dataset.impact=active?'true':'false';
  communitySyncControls();
}
function communityUiImpactSnapshot(){
  const bar=$('community-method-actions');
  const labels=new Map(['post','put','patch','delete','unselect'].map(key=>[$('community-'+key),key.toUpperCase()]));
  const nodes=[...bar.children].filter(node=>labels.has(node)&&!node.hidden);
  const color=node=>typeof getComputedStyle==='function'?getComputedStyle(node).backgroundColor:'Chưa đo';
  return {methods:nodes.filter(node=>labels.get(node)!=='UNSELECT').map(node=>labels.get(node)).join(', '),
    post:$('community-post').textContent,disabled:$('community-post').disabled,
    color:color($('community-post')),deleteColor:color($('community-delete')),
    marker:bar.dataset.impact==='true'};
}
function communitySyncControls(){
  const permissions=communityPermissions();
  for(const [method,allowed] of Object.entries(permissions))$('community-'+method.toLowerCase()).disabled=securityBusy||!allowed;
  if(communityUiImpact)for(const method of ['post','put','patch','delete'])$('community-'+method).disabled=true;
  $('community-source').readOnly=securityBusy||communityUiImpact||!(permissions.POST||permissions.PUT);
  $('community-sample').disabled=securityBusy||!communityProfile.authenticated;
  $('community-unselect').disabled=securityBusy||!communitySelected;
  $('community-permission-check').disabled=securityBusy||!communitySelected;
  $('community-signin').disabled=securityBusy||communityProfile.authenticated;
  $('community-logout').disabled=securityBusy||!communityProfile.authenticated;
  $('community-username').disabled=securityBusy||communityProfile.authenticated;
  $('community-password').disabled=securityBusy||communityProfile.authenticated;
  document.querySelectorAll('#community-rows tr[data-comment-id]').forEach(row=>{
    row.setAttribute('aria-current',String(Number(row.dataset.commentId)===communitySelected?.id));
  });
}
function communitySampleInfo(key){
  const data=communityCatalog[key];$('community-sample-info').hidden=!data;$('community-sample-info').open=false;$('community-source').rows=data?Math.min(18,Math.max(5,data.source.split('\n').length+1)):4;
  if(data){$('community-sample-title').textContent='Hướng dẫn: '+data.title;$('community-sample-goal').textContent=data.goal;$('community-sample-explain').textContent=data.explanation;$('community-sample-expected').textContent=data.expected;}
}
function communityClearSelection(){
  if(communityUiImpact)communityUiImpactSet(false);
  integrityOverlayClear();
  communitySampleInfo(null);
  if(typeof observationResetPreview==='function')observationResetPreview();
  communitySelected=null;
  $('community-source').value='';
  $('community-sample').value='text';
  $('community-selection').textContent='Chưa chọn bình luận.';
  $('community-view-status').textContent='';
  $('community-permission-result').hidden=true;
  communitySyncControls();
}
async function communityView(id){
  if(communityUiImpact)communityUiImpactSet(false);
  integrityOverlayClear();
  await communityWho();
  const response=await communitySend('GET','comments/'+id+'/');
  if(response.status!==200){communityClearSelection();$('community-comment-status').textContent='HTTP '+response.status;return;}
  communitySelected=response.data;
  $('community-permission-result').hidden=true;
  $('community-readback').hidden=true;
  $('community-source').value=communitySelected.source;
  $('community-sample').value=Object.hasOwn(communityCatalog,communitySelected.sample_kind)?communitySelected.sample_kind:'text';
  communitySampleInfo(communitySelected.sample_kind);
  $('community-selection').textContent='#'+communitySelected.id+' — '+(communitySelected.author_display||communitySelected.author);
  $('community-comment-status').textContent='HTTP '+response.status;
  $('community-view-status').textContent=communitySelected.sample_kind?((/-v[12]$/.test(communitySelected.sample_kind))||communitySelected.sample_kind==='legacy-dom'?'Đã nhận diện mẫu phiên bản cũ. Vẫn quan sát tự động; chọn mẫu mới để xem thực nghiệm hiện tại.':'Đã nhận diện mẫu. Đang quan sát tự động…'):'Bình luận thường hoặc mẫu đã bị sửa. Chỉ hiển thị văn bản; không thực thi JavaScript tùy ý.';
  communitySyncControls();
  if(typeof observeCommunity==='function')await observeCommunity(communitySelected,communityProfile.display_name||communityProfile.username);
}
function communityRequestView(id){
  if(securityBusy){communityPendingView=id;$('community-view-status').textContent='Đang tải dữ liệu; sẽ tự động xem bình luận #'+id+' khi tải xong.';return;}
  communityPendingView=null;
  return securityAction(()=>communityView(id));
}
function communityDrainView(){
  if(communityPendingView===null)return;
  const id=communityPendingView;communityPendingView=null;
  if(securityTab==='community'&&communityTab==='comments'&&!$('community-lab').hidden)return communityRequestView(id);
}
async function communityWho(){
  try{
    const response=await communitySend('GET','session/');
    if(response.status!==200)throw Error('Không xác nhận được phiên.');
    communityIdentity(response.data);
  }catch(error){
    communityIdentity({username:'Guest',role:'guest',authenticated:false});
    throw error;
  }
}
function integrityOverlayClear(){
  if(!integrityOverlay)return;
  integrityOverlay=null;
  if(communityRowsCache)communityDraw(communityRowsCache);
}
function integrityOverlayShow(target){
  if(!target||target.author!==communityProfile.username||target.armed||!communityRowsCache)return false;
  const original=communityRowsCache.comments.find(row=>row.id===target.source_comment_id&&row.author===target.author&&row.source===target.original_source);
  if(!original)return false;
  integrityOverlay=target;communityDraw(communityRowsCache);
  const affected=Array.from($('community-rows').children).find(tr=>tr.dataset.commentId===String(target.source_comment_id));
  affected?.scrollIntoView?.({block:'nearest'});return true;
}
function communityDate(value){
  const date=new Date(value);
  return value&&!Number.isNaN(date.getTime())?date.toLocaleString('vi-VN'):'—';
}
function communityDraw(data){
  if(!Array.isArray(data?.comments))return;
  communityRowsCache=data;
  if(integrityOverlay&&!data.comments.some(row=>row.id===integrityOverlay.source_comment_id&&row.author===integrityOverlay.author&&row.source===integrityOverlay.original_source))integrityOverlay=null;
  if(typeof data.fixture==='string')communitySamples.fixture=data.fixture;
  if(data.samples&&typeof data.samples==='object'){communityCatalog=data.samples;for(const [key,sample] of Object.entries(data.samples))if(typeof sample.source==='string')communitySamples[key]=sample.source;}
  $('community-product').textContent=data.product.name;
  const holder=$('community-rows');holder.replaceChildren();
  data.comments.forEach(row=>{
    const tr=document.createElement('tr');
    tr.dataset.commentId=String(row.id);
    tr.tabIndex=0;
    tr.setAttribute('aria-label','Bình luận số '+row.id);
    tr.setAttribute('aria-current',String(row.id===communitySelected?.id));
    const changed=integrityOverlay&&row.id===integrityOverlay.source_comment_id&&row.author===integrityOverlay.author&&row.source===integrityOverlay.original_source;
    [row.id,row.author_display||row.author,changed?integrityOverlay.source:row.source,communityDate(row.created_at)].forEach((value,i)=>{
      const cell=document.createElement('td');cell.textContent=String(value);
      if(i===2&&!changed&&row.sample_kind&&typeof row.source==='string'){
        const sampleTitle=communityCatalog[row.sample_kind]?.title||'Mẫu XSS phiên bản trước';
        cell.textContent=sampleTitle;
        cell.className='community-sample-cell';
        const hint=document.createElement('small');hint.textContent='Bấm để xem mã và thực nghiệm';cell.append(hint);
      }else if(i===2&&!changed&&typeof row.source==='string'&&row.source.length>220){
        cell.textContent=row.source.slice(0,220)+'…';
        const hint=document.createElement('small');hint.textContent='Bấm để đọc toàn bộ';cell.append(hint);
      }
      if(changed&&i===2){cell.className='review-changed integrity-overlaid';const label=document.createElement('small');label.className='integrity-overlay-label';label.textContent='Bản ghi thực nghiệm · gốc giữ nguyên';cell.append(label);}
      tr.append(cell);
    });
    const view=()=>communityRequestView(row.id);
    tr.addEventListener('click',view);
    tr.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();view();}});
    holder.append(tr);
  });
}
async function communityRefresh(){
  const response=await communitySend('GET','comments/');
  communityDraw(response.data);
  if(Array.isArray(response.data?.comments)&&communitySelected&&!response.data.comments.some(row=>row.id===communitySelected.id))communityClearSelection();
  return Array.isArray(response.data?.comments)?response.data.comments:null;
}
async function cookieEventsRefresh(){
  const holder=$('community-cookie-events-rows'),status=$('community-cookie-events-status');
  holder.replaceChildren();
  if(!communityProfile.authenticated){status.textContent='Đăng nhập để xem nhật ký của mẫu đã đăng.';return;}
  const response=await communitySend('GET','cookie-events/');
  if(response.status!==200||!Array.isArray(response.data?.events)){status.textContent='Không tải được nhật ký: HTTP '+response.status;return;}
  const yesNo=v=>v===true?'Có':v===false?'Không':'Chưa xác nhận';
  for(const e of response.data.events){
    const tr=document.createElement('tr');
    for(const value of [communityDate(e.time),'#'+e.sample_id,e.reader_display,yesNo(e.http_visible)+' / '+yesNo(e.http_httponly),yesNo(e.js_visible)+' / '+yesNo(e.js_httponly)]){
      const td=document.createElement('td');td.textContent=value;tr.append(td);
    }
    const risk=document.createElement('td');
    const exposed=e.js_visible===true||e.js_httponly===true;
    risk.textContent=exposed?'CẢNH BÁO: Có nguy cơ lộ Cookie thử nghiệm':'Chưa xác nhận nguy cơ';
    risk.className=exposed?'cookie-risk-danger':'cookie-risk-unknown';
    tr.append(risk);holder.append(tr);
  }
  status.textContent=response.data.events.length?response.data.events.length+' kết quả kiểm thử gần nhất.':'Chưa có người đọc nào báo cáo kết quả kiểm thử cho mẫu của bạn.';
}
$('community-cookie-events-refresh').addEventListener('click',()=>securityAction(async()=>{await communityWho();await cookieEventsRefresh();}));
async function communityEnter(){
  if(communityTab==='experiment'){await communityWho();await cookieEventsRefresh();return;}
  if(communityTab==='defense')return;
  await communityWho();
  if(communityTab==='comments')await communityRefresh();
}
async function communityMutate(method){
  await communityWho();
  if(communityUiImpact||!communityPermissions()[method]){communitySyncControls();return;}
  let path='comments/';
  if(method!=='POST'){
    const id=Number(communitySelected?.id);
    if(!Number.isSafeInteger(id)||id<1)throw Error('Chọn ID hợp lệ.');
    path+=id+'/';
    if(method==='DELETE'&&!window.confirm('Xóa bình luận đã chọn?'))return;
  }
  const before=await communityRefresh();
  const response=await communitySend(method,path,method==='DELETE'?null:{source:$('community-source').value});
  const snapshot=captureSecurityInspector();
  $('community-comment-status').textContent='HTTP '+response.status+(response.data?.detail?' — '+response.data.detail:'');
  if(response.status>=200&&response.status<300){
    communityClearSelection();
    if(method==='POST')$('community-view-status').textContent=response.data?.sample_kind?'Đã lưu mẫu '+(communityCatalog[response.data.sample_kind]?.title||response.data.sample_kind)+'. Người xem bấm vào bình luận để quan sát tự động.':'Đã lưu bình luận dạng văn bản; không có mẫu thực thi hợp lệ.';
  }
  const after=await communityRefresh();
  const recordId=method==='POST'?response.data?.id:Number(path.split('/')[1]);
  if(typeof observationAdd==='function'){
    const prior=before?.find(row=>row.id===recordId),next=after?.find(row=>row.id===recordId);
    const evidence=before===null||after===null?'Chưa xác nhận dữ liệu GET':('Trước: '+(prior?'có bản ghi':'không có')+'; sau: '+(next?'có bản ghi':'không có')+(prior&&next?'; nội dung '+(prior.source===next.source?'giữ nguyên':'đã thay đổi'):''));
    const known=before!==null&&after!==null;
    const matched=known&&(method==='POST'?!!next&&next.source===response.data?.source:method==='DELETE'?!!prior&&!next:!!prior&&!!next&&next.source===response.data?.source);
    const passed=response.status>=200&&response.status<300&&matched;
    observationAdd(recordId??null,communityProfile.display_name||communityProfile.username,method+' bình luận','HTTP '+response.status+'; '+evidence+'; '+(!known?'Chưa xác nhận':passed?'PASS':'FAIL'),snapshot,prior?.author_display||next?.author_display||communityProfile.display_name||communityProfile.username,{before:prior??null,after:next??null,http:response.status,status:!known?'Chưa xác nhận':passed?'PASS':'FAIL'});
  }
  const summarize=rows=>rows===null?'Chưa xác nhận':JSON.stringify({count:rows.length,comment:rows.find(row=>row.id===recordId)??null},null,2);
  $('community-before').textContent=summarize(before);$('community-after').textContent=summarize(after);$('community-readback').hidden=false;
  restoreSecurityInspector(snapshot);securityStates.community.snapshot=snapshot;
}
async function communityCheckPermissions(){
  await communityWho();
  const selected=communitySelected;if(!selected)return;
  const path='comments/'+selected.id+'/permissions/';
  const before=await communitySend('GET','comments/'+selected.id+'/');
  const viewer=communityProfile.display_name||communityProfile.username;
  const author=selected.author_display||selected.author;
  const permissions=communityPermissions();
  const trace=[];
  // Explicit read-only checks of the same ownership policy. Never attempt a mutation.
  for(const method of ['PUT','PATCH','DELETE']){
    const expected=!communityProfile.authenticated?401:permissions[method]?200:403;
    const response=await communitySend('POST',path,{method});
    const matched=response.status===expected;
    trace.push({method,http:response.status,expected,status:matched?'PASS':'FAIL'});
    observationAdd(selected.id,viewer,'Kiểm tra quyền '+method,'HTTP '+response.status+'; kỳ vọng '+expected+'; '+(matched?'PASS':'FAIL'),captureSecurityInspector(),author);
  }
  // Same non-mutating endpoint, but deliberately omit the CSRF header.
  const csrf=await send('POST',communityBase+path,JSON.stringify({method:'PUT'}),{'Content-Type':'application/json'},{csrf:''});
  trace.push({method:'CSRF thiếu token',http:csrf.status,expected:403,status:csrf.status===403?'PASS':'FAIL'});
  observationAdd(selected.id,viewer,'Đối chứng CSRF (không ghi dữ liệu)','HTTP '+csrf.status+'; kỳ vọng 403; '+(csrf.status===403?'PASS':'FAIL'),captureSecurityInspector(),author);
  const after=await communitySend('GET','comments/'+selected.id+'/');
  const known=before.status===200&&after.status===200;
  const unchanged=known&&JSON.stringify(before.data)===JSON.stringify(after.data);
  $('community-before').textContent=JSON.stringify(before.data,null,2);
  $('community-after').textContent=JSON.stringify(after.data,null,2);
  $('community-readback').hidden=false;
  $('community-permission-result').textContent=JSON.stringify({checks:trace,unchanged:known?unchanged:null},null,2);
  $('community-permission-result').hidden=false;
  observationAdd(selected.id,viewer,'Đọc lại sau kiểm tra quyền',!known?'Chưa xác nhận':unchanged?'Nguồn và metadata giữ nguyên; PASS':'Dữ liệu thay đổi giữa hai lần GET; FAIL',captureSecurityInspector(),author,{before:before.data,after:after.data,status:!known?'Chưa xác nhận':unchanged?'PASS':'FAIL'});
}
$('community-comment-form').addEventListener('submit',event=>{event.preventDefault();securityAction(()=>communityMutate('POST'));});
['PUT','PATCH','DELETE'].forEach(method=>{$('community-'+method.toLowerCase()).addEventListener('click',()=>securityAction(()=>communityMutate(method)));});
$('community-refresh').addEventListener('click',()=>securityAction(async()=>{await communityWho();await communityRefresh();}));
$('community-unselect').addEventListener('click',communityClearSelection);
$('community-permission-check').addEventListener('click',()=>securityAction(communityCheckPermissions));
$('community-sample').addEventListener('change',()=>{
  const selected=$('community-sample').value;
  if(securityBusy||!communityProfile.authenticated||!Object.hasOwn(communitySamples,selected))return;
  // Switching sample starts a new draft; never overwrite the selected comment.
  if(communitySelected||communityUiImpact)communityClearSelection();
  $('community-readback').hidden=true;
  $('community-comment-status').textContent='';
  $('community-sample').value=selected;
  $('community-source').value=communitySamples[selected];
  communitySampleInfo(selected);
  communitySyncControls();
});
$('community-source').addEventListener('input',()=>{if($('community-sample').value==='integrity')return;$('community-sample').value='text';communitySampleInfo(null);});
$('community-login').addEventListener('submit',event=>{
  event.preventDefault();securityAction(async()=>{
    const password=$('community-password').value;$('community-password').value='';
    await communityWho();
    const response=await communitySend('POST','session/',{username:$('community-username').value,password});
    if(response.status===200)communityIdentity(response.data);
    else $('community-session-status').textContent='HTTP '+response.status+' — Đăng nhập không thành công.';
  });
});
$('community-logout').addEventListener('click',()=>securityAction(async()=>{
  const response=await communitySend('POST','logout/');communityIdentity(response.data);
}));
// Focus may coincide with a click. Check the current identity without taking the
// foreground security lock, repainting the list or replacing Inspector evidence.
async function communityRefreshOnReturn(){
  if(document.hidden||securityTab!=='community'||securityBusy||communityPassiveBusy||$('community-lab').hidden||!['session','comments','experiment'].includes(communityTab))return;
  communityPassiveBusy=true;
  const epoch=communityRequestEpoch;
  try{
    const target=safeResearchURL(communityBase+'session/');
    const response=await fetch(target,{method:'GET',headers:{'X-Lab-Request':'research'},credentials:'same-origin',redirect:'error',cache:'no-store'});
    if(!response.ok)return;
    const data=await response.json();
    if(securityBusy||communityRequestEpoch!==epoch||document.hidden||securityTab!=='community'||$('community-lab').hidden)return;
    if(typeof data.username!=='string'||typeof data.authenticated!=='boolean')return;
    if(typeof data.csrf_token==='string')communityCsrf=data.csrf_token;
    if(communityProfile.username!==data.username||communityProfile.authenticated!==data.authenticated||communityProfile.role!==data.role)communityIdentity(data);
  }catch(error){/* A background failure must not erase the current draft. */}
  finally{communityPassiveBusy=false;}
}
document.addEventListener('visibilitychange',communityRefreshOnReturn);
if(typeof window!=='undefined')window.addEventListener('focus',communityRefreshOnReturn);
communitySyncControls();
