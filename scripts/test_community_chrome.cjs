// Local trusted-comment UI regression, using a fresh Chrome profile and isolated SQLite DB.
// No exploit execution, credentials inspection, or writes to the user's database.
const fs=require('node:fs'),path=require('node:path'),net=require('node:net');
const {spawn,spawnSync}=require('node:child_process');
const assert=require('node:assert/strict'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'..'),verification=path.join(root,'.verification');
const python=process.env.LAB_PYTHON||path.resolve(root,'..','.venv','Scripts','python.exe');
const chrome=process.env.LAB_CHROME||'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let server,browser,ws;
async function until(fn,description,ms=15000){const end=Date.now()+ms;let last;while(Date.now()<end){try{const value=await fn();if(value)return value;}catch(e){last=e;}await sleep(150);}throw Error(description+(last?': '+last.message:''));}
async function port(){const s=net.createServer();await new Promise((r,j)=>s.once('error',j).listen(0,'127.0.0.1',r));const p=s.address().port;await new Promise(r=>s.close(r));return p;}
async function main(){
  if(!fs.existsSync(chrome)||!fs.existsSync(python)){console.log('NOT RUN: Chrome or Python unavailable');process.exitCode=2;return;}
  fs.mkdirSync(verification,{recursive:true});
  const p=await port(),base=`http://127.0.0.1:${p}`;
  const log=fs.openSync(path.join(verification,'community-chrome-server.log'),'w');
  server=spawn(python,['-u','scripts/run_isolated_lab.py','--port',String(p)],{cwd:root,windowsHide:true,env:{...process.env,PYTHONUTF8:'1',LAB_SHOW_COMMUNITY_XSS:'1'},stdio:['ignore',log,log]});fs.closeSync(log);
  const db=await until(async()=>{const r=await fetch(base+'/');const n=r.headers.get('x-lab-isolated-database');if(!n||!/^isolated-[0-9-]+\.sqlite3$/.test(n))return false;const f=path.join(verification,n);return fs.existsSync(f)?f:false;},'Isolated DB marker unavailable');
  const password=crypto.randomBytes(24).toString('hex');
  const provision=`import os,sys\nos.environ['DJANGO_SETTINGS_MODULE']='research.settings'\nfrom django.conf import settings\nsettings.DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':sys.argv[1]}}\nimport django\ndjango.setup()\nfrom django.contrib.auth import get_user_model\nfor name in ('attacker_demo','victim_demo','admin_demo'):\n get_user_model().objects.create_user(name,password=os.environ['LAB_TEST_PASSWORD'])`;
  const seed=spawnSync(python,['-c',provision,db],{cwd:root,windowsHide:true,env:{...process.env,LAB_TEST_PASSWORD:password},encoding:'utf8'});
  assert.equal(seed.status,0,'Could not seed isolated DB');
  if(process.argv.includes('--http-only')){
    // Direct HTTP clients for backend integration, not a browser cookie-policy test.
    // Cookies belong only to this isolated process/database and are never printed.
    function client(){const cookies=new Map();let csrf='';return async(method,route,data)=>{
      const response=await fetch(base+'/api/research/xss/community/'+route,{method,headers:{'X-Lab-Request':'research',...(csrf?{'X-CSRFToken':csrf}:{}),...(cookies.size?{Cookie:[...cookies].map(([n,v])=>n+'='+v).join('; ')}:{}),...(data?{'Content-Type':'application/json'}:{})},...(data?{body:JSON.stringify(data)}:{})});
      for(const header of response.headers.getSetCookie()){const item=header.split(';')[0],at=item.indexOf('=');const name=item.slice(0,at),value=item.slice(at+1);if(value)cookies.set(name,value);else cookies.delete(name);}
      const json=await response.json();if(json.csrf_token)csrf=json.csrf_token;return {status:response.status,json};
    };}
    const a=client(),b=client(),admin=client();
    for(const c of [a,b,admin])assert.equal((await c('GET','session/')).json.username,'Guest');
    assert.equal((await a('POST','session/',{username:'attacker_demo',password})).status,200);
    assert.equal((await b('GET','session/')).json.username,'Guest');
    const source='<b>Kiểm tra văn bản</b>',created=await a('POST','comments/',{source});assert.equal(created.status,201);const route='comments/'+created.json.id+'/';
    assert.equal((await b('GET',route)).json.source,source);assert.equal((await b('POST','comments/',{source})).status,401);
    assert.equal((await b('POST','session/',{username:'victim_demo',password})).status,200);
    assert.equal((await b('PUT',route,{source:'Other user'})).status,403);assert.equal((await b('DELETE',route)).status,403);
    assert.equal((await a('PUT',route,{source:'Updated'})).status,200);assert.equal((await a('PATCH',route,{source:'Patched'})).status,200);assert.equal((await b('GET',route)).json.source,'Patched');
    assert.equal((await admin('POST','session/',{username:'admin_demo',password})).status,200);assert.equal((await admin('PUT',route,{source:'Moderator edit'})).status,403);assert.equal((await admin('DELETE',route)).status,200);assert.equal((await b('GET',route)).status,404);
    assert.equal((await a('POST','logout/')).status,200);assert.equal((await a('GET','session/')).json.username,'Guest');assert.equal((await b('GET','session/')).json.username,'victim_demo');
    console.log('PASS: live HTTP, independent client sessions, public GET, POST/PUT/PATCH/DELETE, 401/403/404, moderator rights, logout. NOT browser evidence.');return;
  }
  const profile=fs.mkdtempSync(path.join(verification,'chrome-community-'));
  const chromeLog=fs.openSync(path.join(verification,'community-chrome-browser.log'),'w');
  browser=spawn(chrome,['--headless=new','--remote-debugging-port=0','--remote-debugging-address=127.0.0.1',`--user-data-dir=${profile}`,'--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','about:blank'],{windowsHide:true,stdio:['ignore',chromeLog,chromeLog]});fs.closeSync(chromeLog);
  const endpoint=await until(()=>{const f=path.join(profile,'DevToolsActivePort');if(!fs.existsSync(f))return false;const [port,url]=fs.readFileSync(f,'utf8').trim().split(/\r?\n/);return `ws://127.0.0.1:${port}${url}`;},'Chrome DevTools unavailable');
  ws=new WebSocket(endpoint);await new Promise((r,j)=>{ws.addEventListener('open',r,{once:true});ws.addEventListener('error',j,{once:true});});
  let next=0;const pending=new Map();
  ws.addEventListener('message',e=>{const msg=JSON.parse(e.data);if(msg.id&&pending.has(msg.id)){const p=pending.get(msg.id);pending.delete(msg.id);if(msg.error)p.reject(Error(msg.error.message));else p.resolve(msg.result);}});
  function call(method,params={},sessionId){return new Promise((resolve,reject)=>{const id=++next;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));setTimeout(()=>{if(pending.delete(id))reject(Error('CDP timeout '+method));},10000).unref();});}
  async function page(){const {browserContextId}=await call('Target.createBrowserContext');const {targetId}=await call('Target.createTarget',{url:'about:blank',browserContextId});const {sessionId}=await call('Target.attachToTarget',{targetId,flatten:true});
    async function evaluate(expression){const result=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true},sessionId);if(result.exceptionDetails)throw Error('Browser evaluation failed');return result.result.value;}
    await call('Page.navigate',{url:base+'/'},sessionId);
    await until(()=>evaluate("!!document.querySelector('[data-page=tn04]')&&document.readyState==='complete'"),'Lab page did not load');
    return {evaluate,click:async selector=>{await until(()=>evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});return !!e&&!e.disabled&&e.getClientRects().length>0})()`),'Control unavailable: '+selector);await evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`);},set:async(selector,value)=>evaluate(`document.querySelector(${JSON.stringify(selector)}).value=${JSON.stringify(value)}`),wait:async(expression,label,ms)=>until(()=>evaluate(expression),label,ms),screenshot:async(name)=>{await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false},sessionId);await evaluate("document.querySelector('#community-observation-panel').scrollIntoView({block:'start'})");await sleep(250);const shot=await call('Page.captureScreenshot',{format:'png'},sessionId);fs.writeFileSync(path.join(verification,name),Buffer.from(shot.data,'base64'));}};
  }
  async function enter(x){await x.click('[data-page="community-lab"]');await x.wait("document.querySelector('#community-session-status').textContent.includes('Guest') && !document.querySelector('#community-signin').disabled",'Guest session unavailable');}
  async function login(x,name,label){await x.set('#community-username',name);await x.set('#community-password',password);await x.click('#community-signin');await x.wait(`document.querySelector('#community-session-status').textContent.includes(${JSON.stringify(label)})&&!document.querySelector('#community-logout').disabled`,'Login failed: '+label);assert.equal(await x.evaluate(`!document.querySelector('#request-view').textContent.includes(${JSON.stringify(password)})`),true);}
  async function comments(x){await x.click('#community-tab-comments');await x.wait("!document.querySelector('#community-refresh').disabled",'Comments unavailable');}
  async function controls(x,expected){assert.deepEqual(await x.evaluate("['post','put','patch','delete'].map(k=>!document.querySelector('#community-'+k).disabled)"),expected);}
  const a=await page(),b=await page(),admin=await page();await enter(a);await enter(b);await enter(admin);
  await login(a,'attacker_demo','Người dùng 01');await comments(a);await controls(a,[true,false,false,false]);
  await a.set('#community-source','<b>Văn bản kiểm thử</b>');await a.click('#community-post');await a.wait("document.querySelector('#community-comment-status').textContent.includes('201')&&!document.querySelector('#community-refresh').disabled",'POST failed');
  assert.equal(await a.evaluate("document.querySelector('#community-rows').textContent.includes('<b>Văn bản kiểm thử</b>')&&!document.querySelector('#community-rows b')"),true);console.log('PASS: browser login, POST and text-only comment rendering');
  await comments(b);await b.wait("document.querySelector('#community-rows').textContent.includes('Văn bản kiểm thử')",'Guest cannot see comment');await controls(b,[false,false,false,false]);await b.click('#community-tab-session');await login(b,'victim_demo','Người dùng 02');await comments(b);await b.click('#community-rows tr[data-comment-id]');await b.wait("document.querySelector('#community-selection').textContent.startsWith('#')&&!document.querySelector('#community-unselect').disabled",'View failed');await controls(b,[false,false,false,false]);assert.equal(await b.evaluate("document.querySelector('#community-source').readOnly"),true);await b.click('#community-unselect');await controls(b,[true,false,false,false]);console.log('PASS: independent guest/user sessions, public read and non-owner controls');
  await a.click('#community-rows tr[data-comment-id]');await a.wait("!document.querySelector('#community-patch').disabled",'Owner controls failed');await controls(a,[false,true,true,true]);await a.set('#community-source','Nội dung đã sửa');await a.click('#community-patch');await a.wait("document.querySelector('#community-comment-status').textContent.includes('200')&&document.querySelector('#community-rows').textContent.includes('Nội dung đã sửa')&&!document.querySelector('#community-refresh').disabled",'Owner PATCH failed');console.log('PASS: owner View, PATCH and read-back');
  await login(admin,'admin_demo','Quản trị viên');await comments(admin);await admin.click('#community-rows tr[data-comment-id]');await admin.wait("!document.querySelector('#community-delete').disabled",'Admin controls failed');await controls(admin,[false,false,false,true]);console.log('PASS: moderator can delete but cannot edit another user’s comment');
  // Two independent browser contexts: saving never executes; reading automatically observes.
  for(const kind of ['fixture','cookie','integrity','session']){
    await a.evaluate(`(()=>{const e=document.querySelector('#community-sample');e.value=${JSON.stringify(kind)};e.dispatchEvent(new Event('change'));})()`);
    const source=await a.evaluate("document.querySelector('#community-source').value");assert.ok(source.length>0);
    await a.click('#community-post');await a.wait("!document.querySelector('#community-post').disabled&&document.querySelector('#community-comment-status').textContent.includes('201')",'Sample POST failed: '+kind);
    assert.equal(await a.evaluate("document.querySelector('#community-observation-panel').hidden"),true,'Saving triggered observation');
    const id=await a.evaluate("Number([...document.querySelectorAll('#community-rows tr[data-comment-id]')].at(-1).dataset.commentId)");
    await b.click('#community-refresh');await b.wait(`!!document.querySelector('#community-rows tr[data-comment-id="${id}"]')&&!document.querySelector('#community-refresh').disabled`,'Sample not visible: '+kind);
    if(kind==='integrity'){await b.set('#community-source','Đẹp ghê');await b.click('#community-post');await b.wait("document.querySelector('#community-comment-status').textContent.includes('201')&&!document.querySelector('#community-post').disabled",'Ordinary comment unavailable');}
    await b.click(`#community-rows tr[data-comment-id="${id}"]`);
    await b.wait(kind==='session'?"!document.querySelector('#community-session-impact-alert').hidden && !document.querySelector('#community-signin').disabled":"!document.querySelector('#community-unselect').disabled",'Observation did not finish: '+kind,25000);
    const evidence=await b.evaluate("document.querySelector('#community-observation-evidence').textContent+' '+document.querySelector('#community-observation-detail').textContent+' '+document.querySelector('#community-observation-status').textContent");
    const log=await b.evaluate("document.querySelector('#observation-rows').textContent");
    if(kind==='fixture'){
      assert.equal(await b.evaluate("document.querySelector('#community-observer').hidden"),true,'Sandbox must be hidden after real controls change: '+evidence);
      assert.equal(await b.evaluate("communityUiImpactSnapshot().methods"),'DELETE, POST');
      assert.ok(await b.evaluate("document.querySelector('#community-put').hidden && document.querySelector('#community-patch').hidden && document.querySelector('#community-post').disabled && document.querySelector('#community-delete').disabled"));
      assert.equal(await b.evaluate("getComputedStyle(document.querySelector('#community-delete')).backgroundColor"),'rgb(185, 28, 28)');
      assert.equal((evidence.match(/PASS/g)||[]).length>=2,true,'DOM evidence missing: '+evidence);
      assert.ok(log.includes('PASS'),'No observed PASS');
      const pair=await b.evaluate(`observationRows.filter(r=>r.id===${id}&&r.detail?.mode).map(r=>r.detail.observed)`);
      assert.equal(pair.length,2);assert.equal(pair[0].visual.disabled,false);
      if(kind==='fixture'){
        assert.equal(pair[0].workbench.methods,'GET, POST, PUT, PATCH, DELETE');assert.equal(pair[1].workbench.methods,'DELETE, POST, GET');assert.equal(pair[1].visual.disabled,true);assert.notEqual(pair[0].visual.color,pair[1].visual.color);
      }else{
        assert.equal(pair[0].review.rating,'4/5');assert.equal(pair[0].review.votes,'12');assert.equal(pair[0].review.noticeVisible,false);assert.equal(pair[1].review.rating,'1/5');assert.equal(pair[1].review.votes,'99');assert.equal(pair[1].review.noticeVisible,false);assert.equal(pair[1].visual.disabled,false);
      }
      assert.notEqual(pair[0].dom,pair[1].dom);console.log('PASS: actual before/after review values for '+kind);
      assert.equal(await b.evaluate("document.querySelector('#community-review-comparison-rows').children.length"),kind==='fixture'?5:7);
      const emphasized=await b.evaluate("document.querySelectorAll('#community-review-comparison-rows .review-changed').length");
      assert.equal(emphasized,kind==='fixture'?4:3,'Unexpected number of changed review fields');
      if(process.argv.includes('--screenshots'))await b.screenshot('reader-impact-'+kind+'.png');
    }else if(kind==='integrity'){const trace=await b.evaluate("JSON.parse(document.querySelector('#community-observation-detail').textContent)");assert.deepEqual(trace.map(r=>r.target.source),['Đẹp ghê','Đẹp ghê','Xấu quá','Xấu quá']);assert.ok(trace.every(r=>r.target.id===trace[0].target.id&&r.target.author===trace[0].target.author));assert.ok(evidence.includes('PASS'));assert.ok(await b.evaluate("!!document.querySelector('#community-rows .integrity-overlaid')"));}
    else if(kind==='cookie'){assert.ok(evidence.includes('PASS'),'Cookie evidence missing: '+evidence);}
    else{const trace=await b.evaluate(`observationRows.filter(r=>r.id===${id}&&r.detail?.path).map(r=>r.detail)`);assert.ok(trace.every(step=>step.matched),JSON.stringify(trace));assert.ok(trace.some(step=>step.response?.cookie_present===true&&step.response?.active===false));assert.deepEqual(trace.filter(step=>step.path==='session/edit/').map(step=>step.status),[200,401]);assert.ok(await b.evaluate("communityTab==='session' && communityProfile.authenticated===false && !document.querySelector('#community-session-impact-alert').hidden"));assert.ok(await b.evaluate(`observationRows.some(r=>r.id===${id}&&r.detail?.confirmed===true)`));}
    const dbRead=spawnSync(python,['-c',"import sqlite3,sys,json; from pathlib import Path; c=sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro',uri=True); row=c.execute('SELECT source FROM research_communitycomment WHERE id=?',(int(sys.argv[2]),)).fetchone(); print(json.dumps(row[0]))",db,String(id)],{cwd:root,windowsHide:true,encoding:'utf8'});
    assert.equal(dbRead.status,0,'SQLite readback failed');assert.equal(JSON.parse(dbRead.stdout),source,'Stored source changed during observation');
    console.log('PASS: automatic browser observation for '+kind);
    if(kind==='integrity'){
      await b.click('#community-permission-check');
      await b.wait("!document.querySelector('#community-permission-check').disabled&&!document.querySelector('#community-permission-result').hidden",'Permission observation unavailable');
      const check=await b.evaluate("JSON.parse(document.querySelector('#community-permission-result').textContent)");
      assert.ok(check.unchanged&&check.checks.every(c=>c.http===403&&c.status==='PASS'),JSON.stringify(check));
      console.log('PASS: browser authorization and CSRF controls do not mutate comment');
    }
    if(kind==='session'){await login(b,'victim_demo','Người dùng 02');await comments(b);}else await b.click('#community-unselect');
  }
  await b.click('#community-tab-defense');
  await b.evaluate("document.querySelector('#obs-session-expiry').closest('details').open=true");
  await b.click('#obs-session-expiry');
  await b.wait("!document.querySelector('#obs-session-expiry').disabled&&document.querySelector('#obs-session-result').textContent.includes('401')",'Session expiry unavailable');
  const expiry=await b.evaluate("JSON.parse(document.querySelector('#obs-session-result').textContent)");
  assert.ok(expiry.every(step=>step.matched)&&expiry.some(step=>step.http===401),JSON.stringify(expiry));
  console.log('PASS: browser observed natural expiration of isolated server session');
  await a.click('#community-tab-session');await a.click('#community-logout');await a.wait("document.querySelector('#community-session-status').textContent.includes('Guest')&&!document.querySelector('#community-signin').disabled",'Logout failed');
  await b.click('#community-tab-session');await b.wait("document.querySelector('#community-session-status').textContent.includes('Người dùng 02')&&!document.querySelector('#community-logout').disabled",'Other session lost');console.log('PASS: logout isolated to its browser context');
}
main().catch(e=>{console.error('FAILED:',e.message);process.exitCode=1;}).finally(()=>{try{ws?.close();}catch{}browser?.kill();server?.kill();});
