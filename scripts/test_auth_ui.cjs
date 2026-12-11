const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const source = fs.readFileSync('static/js/app.js', 'utf8');
const storage = new Map();
let refreshes = 0;
let exchanges = 0;
let version = 1;
let failRefresh = false;
let user = {id: 1, username: 'verified', is_staff: false, is_superuser: false};
function response(status, data) {
  return {status, ok: status === 200, statusText: '', headers: {forEach() {}},
    json: async () => data, text: async () => JSON.stringify(data)};
}
let requests = [];
async function fetchMock(path, options = {}) {
  requests.push({path, ...options});
  if (path === '/api/browser-session/') {
    if (options.method === 'POST') {
      exchanges++;
      const body = JSON.parse(options.body);
      assert.equal(body.version, version);
      assert.equal(body.password, 'fixture-password');
      assert.equal(options.headers.Authorization, undefined);
      version++;
    }
    if (options.method === 'DELETE') {
      if (JSON.parse(options.body).version !== version) return response(409, {});
      user = null; version++;
    }
    return response(200, {user, version, next: '/profile/'});
  }
  if (path === '/api/token/refresh/') { refreshes++; return response(401, {}); }
  if (options.credentials === 'omit') return response(options.headers.Authorization === 'Bearer fresh' ? 200 : 401, {});
  return response(user ? 200 : 401, user);
}
function tab() {
  const listeners = {};
  const nodes = new Map();
  function node() { return {classList: {add() {}, remove() {}, toggle() {}}, before() {}, appendChild() {}, setAttribute() {}, addEventListener() {}, textContent: '', firstChild: null}; }
  ['nav-session-dot', 'nav-session-label', 'nav-logout-btn', 'nav-avatar', 'home-session-banner'].forEach(key => nodes.set(key, node()));
  const nav = ['guest', 'user', 'staff', 'super'].map(kind => ({dataset: {authNav: kind}, hidden: true}));
  const document = {cookie: 'csrftoken=test', getElementById: id => nodes.get(id),
    createElement: node, querySelectorAll: selector => selector === '[data-auth-nav]' ? nav : [],
    addEventListener: (name, callback) => { listeners[name] = callback; },
    documentElement: {setAttribute() {}}};
  const window = {document, localStorage: {getItem: k => storage.get(k) || null,
    setItem: (k,v) => storage.set(k,v), removeItem: k => storage.delete(k)},
    location: {pathname: '/', origin: 'http://localhost', replace(path) {this.redirect = path;}},
    performance: {now: () => 0}, navigator: {}, addEventListener: (name, callback) => {listeners[name] = callback;},
    setInterval() {}};
  vm.runInNewContext(source, {window, document, fetch: fetchMock, URL, console});
  listeners.DOMContentLoaded();
  return {window, app: window.HttpLab, nav, listeners, nodes};
}
(async () => {
  const a = tab();
  storage.set('http_lab_user_cache', JSON.stringify({username: 'spoof', is_staff: true}));
  assert.equal(a.app.getCachedUser(), null);
  a.app.renderSessionPill();
  assert(a.nav.every(n => n.hidden), 'conditional links stay hidden until verified');
  a.app.setTokens('fresh', 'experimental-refresh');
  await a.app.apiRequest('/api/update-profile/');
  assert.equal(requests.at(-1).headers.Authorization, undefined);
  assert.equal(requests.at(-1).credentials, 'same-origin');
  await a.app.apiRequest('/api/update-profile/', {method:'PATCH', body:{fullname:'safe'}});
  assert.equal(requests.at(-1).headers['X-CSRFToken'], 'test');
  assert.equal(storage.get('http_lab_access_token'), undefined);
  assert.equal(storage.get('http_lab_refresh_token'), undefined);
  await a.app.verifySession();
  assert.equal(a.app.getCachedUser().username, 'verified');
  assert.match(a.nodes.get('home-session-banner').textContent, /verified \(User\)/);
  assert.doesNotMatch(a.nodes.get('home-session-banner').textContent, /Khách/);
  assert.deepEqual(a.nav.map(n => n.hidden), [true, false, true, true]);
  user = {id:1, username:'owner', is_owner:true, is_staff:true, is_superuser:true};
  await a.app.verifySession();
  assert.deepEqual(a.nav.map(n => n.hidden), [true, false, false, false]);
  assert.match(a.nodes.get('home-session-banner').textContent, /owner \(System Owner\)/);
  const b = tab();
  await b.app.verifySession();
  assert.equal(b.app.getCachedUser().is_owner, true);
  assert.equal(exchanges, 0);
  assert.equal(b.app.getTokens().access, '', 'new port/tab needs no web JWT');
  const before = version;
  await b.app.apiRequest('/api/update-profile/', {auth:false, testing:true});
  assert.equal(requests.at(-1).credentials, 'omit');
  assert.equal(requests.at(-1).headers.Authorization, undefined);
  await b.app.apiRequest('/api/update-profile/', {testing:true, customToken:'invalid.jwt'});
  assert.equal(requests.at(-1).credentials, 'omit');
  assert.equal(version, before, 'test failures never revoke web identity');
  assert.equal(refreshes, 0, 'test failures never refresh automatically');
  user = null; version++;
  await b.app.verifySession();
  assert.equal(b.app.getCachedUser(), null);
  assert.deepEqual(b.nav.map(n => n.hidden), [false,true,true,true]);
  user = {id:2,username:'next',is_staff:true,is_superuser:true};
  await b.app.establishBrowserSession('next', 'fixture-password');
  assert.equal(exchanges, 1);
  assert.equal(b.window.location.redirect, '/profile/');
  user = {id: 3, username: 'admin-tab', is_active: true, is_staff: true, is_superuser: true};
  const adminListeners = {};
  const adminWindow = {location: {replace(path) {this.redirect = path;}},
    addEventListener: (name, callback) => {adminListeners[name] = callback;}, setInterval() {}};
  vm.runInNewContext(fs.readFileSync('static/js/admin-session.js', 'utf8'), {
    document: {currentScript: {dataset: {browserVersion: String(version), userId: '3'}}},
    window: adminWindow, fetch: fetchMock, localStorage: b.window.localStorage,
  });
  await new Promise(resolve => setTimeout(resolve, 0));
  assert.equal(adminWindow.location.redirect, undefined);
  user = null; version++;
  await adminListeners.focus();
  assert.equal(adminWindow.location.redirect, '/login/?next=%2Fadmin%2F',
    'open admin tab follows server logout on focus');
  user = {id: 3, username: 'admin-tab', is_active: true, is_staff: true, is_superuser: true};
  const adminSwitchListeners = {};
  const adminSwitchWindow = {location: {replace(path) {this.redirect = path;}},
    addEventListener: (name, callback) => {adminSwitchListeners[name] = callback;}, setInterval() {}};
  vm.runInNewContext(fs.readFileSync('static/js/admin-session.js', 'utf8'), {
    document: {currentScript: {dataset: {browserVersion: String(version), userId: '3'}}},
    window: adminSwitchWindow, fetch: fetchMock, localStorage: b.window.localStorage,
  });
  await new Promise(resolve => setTimeout(resolve, 0));
  assert.equal(adminSwitchWindow.location.redirect, undefined);
  user = {id: 4, username: 'regular-user', is_active: true, is_staff: false, is_superuser: false}; version++;
  await adminSwitchListeners.focus();
  assert.equal(adminSwitchWindow.location.redirect, '/profile/',
    'open admin tab redirects to /profile/ when switched to non-superuser');
  const redacted = b.app.redactForDisplay({access:'synthetic-access',refresh:'synthetic-refresh', password:'synthetic-password',
    nested:{'Set-Cookie':'synthetic-cookie',name:'demo'}, items:[{token:'synthetic-token'}]});
  assert.equal(redacted.access,'[đã che]');
  assert.equal(redacted.refresh,'[đã che]');
  assert.equal(redacted.password,'[đã che]');
  assert.equal(redacted.nested['Set-Cookie'],'[đã che]');
  assert.equal(redacted.nested.name,'demo');
  assert.equal(redacted.items[0].token,'[đã che]');
  console.log('PASS: cookie web auth, CSRF, memory-only test JWT, credentials omitted in Inspector, no automatic refresh/revoke, server polling, admin logout/switch');
})().catch(error => {console.error(error); process.exitCode = 1;});
