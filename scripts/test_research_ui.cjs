// Công cụ thực nghiệm
// Execute the real request editor logic with deterministic DOM/fetch boundaries.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const elements = new Map();
function el(id) {
  if (!elements.has(id)) elements.set(id, {
    value: id === 'method' ? 'GET' : '', checked: id === 'pretty-json', textContent: '',
    className: '', attrs: {}, handlers: {},
    setAttribute(k, v) { this.attrs[k] = v; },
    addEventListener(type, fn) { (this.handlers[type] ??= []).push(fn); }
  });
  return elements.get(id);
}
let calls = [], status = 200, body = '{"items":[]}', type = 'application/json', fail = false;
const context = vm.createContext({
  document: {getElementById: el, querySelectorAll: () => []},
  URL, TextDecoder, Uint8Array, performance, location: {origin: 'http://127.0.0.1:8016'},
  fetch: async (url, options) => {
    calls.push({url: String(url), ...options});
    assert.equal(options.redirect, 'error');
    assert.equal(options.credentials, 'omit');
    if (fail) throw new TypeError('Network or redirect rejected');
    return {status, ok: status < 300,
      headers: new Map([['content-type', type], ['set-cookie', 'private-cookie']]),
      arrayBuffer: async () => new TextEncoder().encode(body).buffer};
  }
});
const source = fs.readFileSync(path.join(__dirname, '../research/static/research.js'), 'utf8');
vm.runInContext(source.split('function addRow')[0], context);
vm.runInContext('async function refreshEvents() {}', context);
const run = code => vm.runInContext(code, context);
async function submit() {
  for (const fn of el('request-form').handlers.submit) await fn({preventDefault() {}, submitter: {disabled: false}});
}
async function send(path) { return run(`send('GET',${JSON.stringify(path)})`); }
(async () => {
  let assertions = 0;
  const bad = ['/api/hhhh/i', '/admin/', '/api/admin/', '/api/research/admin/',
    '//outside.invalid/api/research/', 'https://outside.invalid/api/research/',
    'http://127.0.0.1:8016/api/research/items/', '/api/research/../admin/',
    '/api/research/./items/', '/api/research/%2e%2e/admin/', '/api/research/%252e%252e/admin/',
    '/api/research/items%2f..%2fadmin/', '/api/research//items/', '/api/research/\\admin/',
    '/api/research/items/#fragment', '/api/research/items/ /', '/api/research/%69tems/'];
  for (const p of bad) {
    body = '{"items":[]}'; await send('/api/research/items/');
    const before = calls.length;
    await assert.rejects(() => send(p));
    assert.equal(calls.length, before); assert.equal(el('response-body').textContent, '');
    assert(el('metrics').textContent.includes('Không có HTTP status')); assertions++;
  }
  for (const p of ['/api/research/not-found/', '/api/research/items/999999/', '/api/research/items/?q=%E1%BA%A3nh&min_quantity=2']) {
    status = 404; body = '{"detail":"Not found."}'; const before = calls.length;
    await send(p); assert.equal(calls.length, before + 1); assert(el('metrics').textContent.includes('404')); assertions++;
  }
  fail = true; await assert.rejects(() => send('/api/research/items/'));
  assert.equal(el('response-body').textContent, ''); assert.equal(el('response-headers').textContent, '');
  assert(el('metrics').textContent.includes('Không có HTTP status')); fail = false; assertions++;
  el('endpoint').value = '/api/research/items/'; el('headers').value = '{"x';
  status = 400; body = '{"stage":"headers","detail":"Invalid headers"}'; await submit();
  assert(calls.at(-1).url.endsWith('/headers/validate/'));
  assert.equal(JSON.parse(calls.at(-1).body).headers_raw, '{"x');
  assert(el('request-status').textContent.includes('API đích không được gọi')); assertions++;
  el('headers').value = '{"Authorization":"private-value","Host":"other"}'; await submit();
  assert(!el('request-view').textContent.includes('private-value'));
  // Out-of-scope target never reaches even the helper.
  el('endpoint').value = '/api/hhhh/i'; const before = calls.length; await submit();
  assert.equal(calls.length, before); assert.equal(el('response-body').textContent, ''); assertions++;
  for (const method of ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']) {
    el('method').value = method; run('applyMethodDefaults()');
    const preset = el('body').value; el('body').value = 'changed';
    for (const fn of el('request-form').handlers.reset) fn({preventDefault() {}});
    assert.equal(el('method').value, method); assert.equal(el('body').value, preset);
    assert.equal(el('body').disabled, ['GET', 'DELETE'].includes(method)); assertions++;
  }
  el('method').value = 'POST'; run('applyMethodDefaults()');
  for (const raw of ['', '{"name":', '[]']) {
    el('body').value = raw; body = '{"detail":"Bad data"}'; status = 400; await submit();
    assert.equal(calls.at(-1).body, raw); assertions++;
  }
  status = 200; body = '{"token":"private-token","quantity":7}'; type = 'application/json';
  await send('/api/research/items/'); assert(el('response-body').textContent.includes('private-token'));
  assert(el('response-headers').textContent.includes('private-cookie')); assertions++;
  for (const [t, text] of [['text/csv','id,name\r\n1,demo\r\n'], ['text/html','<h1>404</h1>']]) {
    type = t; body = text; await send('/api/research/not-found/'); assert.equal(el('response-body').textContent, text); assertions++;
  }
  type = 'application/json'; body = ' {"quantity":2}\n'; await send('/api/research/items/');
  const count = calls.length, metrics = el('metrics').textContent;
  el('pretty-json').checked = false; run('renderResponseBody()'); assert.equal(el('response-body').textContent, body);
  assert.equal(calls.length, count); assert.equal(el('metrics').textContent, metrics); assertions++;
  status=200;body='{"message":"Đã xóa bản ghi thành công.","id":57}';el('method').value='DELETE';el('endpoint').value='/api/research/items/57/';el('headers').value='{}';await submit();
  assert.deepEqual(JSON.parse(el('response-body').textContent),JSON.parse(body));assert.equal(el('request-status').textContent,'');assert(!el('response-note').textContent.includes('xóa'));assertions++;
  status=404;body='{"detail":"Not found."}';await submit();assert.equal(el('request-status').textContent,'');assertions++;
  status=200;body='{"integer":9007199254740993,"name":"a b"}';await send('/api/research/items/');assert(el('response-body').textContent.includes('9007199254740993'));assertions++;
  status=204;body='';await send('/api/research/items/');assert.equal(el('response-body').textContent,'');assertions++;
  const editor=el('body');editor.disabled=false;let editorHeight=160;
  editor.getBoundingClientRect=()=>({height:editorHeight});editor.classList={toggle(){}};
  const originalJSON='{"n":9007199254740993,"text":"a b","escape":"\\u0061","nested":[1,{"x":2}]}';
  editor.value=originalJSON;run("resizeJSONEditor($('body'))");
  assert(editor.value.includes('\n'));assert(editor.value.includes('9007199254740993'));assert(editor.value.includes('\\u0061'));assertions++;
  editorHeight=48;run("resizeJSONEditor($('body'))");assert.equal(editor.value,originalJSON);assertions++;
  editor.value=' {"name": ';editorHeight=160;run("resizeJSONEditor($('body'))");assert.equal(editor.value,' {"name": ');assertions++;
  editor.disabled=true;editor.value=originalJSON;run("resizeJSONEditor($('body'))");assert.equal(editor.value,originalJSON);assertions++;
  const output=el('response-body');let outputHeight=48;output.style={height:'48px'};output.getBoundingClientRect=()=>({height:outputHeight});
  run(`inspectorResponse={text:${JSON.stringify(originalJSON)},size:100,contentType:'application/json',status:200}`);
  el('pretty-json').checked=true;run('renderResponseBody()');assert.equal(output.textContent,originalJSON);assertions++;
  outputHeight=160;run('renderResponseBody()');assert(output.textContent.includes('\n'));assert(output.textContent.includes('9007199254740993'));assertions++;
  el('pretty-json').checked=false;run('renderResponseBody()');assert.equal(output.textContent,originalJSON);assertions++;
  // Exercise the actual shared splitter with deterministic pointer/keyboard geometry.
  run(source.slice(source.indexOf('function initWorkspaceDivider('), source.lastIndexOf("initWorkspaceDivider($('lab-workspace')")));
  const initDivider = run('initWorkspaceDivider');
  const values = new Map(), classes = new Set(), saved = new Map();
  const workspace = {clientWidth:1018, style:{setProperty:(key,value)=>values.set(key,value)},
    classList:{add:value=>classes.add(value), remove:value=>classes.delete(value)}};
  const storage = {getItem:key=>saved.get(key), setItem:(key,value)=>saved.set(key,value)};
  function newDivider(store = storage) {
    const handlers = {}, attrs = {};
    const divider = {offsetWidth:18, handlers, attrs, capture:null, focus(){},
      setPointerCapture(id){this.capture=id;}, setAttribute(key,value){attrs[key]=value;},
      addEventListener(type,fn){handlers[type]=fn;}};
    initDivider(workspace, divider, store); return divider;
  }
  let divider = newDivider();
  const fire = (type, props={}) => divider.handlers[type]({type, button:0, pointerId:1, clientX:0, preventDefault(){}, ...props});
  const expectRatio = ratio => {
    assert.equal(values.get('--workspace-left'), `${ratio}fr`);
    assert.equal(values.get('--workspace-right'), `${100-ratio}fr`);
    assert.equal(divider.attrs['aria-valuenow'], String(ratio));
  };
  expectRatio(59);assertions++;
  const priorContent = [el('request-view').textContent,el('response-headers').textContent,output.textContent];
  const priorCalls = calls.length;
  fire('pointerdown',{clientX:590});fire('pointermove',{clientX:490});expectRatio(49);
  assert(classes.has('is-resizing'));assert.equal(divider.capture,1);assertions++;
  fire('pointermove',{clientX:0,pointerId:2});expectRatio(49);assertions++;
  fire('pointerup',{clientX:0});expectRatio(35);assert(!classes.has('is-resizing'));assertions++;
  divider=newDivider();expectRatio(35);assertions++;
  fire('keydown',{key:'ArrowRight'});expectRatio(40);assertions++;
  fire('keydown',{key:'End'});expectRatio(65);assertions++;
  fire('keydown',{key:'ArrowRight'});expectRatio(65);assertions++;
  fire('dblclick');expectRatio(59);assertions++;
  fire('pointerdown',{clientX:590});fire('pointermove',{clientX:600});fire('pointercancel');
  expectRatio(60);assert(!classes.has('is-resizing'));assertions++;
  divider.offsetWidth=0;fire('pointerdown');fire('pointermove',{clientX:-100});expectRatio(60);assertions++;
  divider=newDivider({getItem(){throw Error('blocked');},setItem(){throw Error('blocked');}});
  expectRatio(59);fire('keydown',{key:'Home'});expectRatio(35);assertions++;
  assert.deepEqual([el('request-view').textContent,el('response-headers').textContent,output.textContent],priorContent);
  assert.equal(calls.length,priorCalls);assertions++;
  // Full-width Inspector resize handles: each field is independently adjustable.
  run(source.slice(source.indexOf('function initInspectorResize('), source.indexOf("['request-view','response-headers','response-body'].forEach(id => initInspectorResize")));
  const initResize = run('initInspectorResize');
  function resizeFixture(id) {
    const field = {id, style:{height:''}, textContent:'-', getBoundingClientRect(){return {height:parseFloat(this.style.height)||120};}};
    const handlers={}, attrs={}, classes=new Set();
    const handle = {focus(){}, setPointerCapture(id){this.capture=id;},
      classList:{add:c=>classes.add(c),remove:c=>classes.delete(c)},
      addEventListener:(type,fn)=>handlers[type]=fn, setAttribute:(k,v)=>attrs[k]=v};
    initResize(field,handle);
    return {field,handle,attrs,classes,fire:(type,props={})=>handlers[type]({type,button:0,pointerId:1,clientY:100,preventDefault(){},...props})};
  }
  const requestResize=resizeFixture('request-view'), headerResize=resizeFixture('response-headers'), bodyResize=resizeFixture('response-body');
  requestResize.fire('pointerdown');requestResize.fire('pointermove',{clientY:180});
  assert.equal(requestResize.field.style.height,'200px');assert.equal(requestResize.handle.capture,1);assert(requestResize.classes.has('is-dragging'));assertions++;
  assert.equal(headerResize.field.style.height,'');assert.equal(bodyResize.field.style.height,'');assertions++;
  requestResize.fire('pointermove',{clientY:300,pointerId:2});assert.equal(requestResize.field.style.height,'200px');assertions++;
  requestResize.fire('pointerup',{clientY:-1000});assert.equal(requestResize.field.style.height,'42px');assert(!requestResize.classes.has('is-dragging'));assertions++;
  headerResize.fire('pointerdown');headerResize.fire('pointermove',{clientY:5000});assert.equal(headerResize.field.style.height,'2400px');headerResize.fire('pointercancel');assert(!headerResize.classes.has('is-dragging'));assertions++;
  bodyResize.fire('keydown',{key:'ArrowDown'});assert.equal(bodyResize.field.style.height,'136px');assert.equal(bodyResize.attrs['aria-valuenow'],'136');assertions++;
  headerResize.fire('dblclick');assert.equal(headerResize.field.style.height,'');assert.equal(headerResize.attrs['aria-valuenow'],'120');assertions++;
  bodyResize.fire('pointerdown',{button:2});bodyResize.fire('pointermove',{clientY:900});assert.equal(bodyResize.field.style.height,'136px');assertions++;
  // Exercise collapsible sidebar toggle and persistence.
  run(source.slice(source.indexOf('function initSidebarToggle('), source.lastIndexOf('initSidebarToggle(document.documentElement')));
  const initSidebar = run('initSidebarToggle');
  const sbStore = new Map();
  const sbStorage = {getItem:k=>sbStore.get(k), setItem:(k,v)=>sbStore.set(k,v)};
  const root = {dataset:{}}, details = {open:false}, sbHandlers = {}, sbAttrs = {};
  const toggle = {setAttribute(k,v){sbAttrs[k]=v;}, addEventListener(t,fn){sbHandlers[t]=fn;}};
  initSidebar(root, toggle, details, sbStorage);
  assert.equal(root.dataset.sidebar, 'expanded'); assert.equal(sbAttrs['aria-expanded'], 'true'); assertions++;
  sbHandlers.click();
  assert.equal(root.dataset.sidebar, 'collapsed'); assert.equal(sbAttrs['aria-expanded'], 'false');
  assert.equal(details.open, true); assert.equal(sbStore.get('http-sidebar-collapsed'), '1'); assertions++;
  sbHandlers.click();
  assert.equal(root.dataset.sidebar, 'expanded'); assert.equal(sbStore.get('http-sidebar-collapsed'), '0'); assertions++;
  // Exercise inspector hide/show toggle and persistence.
  run(source.slice(source.indexOf('function initInspectorToggle('), source.lastIndexOf('initInspectorToggle(document.documentElement')));
  const initInspector = run('initInspectorToggle');
  const inspStore = new Map();
  const inspStorage = {getItem:k=>inspStore.get(k), setItem:(k,v)=>inspStore.set(k,v)};
  const inspRoot = {dataset:{}}, inspHandlers = {}, inspAttrs = {}, inspSpan = {textContent:''};
  const inspToggle = {querySelector:()=>inspSpan, setAttribute(k,v){inspAttrs[k]=v;}, addEventListener(t,fn){inspHandlers[t]=fn;}};
  initInspector(inspRoot, inspToggle, inspStorage);
  assert.equal(inspRoot.dataset.inspector, 'visible'); assert.equal(inspAttrs['aria-pressed'], 'false'); assertions++;
  inspHandlers.click();
  assert.equal(inspRoot.dataset.inspector, 'hidden'); assert.equal(inspAttrs['aria-pressed'], 'true');
  assert.equal(inspStore.get('http-inspector-hidden'), '1'); assertions++;
  inspHandlers.click();
  assert.equal(inspRoot.dataset.inspector, 'visible'); assert.equal(inspStore.get('http-inspector-hidden'), '0'); assertions++;
  // Prefer header is accepted by client-side header validator.
  assert.equal(run('validateHeaders({"Prefer":"return=minimal"}).Prefer'), 'return=minimal'); assertions++;
  // Raw HTTP wire-format toggle formats Request and Response headers with HTTP/1.1 start-lines.
  status = 200; body = '{"items":[]}'; type = 'application/json';
  await send('/api/research/items/');
  el('raw-http-toggle').checked = true;
  run('renderRequestView(); renderResponseBody();');
  assert(el('request-view').textContent.includes('HTTP/1.1'));
  assert(el('response-headers').textContent.startsWith('HTTP/1.1 200 OK'));
  el('raw-http-toggle').checked = false;
  run('renderRequestView(); renderResponseBody();'); assertions++;
  // Floating resizable HTTP Inspector window: toggle open/close, maximize and corner drag resize.
  run(source.slice(source.indexOf('function initFloatingInspector('), source.lastIndexOf('initFloatingInspector(')));
  const initFloating = run('initFloatingInspector');
  const winStore = new Map(), winProps = new Map(), winClasses = new Set();
  const winStorage = {getItem:k=>winStore.get(k), setItem:(k,v)=>winStore.set(k,v)};
  const winHost = {hidden:true, dataset:{}, style:{setProperty:(k,v)=>winProps.set(k,v)},
    classList:{add:c=>winClasses.add(c), remove:c=>winClasses.delete(c)},
    getBoundingClientRect:()=>({width:parseFloat(winProps.get('--insp-w'))||560, height:parseFloat(winProps.get('--insp-h'))||600}),
    handlers:{}, addEventListener(t,fn){this.handlers[t]=fn;}};
  const mkBtn = () => ({attrs:{}, handlers:{}, setAttribute(k,v){this.attrs[k]=v;}, addEventListener(t,fn){this.handlers[t]=fn;}, cloneNode(){return mkBtn();}, replaceWith(){}});
  const fabBtn = mkBtn(), closeBtn = mkBtn(), maxBtn = mkBtn(), nwHandle = mkBtn();
  initFloating(winHost, fabBtn, null, closeBtn, maxBtn, {nw: nwHandle}, winStorage);
  assert.equal(winHost.hidden, true); assert.equal(fabBtn.attrs['aria-expanded'], 'false'); assertions++;
  fabBtn.handlers.click();
  assert.equal(winHost.hidden, false); assert.equal(winStore.get('http-inspector-open'), '1'); assertions++;
  maxBtn.handlers.click();
  assert.equal(winHost.dataset.maximized, 'true'); assertions++;
  nwHandle.handlers.pointerdown({button:0, pointerId:1, clientX:500, clientY:500, preventDefault(){}});
  nwHandle.handlers.pointermove({pointerId:1, clientX:420, clientY:450});
  nwHandle.handlers.pointerup({type:'pointerup', pointerId:1, clientX:420, clientY:450});
  assert.equal(winProps.get('--insp-w'), '640px'); assert.equal(winProps.get('--insp-h'), '650px');
  assert.equal(winStore.get('http-inspector-w'), '640'); assertions++;
  closeBtn.handlers.click();
  assert.equal(winHost.hidden, true); assert.equal(winStore.get('http-inspector-open'), '0'); assertions++;
  // Exercise active state switching between experiment buttons and anchor links (#usage / #journal).
  const navItems = [
    {tagName:'BUTTON', selector:'button[data-page="tn04"]', active:true, attrs:{}, matches(s){return s===this.selector;}, classList:{toggle(c,v){if(c==='active')navItems[0].active=v;}}, setAttribute(k,v){this.attrs[k]=v;}, removeAttribute(k){delete this.attrs[k];}},
    {tagName:'A', selector:'a[href="#usage"]', active:false, attrs:{}, matches(s){return s===this.selector;}, classList:{toggle(c,v){if(c==='active')navItems[1].active=v;}}, setAttribute(k,v){this.attrs[k]=v;}, removeAttribute(k){delete this.attrs[k];}},
  ];
  const prevQsa = context.document.querySelectorAll;
  context.document.querySelectorAll = sel => sel.includes('aside nav') ? navItems : [];
  run('setActiveNav(\'a[href="#usage"]\')');
  assert.equal(navItems[0].active, false); assert.equal(navItems[1].active, true);
  assert.equal(navItems[1].attrs['aria-current'], 'location'); assert.equal(navItems[0].attrs['aria-current'], undefined); assertions++;
  run('showPage("tn04")');
  assert.equal(navItems[0].active, true); assert.equal(navItems[1].active, false);
  assert.equal(navItems[0].attrs['aria-current'], 'page'); assertions++;
  context.document.querySelectorAll = prevQsa;
  console.log(`PASS: ${assertions} frontend scenarios (requests, raw response, resize formatting, precision, workspace splitter, sidebar and active nav).`);
})().catch(error => {console.error(error); process.exitCode = 1;});

