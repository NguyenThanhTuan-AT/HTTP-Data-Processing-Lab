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
async function fetchMock(path, options = {}) {
  if (path === '/api/browser-session/') {
    if (options.method === 'POST') {
      exchanges++;
      assert.equal(JSON.parse(options.body).version, version);
      version++;
    }
    if (options.method === 'DELETE') {
      if (JSON.parse(options.body).version !== version) return response(409, {});
      user = null; version++;
    }
    return response(200, {user, version, next: '/profile/'});
  }
  if (path === '/api/token/refresh/') {
    refreshes++;
    if (failRefresh) return response(401, {});
    await new Promise(resolve => setTimeout(resolve, 10));
    return response(200, {access: 'fresh'});
  }
  return options.headers.Authorization === 'Bearer fresh' ? response(200, user) : response(401, {});
}
function tab() {
  const listeners = {};
  const nodes = new Map();
  function node() { return {classList: {add() {}, remove() {}, toggle() {}}, before() {}, appendChild() {}, setAttribute() {}, addEventListener() {}, textContent: '', firstChild: null}; }
  ['nav-session-dot', 'nav-session-label', 'nav-logout-btn', 'nav-avatar'].forEach(key => nodes.set(key, node()));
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
  return {window, app: window.HttpLab, nav, listeners};
}
(async () => {
  const a = tab();
  storage.set('http_lab_user_cache', JSON.stringify({username: 'spoof', is_staff: true}));
  assert.equal(a.app.getCachedUser(), null);
  a.app.renderSessionPill();
  assert(a.nav.every(n => n.hidden), 'conditional links stay hidden until verified');
  a.app.setTokens('expired', 'refresh');
  await Promise.all(Array.from({length: 8}, () => a.app.apiRequest('/api/update-profile/')));
  assert.equal(refreshes, 1, 'concurrent requests share one refresh');
  await a.app.verifySession();
  assert.equal(a.app.getCachedUser().username, 'verified');
  assert.deepEqual(a.nav.map(n => n.hidden), [true, false, true, true]);
  user = {id: 1, username: 'verified', is_staff: true, is_superuser: true};
  await a.app.verifySession();
  assert.deepEqual(a.nav.map(n => n.hidden), [true, false, false, false]);
  const b = tab();
  await b.app.verifySession();
  assert.equal(b.app.getCachedUser().is_superuser, true);
  assert.equal(exchanges, 0, 'polling never re-establishes a JWT identity');
  user = null; version++; // Server-side admin logout, with stale JWTs still stored.
  b.listeners.storage({key: 'http_lab_refresh_token'});
  await b.app.verifySession();
  assert.equal(b.app.getCachedUser(), null);
  assert.deepEqual(b.nav.map(n => n.hidden), [false, true, true, true]);
  user = {id: 2, username: 'new-owner', is_staff: true, is_superuser: true};
  await b.app.establishBrowserSession('fresh', 'new-refresh');
  assert.equal(exchanges, 1, 'only explicit login exchanges credentials');
  assert.equal(b.window.location.redirect, '/profile/');
  await b.app.verifySession();
  b.app.setTokens('expired', 'new-refresh');
  failRefresh = true;
  await b.app.apiRequest('/api/update-profile/');
  assert.equal(user, null, 'unrefreshable access token revokes server browser identity');
  assert.equal(b.app.getTokens().refresh, '');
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
  console.log('PASS: untrusted cache, refresh concurrency, server authority, admin logout across tabs, explicit exchange, refresh failure revocation');
})().catch(error => {console.error(error); process.exitCode = 1;});
