/* Safe observations. Only the existing byte-exact DOM fixture may execute. */
const obsBase=api+'xss/observations/';
function obsText(id,data){$(id).textContent=typeof data==='string'?data:JSON.stringify(data,null,2);}
async function obsRequest(method,path,expected){
  const response=await send(method,obsBase+path,null,{}, {observation:true});
  response.method=method;
  recordSecurity('community','Quan sát '+method+' '+path,expected,response,response.status===expected);
  return response;
}
const observationRows=[];
let observationRunSequence=0,observationActiveRun=null;
async function observationRun(title,action){
  const previous=observationActiveRun;
  observationActiveRun={id:++observationRunSequence,title};
  try{return await action();}
  finally{observationActiveRun=previous;}
}
function observationAdd(id,viewer,event,result,snapshot=null,author=null,detail=null){
  const status=detail?.status??(/\bFAIL\b/.test(result)?'FAIL':/\bPASS\b/.test(result)?'PASS':'Chưa xác nhận');
  const entry={time:new Date().toLocaleString('vi-VN'),id,viewer,event,result,snapshot,author,status,detail,run:observationActiveRun??{id:++observationRunSequence,title:event}};
  observationRows.push(entry);
  if(observationRows.length>200)observationRows.shift();
  observationDraw();
}
function observationDraw(){
  const holder=$('observation-rows');
  const opened=new Set([...holder.children].filter(tr=>tr.children[5]?.children[0]?.open).map(tr=>tr.dataset?.runId));
  holder.replaceChildren();
  const groups=new Map();
  for(const entry of observationRows){
    if(!groups.has(entry.run.id))groups.set(entry.run.id,[]);
    groups.get(entry.run.id).push(entry);
  }
  for(const [id,entries] of [...groups].reverse()){
    const first=entries[0],last=entries.at(-1),tr=document.createElement('tr');
    tr.dataset.runId=String(id);
    const aggregate=entries.some(e=>e.status==='FAIL')?'FAIL':entries.every(e=>e.status==='PASS')?'PASS':'Chưa xác nhận';
    for(const value of [first.time,first.id===null?'—':'#'+first.id,first.author??'—',first.viewer,first.run.title,last.result]){
      const td=document.createElement('td');td.textContent=String(value);tr.append(td);
    }
    const status=document.createElement('td');status.textContent=aggregate;status.className=aggregate==='PASS'?'pass':aggregate==='FAIL'?'fail':'';tr.append(status);
    const details=document.createElement('details'),summary=document.createElement('summary');
    details.className='observation-run-steps';details.open=opened.has(String(id));
    summary.textContent=entries.length+' bước · Bằng chứng chi tiết';details.append(summary);
    for(const entry of entries){
      const step=document.createElement('div');step.className='observation-step';
      const heading=document.createElement('strong');heading.textContent=entry.event+' · '+entry.status;step.append(heading);
      const result=document.createElement('div');result.textContent=entry.result;step.append(result);
      if(entry.detail){const evidence=document.createElement('details'),caption=document.createElement('summary'),pre=document.createElement('pre');caption.textContent='Dữ liệu kỹ thuật';pre.textContent=JSON.stringify(entry.detail,null,2);evidence.append(caption);evidence.append(pre);step.append(evidence);}
      if(entry.snapshot){const button=document.createElement('button');button.type='button';button.textContent='Xem HTTP';button.addEventListener('click',()=>{if(!securityBusy)restoreSecurityInspector(entry.snapshot);});step.append(button);}
      details.append(step);
    }
    tr.children[5].append(details);
    const td=document.createElement('td');
    const latest=[...entries].reverse().find(e=>e.snapshot);
    if(latest){const button=document.createElement('button');button.type='button';button.textContent='Xem';button.addEventListener('click',()=>{if(!securityBusy)restoreSecurityInspector(latest.snapshot);});td.append(button);}
    tr.append(td);holder.append(tr);
  }
  $('observation-status').textContent=groups.size?groups.size+' lượt · '+observationRows.length+' sự kiện (mở chi tiết từng lượt).':'Chưa có sự kiện.';
}
function observationResetPreview(){
  $('community-view-status').dataset.cookieRisk='none';
  $('community-observation-panel').hidden=true;
  const frame=$('community-observer');frame.hidden=true;frame.removeAttribute('src');
  $('community-observation-evidence').hidden=true;
  $('community-observation-evidence-rows').replaceChildren();
  $('community-cookie-comparison').hidden=true;
  $('community-cookie-rows').replaceChildren();
  $('community-cookie-alert').textContent='';
  $('community-cookie-receipt').textContent='';
  $('community-observation-technical').hidden=true;
  $('community-observation-technical').open=false;
  $('community-observation-detail').textContent='';
  $('community-integrity-comparison').hidden=true;
  $('community-integrity-rows').replaceChildren();
  $('community-integrity-status').textContent='';
  $('community-session-comparison').hidden=true;
  $('community-session-comparison-rows').replaceChildren();
  $('community-session-trace').replaceChildren();
  $('community-session-progress').textContent='';
  $('community-review-comparison').hidden=true;
  $('community-review-hint').textContent='Dữ liệu quan sát từ hai lần tải cùng bản xem thử. Màu nhấn chỉ xuất hiện ở trường có thay đổi được xác nhận.';
  $('community-review-comparison-rows').replaceChildren();
}
function observationEvidence(label,value){
  $('community-observation-evidence').hidden=false;
  const tr=document.createElement('tr');for(const v of [label,value]){const td=document.createElement('td');td.textContent=String(v);tr.append(td);}
  $('community-observation-evidence-rows').append(tr);
}
const reviewBaseline={dom:'Bàn phím gõ êm, kết nối ổn định. Tôi khuyên dùng.',title:'Đánh giá bàn phím',button:'Phản hồi',disabled:false,rating:'4/5',votes:'12',notice:'',noticeVisible:false};
const reviewChanges={
  'fixture-v2':{dom:'Nội dung đánh giá đang chờ kiểm tra.',title:'Tạm ẩn nội dung đánh giá',button:'Không thể phản hồi',disabled:true,notice:'Phản hồi tạm thời không khả dụng.',noticeVisible:true},
  'integrity-v2':{dom:'Bàn phím hay mất kết nối, tôi không khuyên dùng.',rating:'1/5',votes:'99'}
};
function reviewState(evidence){return evidence?{dom:evidence.dom,title:evidence.visual.title,button:evidence.visual.button,disabled:evidence.visual.disabled,...evidence.review}:null;}
function reviewMatches(evidence,kind,active){
  const observed=reviewState(evidence),expected={...reviewBaseline,...(active?reviewChanges[kind]:{})};
  return observed!==null&&Object.entries(expected).every(([k,v])=>observed[k]===v);
}
function reviewComparison(before,after){
  const a=reviewState(before),b=reviewState(after);
  const fields=[['Nội dung đánh giá','dom'],['Tiêu đề','title'],['Điểm đánh giá','rating'],['Lượt hữu ích','votes'],['Thông báo','notice'],['Nút phản hồi','button'],['Nút bị vô hiệu hóa','disabled']];
  $('community-review-comparison').hidden=false;
  const holder=$('community-review-comparison-rows');holder.replaceChildren();
  for(const [label,key] of fields){
    const format=value=>value===undefined?'Chưa xác nhận':value===true?'Có':value===false?'Không':value===''?'Không có':value;
    const row=document.createElement('tr');
    for(const [i,value] of [label,format(a?.[key]),format(b?.[key])].entries()){
      const cell=document.createElement('td');cell.textContent=value;
      if(i===2&&a&&b&&a[key]!==b[key])cell.className='review-changed';
      row.append(cell);
    }
    holder.append(row);
  }
}
function workbenchState(evidence){
  return evidence?{methods:evidence.workbench.methods,dom:evidence.dom,button:evidence.visual.button,disabled:evidence.visual.disabled,color:evidence.visual.color,title:evidence.visual.title}:null;
}
function workbenchMatches(evidence,active){
  const state=workbenchState(evidence);
  return state!==null&&state.title==='Ứng dụng xử lý dữ liệu'&&state.methods===(active?'DELETE, POST, GET':'GET, POST, PUT, PATCH, DELETE')&&state.dom===(active?'Gửi yêu cầu tạm thời không khả dụng':'Sẵn sàng gửi yêu cầu')&&state.button===(active?'Không thể gửi yêu cầu':'Gửi yêu cầu')&&state.disabled===active;
}
function workbenchComparison(before,after){
  const a=workbenchState(before),b=workbenchState(after);
  const fields=[['Thứ tự Method đang hiện','methods'],['Thông báo','dom'],['Nút gửi','button'],['Nút gửi bị khóa','disabled'],['Màu nền thông báo','color']];
  $('community-review-comparison').hidden=false;
  const holder=$('community-review-comparison-rows');holder.replaceChildren();
  for(const [label,key] of fields){
    const format=value=>value===undefined?'Chưa xác nhận':value===true?'Có':value===false?'Không':key==='color'&&['rgba(0, 0, 0, 0)','transparent'].includes(value)?'Mặc định':key==='color'&&value==='rgb(254, 243, 199)'?'Vàng cảnh báo':value;
    const row=document.createElement('tr');
    for(const [i,value] of [label,format(a?.[key]),format(b?.[key])].entries()){
      const cell=document.createElement('td');cell.textContent=value;
      if(i===2&&a&&b&&a[key]!==b[key])cell.className='review-changed';
      row.append(cell);
    }
    holder.append(row);
  }
}
function observationFrame(row,mode,run,path){
  const old=$('community-observer'),frame=old.cloneNode(false);frame.removeAttribute('src');old.replaceWith(frame);frame.hidden=true;
  const source=frame.contentWindow;
  return new Promise(resolve=>{
    let done=false,timer;
    // Run the isolated frame invisibly; results appear in the trusted comment UI.
    const finish=value=>{if(done)return;done=true;clearTimeout(timer);window.removeEventListener('message',handler);resolve(value);};
    const handler=event=>{
      const d=event.data;
      if(event.source!==source||event.origin!=='null'||d?.lab!=='stored-comment'||d.run!==run||d.id!==row.id||d.mode!==mode)return;
      const scene=Object.hasOwn(reviewChanges,row.sample_kind),workbench=row.sample_kind==='fixture';
      if(Object.keys(d).sort().join(',')!==(scene?'dom,executed,id,lab,mode,review,run,visual':workbench?'dom,executed,id,lab,mode,run,visual,workbench':'dom,executed,id,lab,mode,run,visual')||typeof d.executed!=='boolean'||typeof d.dom!=='string'||d.dom.length>120)return;
      const v=d.visual;
      if(!v||Object.keys(v).sort().join(',')!=='button,color,disabled,title'||typeof v.disabled!=='boolean'||![v.title,v.button,v.color].every(x=>typeof x==='string'&&x.length<=120))return;
      if(scene){const r=d.review;if(!r||Object.keys(r).sort().join(',')!=='notice,noticeVisible,rating,votes'||typeof r.noticeVisible!=='boolean'||![r.rating,r.votes,r.notice].every(x=>typeof x==='string'&&x.length<=120))return;}
      if(workbench&&(!d.workbench||Object.keys(d.workbench).join(',')!=='methods'||typeof d.workbench.methods!=='string'||d.workbench.methods.length>80))return;
      finish({executed:d.executed,dom:d.dom,visual:v,...(scene?{review:d.review}:{}),...(workbench?{workbench:d.workbench}:{})});
    };
    window.addEventListener('message',handler);timer=setTimeout(()=>finish(null),7000);frame.src=path;
  });
}
async function observeCommunity(row,viewer){
  const titles={fixture:'1. Thao túng giao diện HTTP',cookie:'2. Nguy cơ lộ Cookie',integrity:'3. Tính toàn vẹn dữ liệu',session:'4. Phiên và quyền truy cập'};
  return observationRun(titles[row.sample_kind]||'Đọc bình luận',()=>observeCommunityInternal(row,viewer));
}
async function observeCommunityInternal(row,viewer){
  observationResetPreview();
  const original=captureSecurityInspector(),author=row.author_display||row.author||'—';
  const kind=row.sample_kind;
  const context={id:row.id,viewer,author};
  // Guest may read stored text but cannot run the account-related experiments.
  if(['cookie','session'].includes(kind)&&communityProfile.authenticated!==true){
    $('community-view-status').textContent='Chế độ khách: chỉ xem nội dung bình luận. Đăng nhập để thực hiện mẫu này.';
    return;
  }
  if(!row.observation_fixture&&!['cookie','session'].includes(kind)){
    observationAdd(row.id,viewer,'GET / hiển thị văn bản',$('community-source').value===row.source?'Nội dung hiển thị khớp dữ liệu GET; không chạy mẫu DOM.':'Nội dung không khớp dữ liệu GET.',original,author);return;
  }
  $('community-observation-panel').hidden=false;
  if(kind!=='fixture'&&kind!=='integrity')$('community-observation-panel').scrollIntoView?.({block:'nearest'});
  $('community-observation-title').textContent='Bình luận #'+row.id+' của '+author+' — đang xem với tư cách '+viewer;
  $('community-observation-status').textContent='Đang thu thập bằng chứng…';
  try{
    // Cookie/session are separate trusted probes, not code from the stored comment.
    // Do not change the real login or perform any CRUD on behalf of the sandbox.
    if(kind==='cookie'||kind==='session'){
      $('community-observation-technical').hidden=false;
      if(kind==='cookie'){
        let detail;
        try{detail=await obsCookies('POST',context);}finally{await obsRequest('DELETE','cookies/',200);}
        obsText('community-observation-detail',detail);
        await cookieImpact(row,detail);
      }else{
        const outcome=await obsSessionImpact(context);
        $('community-observation-status').textContent=outcome.passed?'PASS — phiên kiểm thử hết hạn; quyền truy cập bị từ chối.':'FAIL — kết quả chưa khớp kỳ vọng; xem nhật ký tại Kết quả thực nghiệm.';
        $('community-view-status').textContent=outcome.passed?'Người đọc mất quyền truy cập trong vùng thử nghiệm (401).':'Chưa xác nhận tác động đúng kỳ vọng.';
        if(outcome.passed&&typeof communityDemoLogout==='function'){
          const logout=await communityDemoLogout(row,outcome.profile);
          if(logout.applied){
            observationAdd(row.id,viewer,'Đăng xuất phiên demo',logout.confirmed?'POST đăng xuất; GET xác nhận Guest; PASS':'Chưa xác nhận đăng xuất; FAIL',captureSecurityInspector(),author,{...logout,status:logout.confirmed?'PASS':'FAIL'});
            if(!logout.confirmed)$('community-view-status').textContent='Chưa xác nhận đăng xuất demo, kiểm tra nhật ký.';
          }
        }
      }
      return;
    }
    // Escaped control first; the sandbox remains invisible while collecting evidence.
    let control=null;const outcomes=[],scene=Object.hasOwn(reviewChanges,kind),workbench=kind==='fixture',integrity=kind==='integrity';
    const preparation=integrity?await communitySend('POST','integrity/',{sample_id:row.id}):null;
    const integrityBefore=integrity&&(preparation.status===200||preparation.status===201)?await communitySend('GET','integrity/'):preparation;
    let lastEvidence=null;
    for(const mode of ['escaped','vulnerable']){
      const run=Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join('');
      const path=api+'xss/render/community/'+row.id+'/?mode='+mode+'&run='+run;
      const response=await send('GET',path);response.method='GET';
      const snapshot=captureSecurityInspector();
      const html=response.status===200&&response.headers['content-type']?.startsWith('text/html');
      recordSecurity('community','#'+row.id+' GET sandbox '+mode,200,response,html);
      const evidence=html?await observationFrame(row,mode,run,path):null;
      const expected=mode==='vulnerable';
      if(!expected)control=evidence;else lastEvidence=evidence;
      const rich=kind==='fixture-v1'||kind==='integrity-v1';
      const visualMatch=integrity?evidence!==null&&evidence.dom===(expected?row.integrity_text:'Nội dung trước thực thi')&&evidence.visual.title==='Bình luận của người đọc':workbench?(workbenchMatches(evidence,expected)&&(!expected||control!==null&&evidence.visual.color!==control.visual.color)):scene?(reviewMatches(evidence,kind,expected)&&(!expected||control!==null&&evidence.visual.color!==control.visual.color)):!rich||(!expected?evidence?.visual.disabled===false:
        evidence?.visual.disabled===true&&control!==null&&evidence.visual.title!==control.visual.title&&evidence.visual.button!==control.visual.button&&evidence.visual.color!==control.visual.color);
      const matched=evidence===null||((scene||rich||workbench||integrity)&&expected&&control===null)?null:evidence.executed===expected&&(scene||workbench||integrity||evidence.dom===(expected?'JavaScript đã thay đổi DOM':'Nội dung gốc'))&&visualMatch;
      outcomes.push(matched);
      const result=evidence===null?'Chưa xác nhận (HTTP '+response.status+'; không nhận được sự kiện trình duyệt)':(evidence.executed?'Đã thực thi':'Không thực thi')+'; DOM: '+evidence.dom+'; '+(matched===null?'Chưa xác nhận':matched?'PASS':'FAIL');
      const visual=workbench||integrity?'':evidence?'; tiêu đề: '+evidence.visual.title+'; nút: '+evidence.visual.button+'; disabled: '+evidence.visual.disabled+'; màu nền: '+evidence.visual.color+(scene?'; điểm: '+evidence.review.rating+'; hữu ích: '+evidence.review.votes+'; thông báo: '+(evidence.review.noticeVisible?evidence.review.notice:'Không hiện'):''):'';
      observationEvidence(expected?'Sau: mẫu cố định':'Trước: đối chứng escape',result+visual);
      observationAdd(row.id,viewer,expected?'DOM mẫu cố định':'Đối chứng escape',result+visual,snapshot,author,{mode,http:response.status,expected_execution:expected,observed:evidence,status:matched===null?'Chưa xác nhận':matched?'PASS':'FAIL'});
      results.push({group:'TN04',case:'#'+row.id+' DOM '+mode,expected:expected?'Thực thi':'Không thực thi',actual:evidence===null?'Chưa xác nhận':String(evidence.executed),passed:matched,method:'GET iframe',latency_ms:'-',size_bytes:'-',note:evidence?.dom??'Không nhận bằng chứng'});
      if(scene&&expected)reviewComparison(control,evidence);
      if(workbench&&expected)workbenchComparison(control,evidence);
    }
    const after=await communitySend('GET','comments/'+row.id+'/');
    const unchanged=after.status===200&&after.data?.source===row.source;
    const readback=after.status===200?(unchanged?'Nguồn SQLite giữ nguyên':'Nguồn đã thay đổi giữa hai lần đọc'):'Không xác nhận được nguồn: HTTP '+after.status;
    observationEvidence('GET đọc lại nguồn',readback);
    observationAdd(row.id,viewer,'Đọc lại dữ liệu',readback,captureSecurityInspector(),author,{before:row.source,after:after.data?.source??null,http:after.status,status:after.status!==200?'Chưa xác nhận':unchanged?'PASS':'FAIL'});
    if(integrity){
      await observeIntegrity(context,row,integrityBefore,control,lastEvidence,outcomes.every(value=>value===true)&&unchanged);
      return;
    }
    const overall=outcomes.includes(false)||after.status===200&&!unchanged?'FAIL':outcomes.includes(null)||after.status!==200?'Chưa xác nhận':'PASS';
    if(kind==='fixture'&&overall==='PASS'&&typeof communityUiImpactSet==='function'){
      const before=communityUiImpactSnapshot();
      communityUiImpactSet(true);
      const displayed=communityUiImpactSnapshot();
      const matched=displayed.methods==='DELETE, POST'&&displayed.disabled&&displayed.marker&&before.color!==displayed.color&&before.deleteColor!==displayed.deleteColor;
      if(matched){
        $('community-observer').hidden=true;
        $('community-review-hint').textContent='Đối chiếu trực tiếp các nút thật trong danh sách bình luận trước và sau khi áp dụng hiệu ứng kiểm thử.';
        $('community-method-actions').scrollIntoView?.({block:'nearest'});
        const holder=$('community-review-comparison-rows');holder.replaceChildren();
        for(const [title,key] of [['Thứ tự nút HTTP đang hiển thị','methods'],['Nút POST','post'],['Nút POST bị khóa','disabled'],['Màu nền nút POST','color'],['Màu nền nút DELETE','deleteColor']]){
          const tr=document.createElement('tr');
          for(const [i,value] of [title,before[key],displayed[key]].entries()){
            const td=document.createElement('td');td.textContent=typeof value==='boolean'?(value?'Có':'Không'):String(value);
            if(i===2&&before[key]!==displayed[key])td.className='review-changed';tr.append(td);
          }holder.append(tr);
        }
        observationAdd(row.id,viewer,'Giao diện bình luận thật','Đã đổi thứ tự, ẩn PUT/PATCH, khóa thao tác ghi; PASS',captureSecurityInspector(),author,{before,after:displayed,status:'PASS'});
        $('community-observation-status').textContent='PASS — đã xác nhận mẫu trong sandbox và áp dụng hiệu ứng vào cụm nút bình luận thật. Dữ liệu SQLite giữ nguyên.';
        $('community-view-status').textContent='CẢNH BÁO: Giao diện HTTP đã bị thay đổi trong lượt kiểm thử. Nhấn Bỏ chọn để khôi phục.';
        return;
      }
      communityUiImpactSet(false);
      $('community-observation-status').textContent='FAIL — chưa xác nhận hiệu ứng lên cụm nút thật.';
      return;
    }
    $('community-observation-status').textContent=overall+' — đã đọc lại dữ liệu; xem nhật ký tại Kết quả thực nghiệm.';
    $('community-view-status').textContent=overall==='PASS'?(kind==='fixture'?'Thứ tự Method đã đổi; PUT/PATCH bị ẩn và nút gửi bị khóa trong sandbox.':kind==='fixture-v2'?'Người xem gặp nội dung bị che và nút phản hồi bị khóa trong bản xem thử.':kind==='integrity-v2'?'Người xem thấy nội dung, điểm và lượt hữu ích sai lệch trong bản xem thử; dữ liệu SQLite không đổi.':'Mẫu đã thực thi trong sandbox và đối chứng đã đạt.'):overall+' — kiểm tra nhật ký tại Kết quả thực nghiệm.';
  }catch(error){$('community-observation-status').textContent='Chưa xác nhận: '+error.message;$('community-view-status').textContent='Chưa xác nhận thực thi; xem lỗi và kết quả.';observationAdd(row.id,viewer,'Quan sát','Chưa xác nhận do lỗi request hoặc trình duyệt',captureSecurityInspector(),author);throw error;}
  finally{restoreSecurityInspector(original);securityStates.community.snapshot=original;}
}
async function observeIntegrity(context,row,before,control,active,domPassed){
  $('community-integrity-comparison').hidden=false;
  $('community-observation-technical').hidden=false;
  const holder=$('community-integrity-rows'),status=$('community-integrity-status'),trace=[];
  const line=(label,value,http)=>{const tr=document.createElement('tr');for(const v of [label,value,http]){const td=document.createElement('td');td.textContent=String(v);tr.append(td);}holder.append(tr);};
  const save=(label,response)=>{const data={label,http:response.status,target:response.data?.target??null};trace.push(data);obsText('community-observation-detail',trace);observationAdd(context.id,context.viewer,label,'HTTP '+response.status,captureSecurityInspector(),context.author,{...data,status:response.status===200?'PASS':'Chưa xác nhận'});};
  const initial=before.data?.target;
  save('GET nguồn trước',before);
  line('GET bản ghi kiểm thử trước',initial?'#'+initial.id+' · '+initial.author_display+' · '+initial.source:'Chưa có bản ghi của người đọc',before.status);
  line('Đối chứng DOM escape',control?.dom??'Chưa xác nhận','GET HTML');
  line('DOM sau thực thi',active?.dom??'Chưa xác nhận','GET HTML');
  if(before.status!==200||!initial){const message=before.data?.detail||'Chưa có bản sao: hãy đăng bình luận thường rồi mở mẫu 3 từ tài khoản khác.';status.textContent=message;$('community-observation-status').textContent='Chưa thực hiện PATCH kiểm thử';$('community-view-status').textContent=message;return;}
  const interim=await communitySend('GET','integrity/');save('GET sau DOM, trước PATCH',interim);
  const middle=interim.data?.target;
  line('GET sau DOM, trước PATCH',middle?.source??'Chưa có bản ghi',interim.status);
  const same=(a,b)=>!!a&&!!b&&a.id===b.id&&a.author===b.author&&a.source===b.source&&a.armed===b.armed&&a.run===b.run&&a.source_comment_id===b.source_comment_id&&a.sample_comment_id===b.sample_comment_id;
  if(!domPassed||before.status!==200||interim.status!==200||!same(initial,middle)||!initial.armed||initial.source!==initial.original_source||initial.author===row.author||initial.sample_comment_id!==row.id||initial.replacement!==row.integrity_text){
    const message=!domPassed?'Không xác nhận đủ bằng chứng DOM; không ghi dữ liệu.':initial?.author===row.author?'Hãy mở bình luận bằng tài khoản người đọc khác.':!initial?.armed?'Hãy đăng bình luận thường rồi mở lại mẫu 3.':'Bản ghi không còn khớp đối chứng; không ghi dữ liệu.';
    status.textContent=message;$('community-observation-status').textContent='Chưa thực hiện PATCH kiểm thử';$('community-view-status').textContent=message;return;
  }
  // Single-use synthetic copy only. Run comes from the authenticated GET, never the iframe.
  const write=await communitySend('PATCH','integrity/',{confirm:true,run:initial.run});save('PATCH cố định bản ghi thử nghiệm',write);
  line('PATCH do trình điều phối kiểm thử',write.data?.target?.source??'Bị từ chối hoặc không xác nhận',write.status);
  const after=await communitySend('GET','integrity/');save('GET xác nhận sau PATCH',after);
  const final=after.data?.target;line('GET sau PATCH',final?'#'+final.id+' · '+final.author_display+' · '+final.source:'Không xác nhận',after.status);
  const originalRead=await communitySend('GET','comments/'+initial.source_comment_id+'/');
  const originalUnchanged=originalRead.status===200&&originalRead.data?.id===initial.source_comment_id&&originalRead.data?.author===initial.author&&originalRead.data?.source===initial.original_source;
  line('GET bình luận gốc (độc lập)',originalRead.data?.source??'Không xác nhận',originalRead.status);
  observationAdd(context.id,context.viewer,'GET bình luận gốc',originalUnchanged?'Nguồn gốc giữ nguyên; PASS':'Nguồn gốc không khớp; FAIL',captureSecurityInspector(),context.author,{http:originalRead.status,status:originalUnchanged?'PASS':'FAIL'});
  const passed=originalUnchanged&&write.status===200&&after.status===200&&final?.id===initial.id&&final.author===initial.author&&final.run===initial.run&&final.source_comment_id===initial.source_comment_id&&final.source===initial.replacement&&final.armed===false;
  let shown=false;
  if(passed&&typeof integrityOverlayShow==='function'){
    shown=integrityOverlayShow(final);
    if(!shown&&typeof communityRefresh==='function'){await communityRefresh();shown=integrityOverlayShow(final);}
  }
  status.textContent=passed?'DOM tự nó không sửa SQLite. PATCH kiểm thử đã cập nhật bản ghi riêng; GET xác nhận cùng ID, cùng chủ sở hữu. '+(shown?'Bản sao được hiển thị trong danh sách bình luận.':'Không áp dụng hiển thị vì danh sách chưa khớp bản ghi gốc.'):'Không xác nhận thay đổi bản ghi kiểm thử. Xem mã HTTP từng bước.';
  $('community-observation-status').textContent=passed?'PASS — bản ghi thử nghiệm đã cập nhật.':'FAIL — không xác nhận ghi dữ liệu.';
  $('community-view-status').textContent=status.textContent;
  observationAdd(context.id,context.viewer,'Kết luận tính toàn vẹn',status.textContent+'; '+(passed?'PASS':'FAIL'),captureSecurityInspector(),context.author,{before:initial,afterDOM:middle,after:final,status:passed?'PASS':'FAIL'});
}
async function cookieImpact(row,detail){
  $('community-cookie-comparison').hidden=false;
  const holder=$('community-cookie-rows'),alert=$('community-cookie-alert'),receipt=$('community-cookie-receipt');
  holder.replaceChildren();
  const visible=detail.browser?.visible,protectedCookie=detail.browser?.httponly;
  const present=v=>typeof v==='boolean'?(v?'Có':'Không'):'Chưa xác nhận';
  const rows=[
    ['Cookie A — Thường',detail.received?.lab_observation_visible,visible],
    ['Cookie B — HttpOnly',detail.received?.lab_observation_httponly,protectedCookie]
  ];
  for(const [label,http,js] of rows){
    const tr=document.createElement('tr');
    for(const [i,value] of [label,present(http),present(js),typeof js!=='boolean'?'Chưa xác nhận':js?'Có nguy cơ bị đọc':http?'Không nhìn thấy qua JavaScript':'Chưa xác nhận Cookie tồn tại'].entries()){
      const td=document.createElement('td');td.textContent=value;if(i===3&&js===true)td.className='fail';if(i===3&&js===false&&http===true)td.className='pass';tr.append(td);
    }holder.append(tr);
  }
  const exposed=visible===true||protectedCookie===true;
  const protectedConfirmed=protectedCookie===false&&detail.received?.lab_observation_httponly===true;
  alert.textContent=(exposed?'CẢNH BÁO — NGUY CƠ LỘ COOKIE: ':'CHƯA XÁC NHẬN NGUY CƠ LỘ COOKIE: ')+(visible===true?'JavaScript đã nhìn thấy Cookie thử nghiệm A. ':'Chưa xác nhận JavaScript nhìn thấy Cookie A. ')+(protectedCookie===true?'Kết quả bất thường: JavaScript nhìn thấy Cookie B.':protectedConfirmed?'Cookie B (HttpOnly) không nhìn thấy qua JavaScript.':'Chưa xác nhận bảo vệ của Cookie B.');
  $('community-view-status').dataset.cookieRisk=exposed?'danger':'unknown';
  $('community-observation-status').textContent=detail.doi_chieu+' — đối chiếu HTTP và JavaScript trong trang kiểm thử.';
  $('community-view-status').textContent=alert.textContent;
  $('community-view-status').scrollIntoView?.({block:'nearest'});
  if(!communityProfile.authenticated||row.author===communityProfile.username){
    receipt.textContent='Đây chỉ là quan sát cá nhân; không ghi nhật ký người đọc cho chính mình hoặc Guest.';return;
  }
  if(detail.HTTP_write!==200||detail.HTTP_read!==200||!rows.every(([,h,j])=>typeof h==='boolean'&&typeof j==='boolean')){
    receipt.textContent='Không ghi nhật ký vì chưa đủ bằng chứng.';return;
  }
  try{
    const response=await communitySend('POST','cookie-events/',{sample_id:row.id,http_visible:rows[0][1],http_httponly:rows[1][1],js_visible:visible,js_httponly:protectedCookie});
    receipt.textContent=[200,201].includes(response.status)&&response.data?.recorded===true?'Đã ghi kết quả kiểm thử (chỉ Có/Không). Người đăng mẫu có thể xem trong Kết quả thực nghiệm.':'Không ghi được nhật ký: HTTP '+response.status;
  }catch(error){receipt.textContent='Không ghi được nhật ký. Kết quả quan sát tại trình duyệt vẫn giữ nguyên.';}
}
function obsCookieBrowser(){
  const old=$('obs-cookie-frame'),frame=old.cloneNode(false);frame.removeAttribute('src');old.replaceWith(frame);
  return new Promise(resolve=>{
    let timer;const finish=v=>{clearTimeout(timer);window.removeEventListener('message',handle);resolve(v);};
    const handle=event=>{const d=event.data;if(event.origin!==location.origin||event.source!==frame.contentWindow||d?.lab!=='cookie-observation'||Object.keys(d).sort().join(',')!=='httponly,lab,visible'||typeof d.visible!=='boolean'||typeof d.httponly!=='boolean')return;finish({visible:d.visible,httponly:d.httponly});};
    window.addEventListener('message',handle);timer=setTimeout(()=>finish(null),6000);frame.src=obsBase+'cookies/page/';
  });
}
async function obsCookies(method,context=null){
  obsText('obs-cookie-result','Đang quan sát…');
  const write=await obsRequest(method,'cookies/',200);
  const read=await obsRequest('GET','cookies/',200);
  const browser=read.status===200?await obsCookieBrowser():null;
  const received=read.data?.received;
  const expected=method==='POST';
  const httpConfirmed=received&&['lab_observation_visible','lab_observation_httponly'].every(name=>typeof received[name]==='boolean')?['lab_observation_visible','lab_observation_httponly'].every(name=>received[name]===expected):null;
  const browserResult=browser===null?'Chưa nhận được sự kiện browser':browser;
  const detail={HTTP_write:write.status,set_cookie_attributes:write.data?.configured_set_cookie??null,HTTP_read:read.status,received,http_confirmed:httpConfirmed,browser:browserResult,doi_chieu:browser&&httpConfirmed!==null?((write.status===200&&read.status===200&&httpConfirmed&&browser.visible===expected&&browser.httponly===false)?'PASS':'FAIL'):'Chưa xác nhận đủ bằng chứng'};
  obsText('obs-cookie-result',detail);
  observationAdd(context?.id??null,context?.viewer??(communityProfile.display_name||communityProfile.username),'Cookie thử nghiệm '+method,browser===null?'Chưa xác nhận browser':('HTTP nhận đủ theo kỳ vọng: '+httpConfirmed+'; JavaScript đọc được cookie thường: '+browser.visible+'; HttpOnly: '+browser.httponly+'; '+detail.doi_chieu),captureSecurityInspector(),context?.author,{...detail,status:detail.doi_chieu.startsWith('Chưa')?'Chưa xác nhận':detail.doi_chieu});
  return detail;
}
function sessionImpactComparison(before,after){
  const textBool=(v,yes,no)=>typeof v==='boolean'?(v?yes:no):'Chưa xác nhận';
  const access=r=>!r?'Chưa xác nhận':r.status===200&&r.response?.allowed===true?'200 · Được phép':r.status===403?'403 · Thiếu quyền':r.status===401?'401 · Phiên không hợp lệ':'HTTP '+r.status;
  const account=p=>!p?'Chưa xác nhận':p.authenticated?p.display_name+' · Đang đăng nhập':'Guest · Chưa đăng nhập';
  const rows=[['Tài khoản Django',account(before.profile),account(after.profile)],
    ['Cookie kiểm thử',textBool(before.state?.response?.cookie_present,'Có','Không'),textBool(after.state?.response?.cookie_present,'Có','Không')],
    ['Phiên phía server',textBool(before.state?.response?.active,'Hợp lệ','Không hợp lệ'),textBool(after.state?.response?.active,'Hợp lệ','Không hợp lệ')],
    ['Đọc (thử nghiệm)',access(before.read),access(after.read)],['Kiểm tra quyền sửa (không ghi)',access(before.edit),access(after.edit)],['Quản trị (thử nghiệm)',access(before.moderator),access(after.moderator)]];
  const holder=$('community-session-comparison-rows');holder.replaceChildren();
  for(const [label,left,right] of rows){const tr=document.createElement('tr');for(const [index,value] of [label,left,right].entries()){const td=document.createElement('td');td.textContent=value;if(index>0&&value.startsWith('200'))td.className='pass';if(index>0&&(value.startsWith('401')||value.startsWith('403')))td.className='fail';tr.append(td);}holder.append(tr);}
}
function sessionImpactWait(){return new Promise(resolve=>setTimeout(resolve,3500));}
async function obsSessionImpact(context){
  const trace=[],before={},after={};
  const viewer=context.viewer; $('community-session-comparison').hidden=false;
  const progress=$('community-session-progress');progress.textContent='Đang chuẩn bị phiên thử nghiệm riêng cho '+viewer+'…';
  const update=()=>{sessionImpactComparison(before,after);obsText('community-observation-detail',trace);};
  const step=async(label,method,path,expected,check=()=>true,community=false)=>{
    const response=community?await communitySend(method,path):await obsRequest(method,path,expected);
    // Profile evidence excludes CSRF and session credentials.
    const data=community?{username:response.data?.username,display_name:response.data?.display_name,role:response.data?.role,authenticated:response.data?.authenticated}:response.data;
    const matched=response.status===expected&&check(data);
    const entry={label,method,path,status:response.status,expected,matched,response:data};trace.push(entry);
    const tr=document.createElement('tr');for(const [index,value] of [label+' · '+method,response.status,matched?'Đúng kỳ vọng':'Không đúng kỳ vọng'].entries()){const td=document.createElement('td');td.textContent=String(value);if(index===2)td.className=matched?'pass':'fail';tr.append(td);}$('community-session-trace').append(tr);
    observationAdd(context.id,viewer,label,'HTTP '+response.status+'; kỳ vọng '+expected+'; '+(matched?'PASS':'FAIL'),captureSecurityInspector(),context.author,{...entry,status:matched?'PASS':'FAIL'});
    update();return entry;
  };
  const validProfile=p=>typeof p.username==='string'&&typeof p.display_name==='string'&&typeof p.role==='string'&&typeof p.authenticated==='boolean';
  before.profile=(await step('Kiểm tra tài khoản đang xem','GET','session/',200,validProfile,true)).response;
  await step('Dọn phiên thử nghiệm cũ','DELETE','session/',200,d=>d?.active===false);
  try{
    const created=await step('Tạo phiên 3 giây','POST','session/?lifetime=short',201,d=>d?.active===true&&d.expires_in===3&&d.cookie_max_age===300);
    if(created.matched){
      before.state=await step('Phiên đang hoạt động','GET','session/',200,d=>d?.active===true&&d.cookie_present===true);
      before.read=await step('Đọc dữ liệu giả','GET','session/read/',200,d=>d?.allowed===true);
      before.edit=await step('Kiểm tra quyền sửa giả lập','GET','session/edit/',200,d=>d?.allowed===true);
      before.moderator=await step('Thử quyền quản trị','GET','session/moderator/',403);
      update();progress.textContent='Đang chờ phiên phía server hết hạn tự nhiên (3 giây). Cookie thử nghiệm vẫn còn hạn.';
      await sessionImpactWait();
      after.state=await step('Phiên hết hạn, Cookie vẫn được gửi','GET','session/',200,d=>d?.active===false&&d.cookie_present===true);
      after.read=await step('Thử đọc lại','GET','session/read/',401);
      after.edit=await step('Thử quyền sửa lại','GET','session/edit/',401);
      after.moderator=await step('Thử quyền quản trị lại','GET','session/moderator/',401);
    }
  }finally{await step('Dọn phiên kiểm thử','DELETE','session/',200,d=>d?.active===false);}
  after.profile=(await step('Đối chiếu tài khoản Django','GET','session/',200,p=>validProfile(p)&&['username','role','authenticated'].every(k=>p[k]===before.profile?.[k]),true)).response;
  update();
  const passed=!!before.state&&!!after.state&&!!after.moderator&&trace.every(row=>row.matched);
  progress.textContent=passed?'Phiên kiểm thử không còn hợp lệ: đọc, kiểm tra quyền sửa và quản trị đều bị từ chối. Cookie vẫn tồn tại tại thời điểm đối chứng.':'Không đủ bằng chứng hoặc có bước sai kỳ vọng. Kiểm tra từng kết quả HTTP.';
  observationAdd(context.id,viewer,'Kết luận phiên và quyền truy cập',passed?'Cookie còn tồn tại, phiên hết hạn, tài khoản Django không đổi; PASS':'Không đủ đối chứng; FAIL',captureSecurityInspector(),context.author,{before,after,status:passed?'PASS':'FAIL'});
  return {passed,trace,profile:after.profile};
}
async function obsSession(resetOnly=false,context=null){
  const trace=[];
  const step=async(method,path,expected)=>{const r=await obsRequest(method,path,expected);trace.push({method,path,status:r.status,expected,matched:r.status===expected,response:r.data});obsText('obs-session-result',trace);observationAdd(context?.id??null,context?.viewer??(communityProfile.display_name||communityProfile.username),'Phiên thử nghiệm '+method+' '+path,'HTTP '+r.status+'; kỳ vọng '+expected+'; '+(r.status===expected?'PASS':'FAIL'),captureSecurityInspector(),context?.author);return r;};
  await step('DELETE','session/',200);
  await step('GET','session/read/',401);
  if(resetOnly)return trace;
  try{
    await step('POST','session/',201);
    await step('GET','session/',200);
    await step('GET','session/read/',200);
    await step('GET','session/moderator/',403);
  }finally{await step('DELETE','session/',200);}
  await step('GET','session/',200);
  await step('GET','session/read/',401);
  return trace;
}
async function obsSessionExpiry(){
  const trace=[];
  const step=async(method,path,expected)=>{
    const r=await obsRequest(method,path,expected);
    const matched=r.status===expected;trace.push({method,path,http:r.status,expected,matched,response:r.data});
    obsText('obs-session-result',trace);
    observationAdd(null,communityProfile.display_name||communityProfile.username,'Hết hạn phiên '+method+' '+path,'HTTP '+r.status+'; kỳ vọng '+expected+'; '+(matched?'PASS':'FAIL'),captureSecurityInspector(),null,{status:matched?'PASS':'FAIL',http:r.status,response:r.data});
    return r;
  };
  await step('DELETE','session/',200);
  try{
    const created=await step('POST','session/?lifetime=short',201);
    if(created.status!==201||created.data?.expires_in!==3)return;
    await step('GET','session/read/',200);
    obsText('obs-session-result',{trace,waiting:'Chờ phiên server hết hạn tự nhiên (3 giây); cookie vẫn có thời hạn 300 giây.'});
    await new Promise(resolve=>setTimeout(resolve,3500));
    await step('GET','session/read/',401);
    const state=await step('GET','session/',200);
    const verified=state.status===200&&state.data?.active===false&&state.data?.cookie_present===true;
    trace.push({method:'GET',path:'session/ (đối chứng)',http:state.status,expected:'cookie_present=true, active=false',matched:verified,response:state.data});
    observationAdd(null,communityProfile.display_name||communityProfile.username,'Đối chứng phiên hết hạn',verified?'Cookie vẫn được gửi, phiên không còn hiệu lực; PASS':'Không đủ đối chứng Cookie vẫn tồn tại; FAIL',captureSecurityInspector(),null,{status:verified?'PASS':'FAIL',response:state.data});
  }finally{await step('DELETE','session/',200);}
}
$('observation-clear').addEventListener('click',()=>{observationRows.length=0;observationDraw();});
$('obs-cookie-run').addEventListener('click',()=>securityAction(()=>observationRun('Đối chiếu Cookie',()=>obsCookies('POST'))));
$('obs-cookie-reset').addEventListener('click',()=>securityAction(()=>observationRun('Xóa Cookie thử nghiệm',()=>obsCookies('DELETE'))));
$('obs-session-run').addEventListener('click',()=>securityAction(()=>observationRun('Tạo và kiểm tra phiên',()=>obsSession())));
$('obs-session-reset').addEventListener('click',()=>securityAction(()=>observationRun('Hủy phiên thử nghiệm',()=>obsSession(true))));
$('obs-session-expiry').addEventListener('click',()=>securityAction(()=>observationRun('Quan sát hết hạn phiên',obsSessionExpiry)));
