// Mock control-flow and message validation only; not browser execution evidence.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const elements=new Map(),messages=new Set(),timers=new Map(),requests=[],results=[];
class Element{
  constructor(id){this.id=id;this.dataset={};this.children=[];this.contentWindow={};this.value='';this.textContent='';}
  addEventListener(){} append(x){this.children.push(x)} replaceChildren(){this.children=[]}
  cloneNode(){return new Element(this.id)} replaceWith(e){elements.set(this.id,e)} removeAttribute(k){delete this[k]}
}
function $(id){if(!elements.has(id))elements.set(id,new Element(id));return elements.get(id)}
const fixture={id:12,source:'fixed sample',observation_fixture:true,sample_kind:'fixture'};let seq=0;
const context=vm.createContext({$,api:'/api/research/',results,securityBusy:false,securityStates:{community:{}},crypto:require('node:crypto').webcrypto,
  document:{createElement:()=>new Element('new')},window:{addEventListener:(t,fn)=>messages.add(fn),removeEventListener:(t,fn)=>messages.delete(fn)},
  setTimeout(fn){timers.set(++seq,fn);return seq},clearTimeout(id){timers.delete(id)},
  captureSecurityInspector:()=>({status:200}),restoreSecurityInspector(){},recordSecurity(){},
  send:async(method,path)=>{requests.push({method,path});return {status:200,headers:{'content-type':'text/html; charset=utf-8'}}},
  communitySend:async(method,path)=>{requests.push({method,path});return {status:200,data:fixture}},fixture});
