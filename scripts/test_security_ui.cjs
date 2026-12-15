const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
class Element {
 constructor(id){this.id=id;this.value='';this.textContent='';this.handlers={};this.children=[];this.dataset={};this.contentWindow={id};this.attrs={};}
 addEventListener(type,fn){(this.handlers[type]??=[]).push(fn)}
 fire(type,extra={}){for(const fn of this.handlers[type]||[])fn({preventDefault(){},...extra});}
 append(...nodes){this.children.push(...nodes)} replaceChildren(){this.children=[]}
 setAttribute(k,v){this.attrs[k]=v} removeAttribute(k){delete this.attrs[k]}
 cloneNode(){const e=new Element(this.id);e.attrs={...this.attrs};return e}
 replaceWith(e){elements[this.id]=e} focus(){}
}
const elements={},get=id=>elements[id]??=new Element(id);
const tabs=['auth','rate','xss'].map(key=>{const e=new Element('tab-'+key);e.dataset.securityTab=key;return e}),panels=tabs.map(e=>{const p=new Element(e.dataset.securityTab);p.dataset.securityPanel=e.dataset.securityTab;return p});
const timers=new Map(),messages=new Set(),requests=[];let refreshes=0;
const sandbox={console,URL,Date,JSON,Number,Math,Object,String,performance,
 $:get,api:'/api/research/',results:[],inspectorResponse:null,
 document:{querySelectorAll(selector){if(selector==='[data-security-tab]')return tabs;if(selector==='[data-security-panel]')return panels;return tabs;},querySelector(selector){if(selector.includes('data-page'))return get('sidebar');return tabs.find(e=>selector.includes(e.dataset.securityTab));},createElement:()=>new Element('new')},
 window:{addEventListener:(t,fn)=>messages.add(fn),removeEventListener:(t,fn)=>messages.delete(fn)},
 setTimeout(fn,ms){const key=timers.size+1;timers.set(key,{fn,ms});return key},clearTimeout:id=>timers.delete(id),
 clearInspector(note){sandbox.inspectorResponse=null;get('metrics').textContent=note},renderResponseBody(){get('response-body').textContent=sandbox.inspectorResponse?.text||''},resizeJSONDisplay(){},refreshEvents:async()=>{refreshes++},
 send:async(method,path,body,headers)=>{requests.push({method,path,body,headers});const token=headers?.Authorization===undefined?undefined:new Headers({Authorization:headers.Authorization}).get("Authorization");let status=path.endsWith('probe/')?(token==='Bearer lab-writer'?200:token==='Bearer lab-reader'?403:401):path.endsWith('rate/')?429:201;const text=JSON.stringify(path.endsWith('rate/')?{detail:'limited'}:path.endsWith('store/')?{stored:true}:{});sandbox.inspectorResponse={text,status};get('metrics').textContent=String(status);return {status,text,data:JSON.parse(text),headers:{'retry-after':'60'},latency_ms:1,size_bytes:text.length};}
};
get('auth-case').value='missing';get('rate-identity').value='lab-reader';get('rate-count').value='8';get('security-message').value='test';
const context=vm.createContext(sandbox);vm.runInContext(fs.readFileSync('research/static/security.js','utf8'),context);
const run=code=>vm.runInContext(code,context);const settle=async()=>{for(let i=0;i<50;i++)await Promise.resolve()};
let checks=0;function check(fn){fn();checks++}
(async()=>{
 check(()=>assert.equal(requests.length,0));
 get('auth-all').fire('click');await settle();
 check(()=>assert.deepEqual(requests.map(r=>r.path),Array(4).fill('/api/research/probe/')));
 check(()=>assert.deepEqual(sandbox.results.map(r=>r.actual),[401,401,403,200]));
 check(()=>assert.ok(sandbox.results.every(r=>r.passed)));
 get('auth-authorization').value='Bearer lab-reader';get('auth-form').fire('submit');await settle();check(()=>assert.equal(sandbox.results.at(-1).actual,403));
 get('auth-authorization').value=' Bearer lab-writer ';get('auth-form').fire('submit');await settle();check(()=>assert.equal(sandbox.results.at(-1).actual,200));check(()=>assert.equal(sandbox.results.at(-1).passed,true));
 const before=requests.length;run("selectSecurityTab('rate')");get('rate-form').fire('reset');check(()=>assert.equal(requests.length,before));
 get('rate-form').fire('submit',{submitter:{id:'rate-sequence'}});await settle();
 check(()=>assert.equal(requests.filter(r=>r.path.endsWith('rate/')).length,8));
 check(()=>assert.ok(sandbox.results.filter(r=>r.case.startsWith('Rate')).every(r=>r.passed===null&&r.actual===429)));
 check(()=>assert.ok(sandbox.results.at(-1).note.includes('Retry-After=60')));
 run("selectSecurityTab('auth')");check(()=>assert.equal(get('metrics').textContent,'200'));
 check(()=>assert.equal(run('securityStates.auth.rows.length'),6));
 run("selectSecurityTab('xss')");get('xss-form').fire('submit');await settle();
 check(()=>assert.equal(requests.at(-1).path,'/api/research/xss/store/'));
 check(()=>assert.deepEqual(JSON.parse(requests.at(-1).body),{fixture:'synthetic',message:'test'}));
 check(()=>assert.equal(get('xss-before').src,undefined));
 const count=requests.length,promise=run('compareStoredXSS()'),notify=e=>[...messages].forEach(fn=>fn(e));
 check(()=>assert.equal(requests.length,count));
 check(()=>assert.match(get('xss-before').src,/mode=vulnerable/));
 notify({origin:'http://bad',source:get('xss-before').contentWindow,data:{lab:'stored-xss',executed:true}});
 notify({origin:'null',source:{},data:{lab:'stored-xss',executed:false}});
 check(()=>assert.equal(messages.size,1));
 notify({origin:'null',source:get('xss-before').contentWindow,data:{lab:'stored-xss',executed:true}});
 check(()=>assert.ok(!get('xss-verdict').textContent.startsWith('PASS')));
 notify({origin:'null',source:get('xss-after').contentWindow,data:{lab:'stored-xss',executed:false}});await promise;
 check(()=>assert.match(get('xss-verdict').textContent,/^PASS/));
 check(()=>assert.equal(messages.size,0));
 const old=get('xss-before').contentWindow,p2=run('compareStoredXSS()');notify({origin:'null',source:old,data:{lab:'stored-xss',executed:true}});
 check(()=>assert.notEqual(get('xss-before').contentWindow,old));
 [...timers.values()].find(t=>t.ms===7000).fn();await p2;
 check(()=>assert.match(get('xss-verdict').textContent,/Chưa xác nhận/));
 run("securityBusy=true;selectSecurityTab('rate')");check(()=>assert.equal(run('securityTab'),'xss'));run('securityBusy=false');
 check(()=>assert.ok(refreshes>=4));
 console.log(`PASS: ${checks} independent security UI assertions (HTTP scope, reset/tab isolation, rate observations, snapshots, XSS source/origin and timeout).`);
})().catch(e=>{console.error(e);process.exitCode=1});
