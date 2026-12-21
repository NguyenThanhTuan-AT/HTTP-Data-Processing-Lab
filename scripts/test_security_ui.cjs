// Công cụ thực nghiệm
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
const timers=new Map(),messages=new Set(),requests=[];let refreshes=0;const items=[{id:1,name:"Laptop",quantity:10}];const sample={id:1,method:"PATCH",source:'<script>lab.demo("PATCH", {"id":1,"quantity":1});</script>',ops:[{method:"PATCH",params:{id:1,quantity:1}}]};
const sandbox={console,URL,URLSearchParams,Date,JSON,Number,Math,Object,String,performance,crypto:require("node:crypto").webcrypto,
 $:get,api:'/api/research/',results:[],inspectorResponse:null,
 document:{querySelectorAll(selector){if(selector==='[data-security-tab]')return tabs;if(selector==='[data-security-panel]')return panels;if(selector==='[data-xss-method]')return [];return tabs;},querySelector(selector){if(selector.includes('data-page'))return get('sidebar');return tabs.find(e=>selector.includes(e.dataset.securityTab));},createElement:()=>new Element('new')},
 window:{addEventListener:(t,fn)=>messages.add(fn),removeEventListener:(t,fn)=>messages.delete(fn)},
 setTimeout(fn,ms){const key=timers.size+1;timers.set(key,{fn,ms});return key},clearTimeout:id=>timers.delete(id),
 clearInspector(note){sandbox.inspectorResponse=null;get('metrics').textContent=note},renderResponseBody(){get('response-body').textContent=sandbox.inspectorResponse?.text||''},resizeJSONDisplay(){},refreshEvents:async()=>{refreshes++},
 send:async(method,path,body,headers)=>{requests.push({method,path,body,headers});const token=headers?.Authorization===undefined?undefined:new Headers({Authorization:headers.Authorization}).get("Authorization");let status=200,data={};if(path.endsWith('probe/'))status=(token==='Bearer lab-writer'||token==='Basic bGFiLXdyaXRlcjpkZW1v')?200:(token==='Bearer lab-reader'||token==='Basic bGFiLXJlYWRlcjpkZW1v')?403:401;else if(path.endsWith('rate/')){status=429;data={detail:'limited'}}else if(path.endsWith('payloads/')){if(method==='POST'){status=201;data=sample}else data={payloads:[],items:JSON.parse(JSON.stringify(items))}}else if(path.endsWith('data/')){if(method==='PATCH')items[0].quantity=JSON.parse(body).quantity;data={items:JSON.parse(JSON.stringify(items))}}const text=JSON.stringify(data);sandbox.inspectorResponse={text,status};get('metrics').textContent=String(status);return {status,text,data,headers:{'retry-after':'60'},latency_ms:1,size_bytes:text.length};}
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
 run("selectSecurityTab('xss')");await settle();check(()=>assert.equal(requests.at(-1).path,'/api/research/xss/payloads/'));
 get('xss-form').fire('submit');await settle();check(()=>assert.equal(requests.at(-1).path,'/api/research/xss/payloads/'));
 check(()=>assert.equal(run('xssSelected.id'),1));
 const notify=e=>[...messages].forEach(fn=>fn(e));
 const p1=run("runXss('vulnerable')");await settle();
 const frame=get('xss-frame'),runId=new URL(frame.src,'http://localhost').searchParams.get('run');
 check(()=>assert.match(frame.src,/mode=vulnerable/));
 const count=requests.length;
 notify({origin:'http://bad',source:frame.contentWindow,data:{lab:'stored-xss-v2',run:runId,executed:true,ops:sample.ops}});
 notify({origin:'null',source:{},data:{lab:'stored-xss-v2',run:runId,executed:true,ops:sample.ops}});
 notify({origin:'null',source:frame.contentWindow,data:{lab:'stored-xss-v2',run:'bad',executed:true,ops:sample.ops}});
 await settle();check(()=>assert.equal(requests.length,count));
 notify({origin:'null',source:frame.contentWindow,data:{lab:'stored-xss-v2',run:runId,executed:true,ops:sample.ops}});await p1;
 check(()=>assert.equal(items[0].quantity,1));check(()=>assert.equal(requests.filter(r=>r.method==='PATCH').length,1));
 const p2=run("runXss('escaped')");await settle();
 const f2=get('xss-frame'),r2=new URL(f2.src,'http://localhost').searchParams.get('run');
 check(()=>assert.notEqual(frame.contentWindow,f2.contentWindow));
 notify({origin:'null',source:frame.contentWindow,data:{lab:'stored-xss-v2',run:r2,executed:true,ops:sample.ops}});
 notify({origin:'null',source:f2.contentWindow,data:{lab:'stored-xss-v2',run:r2,executed:false,ops:null}});await p2;
 check(()=>assert.equal(requests.filter(r=>r.method==='PATCH').length,1));check(()=>assert.equal(items[0].quantity,1));
 check(()=>assert.equal(run("xssComparisons.get(1).escaped.impact"),'Không'));
 const p3=run("runXss('vulnerable')");await settle();[...timers.values()].find(t=>t.ms===7000).fn();await p3;
 check(()=>assert.match(get('xss-verdict').textContent,/Chưa xác nhận/));
 check(()=>assert.equal(requests.filter(r=>r.method==='PATCH').length,1));
 run("securityBusy=true;selectSecurityTab('rate')");check(()=>assert.equal(run('securityTab'),'xss'));run('securityBusy=false');
 get('auth-case').value='basic_writer';get('auth-case').fire('change');
 check(()=>assert.equal(get('auth-authorization').value,'Basic bGFiLXdyaXRlcjpkZW1v'));
 get('auth-form').fire('submit');await settle();
 check(()=>assert.equal(sandbox.results.at(-1).actual,200));check(()=>assert.equal(sandbox.results.at(-1).passed,true));
 get('xss-viewer').value='lab_admin';get('xss-httponly').checked=true;
 const p4=run("runXss('vulnerable')");await settle();
 const f4=get('xss-frame'),u4=new URL(f4.src,'http://localhost');
 check(()=>assert.equal(f4.hidden,false));
 check(()=>assert.equal(u4.searchParams.get('viewer'),'lab_admin'));
 check(()=>assert.equal(u4.searchParams.get('httponly'),'1'));
 notify({origin:'null',source:f4.contentWindow,data:{lab:'stored-xss-v2',run:u4.searchParams.get('run'),executed:true,ops:sample.ops,cookieLeak:'Bị chặn bởi cờ HttpOnly'}});await p4;
 check(()=>assert.equal(run("xssComparisons.get(1).vulnerable.cookie"),'Bị chặn bởi cờ HttpOnly'));
 check(()=>assert.ok(refreshes>=4));
 console.log(`PASS: ${checks} independent security UI assertions (HTTP scope, reset/tab isolation, rate observations, snapshots, XSS source/origin and timeout).`);
})().catch(e=>{console.error(e);process.exitCode=1});