vm.runInContext(fs.readFileSync('research/static/observations.js','utf8'),context);
const run=s=>vm.runInContext(s,context),settle=async()=>{for(let i=0;i<30;i++)await Promise.resolve()};
const notify=event=>[...messages].forEach(fn=>fn(event));
(async()=>{
  $('community-source').value='plain';await run("observeCommunity({id:1,source:'plain',observation_fixture:false},'Guest')");
  assert.equal(requests.length,0);assert.equal(run('observationRows.length'),1);
  const pending=run("observeCommunity(fixture,'User 02')");await settle();
  for(const mode of ['escaped','vulnerable']){
    const frame=$('community-observer'),url=new URL(frame.src,'http://localhost');
    assert.equal(url.pathname,'/api/research/xss/render/community/12/');assert.equal(url.searchParams.get('mode'),mode);
    const active=mode==='vulnerable';
    const data={lab:'stored-comment',id:12,mode,run:url.searchParams.get('run'),executed:active,dom:active?'Gửi yêu cầu tạm thời không khả dụng':'Sẵn sàng gửi yêu cầu',visual:{title:'Ứng dụng xử lý dữ liệu',button:active?'Không thể gửi yêu cầu':'Gửi yêu cầu',disabled:active,color:active?'yellow':'transparent'},workbench:{methods:active?'DELETE, POST, GET':'GET, POST, PUT, PATCH, DELETE'}};
    for(const invalid of [{origin:'bad',source:frame.contentWindow,data},{origin:'null',source:{},data},{origin:'null',source:frame.contentWindow,data:{...data,id:99}},{origin:'null',source:frame.contentWindow,data:{...data,extra:true}},{origin:'null',source:frame.contentWindow,data:{...data,run:'bad'}}]){
      notify(invalid);await settle();assert.equal(messages.size,1);
    }
    notify({origin:'null',source:frame.contentWindow,data});await settle();
  }
  await pending;assert.equal(results.length,2);assert.ok(results.every(r=>r.passed===true));assert.equal(run('observationRows.length'),4);assert.equal($('observation-rows').children.length,2);assert.equal(run('new Set(observationRows.filter(r=>r.id===12).map(r=>r.run.id)).size'),1);assert.ok(requests.every(r=>r.method==='GET'));assert.equal(requests.at(-1).path,'comments/12/');
  assert.equal(run("reviewMatches({dom:reviewBaseline.dom,visual:{title:reviewBaseline.title,button:reviewBaseline.button,disabled:false},review:{rating:'1/5',votes:'99',notice:'',noticeVisible:false}},'integrity-v2',true)"),false,'Wrong content must not pass integrity observation');
  assert.equal(run("reviewMatches({dom:reviewChanges['integrity-v2'].dom,visual:{title:reviewBaseline.title,button:reviewBaseline.button,disabled:false},review:{rating:'1/5',votes:'99',notice:'',noticeVisible:false}},'integrity-v2',true)"),true);
  assert.equal(run("workbenchMatches({dom:'Gửi yêu cầu tạm thời không khả dụng',visual:{title:'Ứng dụng xử lý dữ liệu',button:'Không thể gửi yêu cầu',disabled:true},workbench:{methods:'GET, POST, DELETE'}},true)"),false);
  const timeout=run("observationFrame(fixture,'escaped','verification_12345678','/test')");await settle();[...timers.values()].at(-1)();assert.equal(await timeout,null);assert.equal(messages.size,0);
  requests.length=0;
  run("obsCookieBrowser=async()=>({visible:true,httponly:false})");
  let activeSession=false,cookiePresent=false;
  context.expireSession=()=>{activeSession=false};
  run("sessionImpactWait=async()=>expireSession()");
  context.communityProfile={username:'Guest',authenticated:false};
  for(const kind of ['cookie','session']){
    context.guestSample={id:99,sample_kind:kind,author:'attacker_demo'};
    await run("observeCommunity(guestSample,'Guest')");
    assert.equal(requests.length,0,'Guest must not send cookie/session observation requests');
    assert.equal($('community-observation-panel').hidden,true);
    assert.ok($('community-view-status').textContent.includes('Đăng nhập'));
  }
  context.communityProfile={username:'victim_demo',authenticated:true};
  context.communitySend=async(method,path,body)=>{requests.push({method,path,body});if(path==='cookie-events/')return {status:201,data:{recorded:true}};return {status:200,data:{username:'victim_demo',display_name:'User 02',role:'member',authenticated:true,csrf_token:'not evidence'}}};
  context.send=async(method,path)=>{
    requests.push({method,path});let status=200,data={};
    if(path.endsWith('cookies/')&&method==='GET')data={received:{lab_observation_visible:true,lab_observation_httponly:true}};
    if(path.includes('/observations/session/')){
      if(method==='POST'){activeSession=true;cookiePresent=true;status=201;data={active:true,expires_in:3,cookie_max_age:300};}
      else if(method==='DELETE'){activeSession=false;cookiePresent=false;data={active:false};}
      else if(path.endsWith('session/'))data={active:activeSession,cookie_present:cookiePresent};
      else {status=!activeSession?401:path.endsWith('moderator/')?403:200;data=status===200?{allowed:true}:{};}
    }
    return {status,data,headers:{'content-type':'application/json'}};
  };
  await run("observeCommunity({id:13,sample_kind:'cookie',author:'User 01'},'User 02')");
  assert.deepEqual(requests.map(r=>r.method),['POST','GET','DELETE','POST']);assert.ok(requests.slice(0,3).every(r=>r.path.endsWith('/observations/cookies/')));
  assert.equal(requests.at(-1).path,'cookie-events/');assert.equal(JSON.stringify(requests.at(-1).body),JSON.stringify({sample_id:13,http_visible:true,http_httponly:true,js_visible:true,js_httponly:false}));
  assert.equal($('community-cookie-rows').children.length,2);assert.equal($('community-view-status').dataset.cookieRisk,'danger');assert.ok($('community-view-status').textContent.includes('NGUY CƠ LỘ COOKIE'));assert.ok($('community-cookie-alert').textContent.includes('Cookie') && $('community-cookie-alert').textContent.includes(' A.'));
  assert.equal(run('observationRows.at(-1).author'),'User 01');
  requests.length=0;run('obsCookieBrowser=async()=>null');await run("observeCommunity({id:13,sample_kind:'cookie',author:'attacker_demo'},'User 02')");assert.ok(!requests.some(r=>r.path==='cookie-events/'));assert.equal($('community-view-status').dataset.cookieRisk,'unknown');run('obsCookieBrowser=async()=>({visible:true,httponly:false})');
  requests.length=0;
  let logoutCalls=0;context.communityDemoLogout=async()=>{logoutCalls++;return {applied:false,confirmed:false}};
  await run("observeCommunity({id:14,sample_kind:'session',author:'User 01'},'User 02')");
  assert.ok(requests.every(r=>r.path.includes('/observations/session/')||r.method==='GET'&&r.path==='session/'));assert.equal(requests.filter(r=>r.method==='POST').length,1);assert.equal(requests.filter(r=>r.method==='DELETE').length,2);
  const trace=JSON.parse($('community-observation-detail').textContent);assert.ok(trace.every(r=>r.matched));assert.ok(trace.some(r=>r.response?.cookie_present===true&&r.response?.active===false));assert.deepEqual(trace.filter(r=>r.path==='session/edit/').map(r=>r.status),[200,401]);assert.ok(!JSON.stringify(trace).includes('csrf_token'));assert.equal($('community-session-comparison-rows').children.length,6);
  assert.ok(run('observationRows.filter(r=>r.id===14).every(r=>r.result.endsWith("PASS"))'));
  assert.equal(logoutCalls,1);
  // Negative control: expiry never occurs; must not report PASS.
  run('sessionImpactWait=async()=>{}');await run("observeCommunity({id:15,sample_kind:'session',author:'User 01'},'User 02')");assert.ok($('community-observation-status').textContent.startsWith('FAIL'));assert.equal(logoutCalls,1);
  const sourceTarget={id:7,author:'victim_demo',author_display:'User 02',source:'Đẹp ghê',original_source:'Đẹp ghê',source_comment_id:6,sample_comment_id:20,replacement:'Xấu quá',run:'test-run',armed:true};
  let target={...sourceTarget},writes=0;
  context.communitySend=async(method,path)=>{if(path==='comments/6/')return {status:200,data:{id:6,author:'victim_demo',source:'Đẹp ghê'}};assert.equal(path,'integrity/');if(method==='PATCH'){writes++;target={...target,source:'Xấu quá',armed:false};}return {status:200,data:{target:{...target}}};};
  context.beforeTarget={status:200,data:{target:{...sourceTarget}}};
  await run("observeIntegrity({id:20,viewer:'User 02',author:'User 01'},{id:20,author:'attacker_demo',integrity_text:'Xấu quá'},beforeTarget,{dom:'Đẹp ghê'},{dom:'Xấu quá'},false)");assert.equal(writes,0);
  await run("observeIntegrity({id:20,viewer:'User 02',author:'User 01'},{id:20,author:'attacker_demo',integrity_text:'Xấu quá'},beforeTarget,{dom:'Đẹp ghê'},{dom:'Xấu quá'},true)");assert.equal(writes,1);assert.equal(target.source,'Xấu quá');assert.ok($('community-observation-status').textContent.startsWith('PASS'));
  await run("observeIntegrity({id:20,viewer:'User 02',author:'User 01'},{id:20,author:'attacker_demo',integrity_text:'Xấu quá'},beforeTarget,{dom:'Đẹp ghê'},{dom:'Xấu quá'},true)");assert.equal(writes,1);
  console.log('PASS: community observation mock (normal text, automatic fixed fixture, single frame, invalid messages, timeout, GET-only and readback).');
})().catch(e=>{console.error(e);process.exitCode=1});
