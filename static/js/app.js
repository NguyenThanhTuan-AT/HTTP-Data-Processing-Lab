(function (global) {
  'use strict';

  const STORAGE_KEYS = {
    access: 'http_lab_access_token',
    refresh: 'http_lab_refresh_token',
    user: 'http_lab_user_cache',
    theme: 'http_lab_theme',
  };

  function getThemePreference() {
    const saved = global.localStorage.getItem(STORAGE_KEYS.theme);
    return (saved === 'light' || saved === 'dark' || saved === 'system') ? saved : 'system';
  }

  function resolveTheme(mode) {
    if (mode === 'light' || mode === 'dark') return mode;
    const prefersDark = global.matchMedia && global.matchMedia('(prefers-color-scheme: dark)').matches;
    return prefersDark ? 'dark' : 'light';
  }

  function applyTheme(mode) {
    const safeMode = (mode === 'light' || mode === 'dark' || mode === 'system') ? mode : 'system';
    global.localStorage.setItem(STORAGE_KEYS.theme, safeMode);
    const resolved = resolveTheme(safeMode);
    document.documentElement.setAttribute('data-theme', resolved);
    document.querySelectorAll('.theme-btn').forEach(function (btn) {
      const active = btn.getAttribute('data-theme-choice') === safeMode;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
  }

  // Experimental JWTs live only in this page's memory, never in web storage.
  let testTokens = {access: '', refresh: ''};
  function getTokens() { return Object.assign({}, testTokens); }
  function setTokens(access, refresh) { testTokens = {access: access || '', refresh: refresh || ''}; }
  ['http_lab_access_token', 'http_lab_refresh_token', 'http_lab_user_cache'].forEach(k => global.localStorage.removeItem(k));

  let verifiedUser = null;
  let authResolved = false;
  let verifyFlight = null;
  let browserVersion = null;
  let authEpoch = 0;
  const channel = global.BroadcastChannel ? new BroadcastChannel('http-lab-auth') : null;
  function getCachedUser() { return verifiedUser; }
  function setCachedUser(user) { verifySession(); }
  function csrf() {
    const entry = document.cookie.split('; ').find(x => x.startsWith('csrftoken='));
    return entry ? decodeURIComponent(entry.split('=')[1]) : '';
  }
  async function bridge(method, version) {
    return fetch('/api/browser-session/', {
      method: method, headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf()},
      body: JSON.stringify({version: version,
        next: new URL(global.location.href || global.location.origin).searchParams.get('next')})
    });
  }
  function clearSession() {
    const changed = !!(verifiedUser || getTokens().access || getTokens().refresh);
    authEpoch++;
    verifiedUser = null; authResolved = true;
    Object.keys(STORAGE_KEYS).filter(k => k !== 'theme').forEach(k => global.localStorage.removeItem(STORAGE_KEYS[k]));
    renderSessionPill();
    if (channel && changed) channel.postMessage('changed');
  }
  async function logout() {
    // Revocation compares the last observed version to protect newer logins.
    try {
      const response = await bridge('DELETE', browserVersion);
      if (!response.ok) throw new Error('Không thể đăng xuất. Vui lòng thử lại.');
      clearSession();
      global.location.assign('/login/');
    } catch (error) { global.alert(error.message); }
  }
  function redirectForUser(user) {
    const path = global.location.pathname;
    if (!user && ['/profile/', '/inspector/', '/users/', '/dashboard/', '/security-lab/'].includes(path)) {
      global.location.replace('/login/');
    } else if (user && !user.is_staff && ['/users/', '/dashboard/', '/security-lab/'].includes(path)) {
      global.location.replace('/profile/');
    }
  }
  async function verifySession() {
    if (verifyFlight) return verifyFlight;
    verifyFlight = (async function () {
      const epoch = authEpoch;
      verifiedUser = null; authResolved = false; renderSessionPill();
      try {
        const authorityResponse = await fetch('/api/browser-session/', {cache: 'no-store'});
        if (!authorityResponse.ok) return;
        const authority = await authorityResponse.json();
        if (epoch !== authEpoch) return;
        browserVersion = authority.version;
        if (!authority.user) {
          clearSession(); redirectForUser(null); return;
        }
        verifiedUser = authority.user;
        authResolved = true;
        renderSessionPill();
        redirectForUser(verifiedUser);
        if (['/login/', '/register/'].includes(global.location.pathname)) global.location.replace('/profile/');
      } catch (_) { verifiedUser = null; renderSessionPill(); }
    })().finally(() => { verifyFlight = null; });
    return verifyFlight;
  }

  async function establishBrowserSession(username, password) {
    authEpoch++;
    const initial = await fetch('/api/browser-session/', {cache: 'no-store'});
    if (!initial.ok) throw new Error('Không thể kiểm tra phiên.');
    const state = await initial.json();
    const response = await fetch('/api/browser-session/', {
      method: 'POST', credentials: 'same-origin',
      headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf()},
      body: JSON.stringify({username, password, version: state.version,
        next: new URL(global.location.href || global.location.origin).searchParams.get('next')})
    });
    const linked = await response.json();
    if (!response.ok) throw new Error(linked.detail || 'Không thể đăng nhập.');
    authEpoch++;
    browserVersion = linked.version;
    verifiedUser = linked.user; authResolved = true; renderSessionPill();
    if (channel) channel.postMessage('changed');
    global.location.replace(linked.next);
  }

  function clearNode(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function createEl(tag, options) {
    const opts = options || {};
    const el = document.createElement(tag);
    if (opts.className) el.className = opts.className;
    if (opts.text !== undefined && opts.text !== null) el.textContent = String(opts.text);
    if (opts.attrs) {
      Object.keys(opts.attrs).forEach(function (key) {
        el.setAttribute(key, String(opts.attrs[key]));
      });
    }
    return el;
  }

  function isSafeHttpUrl(value) {
    if (!value || typeof value !== 'string') return false;
    try {
      const parsed = new URL(value, global.location.origin);
      return parsed.protocol === 'http:' || parsed.protocol === 'https:';
    } catch (_) {
      return false;
    }
  }

  function showAlert(container, type, message) {
    if (!container) return;
    clearNode(container);
    if (!message) {
      container.className = 'hidden';
      return;
    }
    container.className = 'alert alert-' + type;
    container.textContent = String(message);
  }

  function formatApiError(status, data) {
    if (status === 0) {
      return 'Không thể kết nối tới máy chủ cục bộ.';
    }
    if (!data || typeof data !== 'object') {
      return 'Máy chủ trả về mã lỗi HTTP ' + status + '.';
    }
    if (typeof data.detail === 'string') {
      return 'HTTP ' + status + ': ' + data.detail;
    }
    const lines = ['HTTP ' + status + ': Dữ liệu chưa hợp lệ'];
    Object.keys(data).forEach(function (field) {
      const value = data[field];
      const msg = Array.isArray(value) ? value.join(', ') : String(value);
      lines.push('- ' + field + ': ' + msg);
    });
    return lines.join('\n');
  }

  function getMethodBadgeClass(method) {
    const upper = String(method || '').toUpperCase();
    if (upper === 'GET') return 'badge badge-get';
    if (upper === 'POST') return 'badge badge-post';
    if (upper === 'PUT') return 'badge badge-put';
    if (upper === 'PATCH') return 'badge badge-patch';
    if (upper === 'DELETE') return 'badge badge-delete';
    return 'badge badge-neutral';
  }

  function getStatusBadgeClass(status) {
    const code = Number(status);
    if (code >= 200 && code < 300) return 'badge badge-2xx';
    if (code >= 300 && code < 400) return 'badge badge-3xx';
    if (code >= 400 && code < 500) return 'badge badge-4xx';
    if (code >= 500) return 'badge badge-5xx';
    return 'badge badge-neutral';
  }

  function redactForDisplay(value) {
    if (Array.isArray(value)) return value.map(redactForDisplay);
    if (value && typeof value === 'object') {
      const clean = {};
      Object.keys(value).forEach(key => {
        clean[key] = /password|token|authorization|cookie|secret|^access$|^refresh$|session/i.test(key)
          ? '[đã che]' : redactForDisplay(value[key]);
      });
      return clean;
    }
    return value;
  }

  function maskHeadersForDisplay(headers) {
    const masked = {};
    Object.keys(headers || {}).forEach(function (key) {
      if (/authorization|cookie|token|secret/i.test(key)) {
        masked[key] = 'Bearer ******** (đã che)';
      } else {
        masked[key] = headers[key];
      }
    });
    return masked;
  }

  async function tryRefreshAccessToken() {
    const tokens = getTokens();
    if (!tokens.refresh) return false;
    const response = await fetch('/api/token/refresh/', {method: 'POST', credentials: 'omit',
      headers: {'Content-Type': 'application/json'}, body: JSON.stringify({refresh: tokens.refresh})});
    if (!response.ok) return false;
    const payload = await response.json();
    setTokens(payload.access, payload.refresh || tokens.refresh);
    return true;
  }

  async function apiRequest(path, options) {
    const opts = options || {};
    const method = (opts.method || 'GET').toUpperCase();
    const useAuth = opts.auth !== false;
    const headers = Object.assign({ Accept: 'application/json' }, opts.headers || {});

    if (opts.rawBody !== undefined) {
      if (!headers['Content-Type']) headers['Content-Type'] = 'application/json';
    } else if (opts.body !== undefined) {
      headers['Content-Type'] = 'application/json';
    }

    const testing = opts.testing === true || !useAuth || opts.customToken !== undefined;
    if (testing && useAuth) {
      const token = opts.customToken !== undefined ? opts.customToken : getTokens().access;
      if (token) headers.Authorization = 'Bearer ' + token;
    } else if (!testing && !['GET', 'HEAD', 'OPTIONS'].includes(method)) {
      // Initialize CSRF cookie even when a protected page is the first open tab.
      if (!csrf()) await fetch('/api/browser-session/', {cache: 'no-store'});
      headers['X-CSRFToken'] = csrf();
    }
    const fetchOptions = {method, headers, credentials: testing ? 'omit' : 'same-origin'};
    if (method !== 'GET' && method !== 'HEAD') {
      if (opts.rawBody !== undefined) {
        fetchOptions.body = opts.rawBody;
      } else if (opts.body !== undefined) {
        fetchOptions.body = JSON.stringify(opts.body);
      }
    }

    const started = global.performance.now();
    let response = await fetch(path, fetchOptions);
    let durationMs = Math.max(0, global.performance.now() - started);

    const rawText = await response.text();
    let parsedJson = null;
    if (rawText) {
      try {
        parsedJson = JSON.parse(rawText);
      } catch (_) {
        parsedJson = null;
      }
    }

    const responseHeaders = {};
    response.headers.forEach(function (value, key) {
      responseHeaders[key] = value;
    });

    return {
      ok: response.ok,
      status: response.status,
      statusText: response.statusText,
      durationMs: Number(durationMs.toFixed(2)),
      requestHeadersMasked: maskHeadersForDisplay(headers),
      requestBodyText: fetchOptions.body || '',
      responseHeaders: responseHeaders,
      rawText: rawText,
      data: parsedJson,
    };
  }

  function decodeJwtExpiry(token) {
    if (!token || typeof token !== 'string') return null;
    const parts = token.split('.');
    if (parts.length !== 3) return null;
    try {
      const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/');
      const jsonStr = decodeURIComponent(
        atob(base64)
          .split('')
          .map(function (c) {
            return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
          })
          .join('')
      );
      const payload = JSON.parse(jsonStr);
      return typeof payload.exp === 'number' ? new Date(payload.exp * 1000) : null;
    } catch (_) {
      return null;
    }
  }

  function renderSessionPill() {
    const dot = document.getElementById('nav-session-dot');
    const label = document.getElementById('nav-session-label');
    const logoutBtn = document.getElementById('nav-logout-btn');
    if (!dot || !label || !logoutBtn) return;

    const user = verifiedUser;
    document.querySelectorAll('[data-auth-nav]').forEach(function (node) {
      const kind = node.dataset.authNav;
      node.hidden = !authResolved || (kind === 'guest' ? !!user : kind === 'staff' ? !(user && user.is_staff) :
        kind === 'super' ? !(user && user.is_staff && user.is_superuser) : !user);
    });
    const banner = document.getElementById('home-session-banner');
    if (banner) {
      const role = user && (user.is_owner ? 'System Owner' : user.is_superuser ? 'Super Admin' : user.is_staff ? 'Admin' : 'User');
      showAlert(banner, user ? 'success' : 'info', !authResolved ? 'Đang kiểm tra phiên làm việc…' : user
        ? 'Phiên trình duyệt: ' + user.username + ' (' + role + '). Mở Playground để thực hành với dữ liệu riêng.'
        : 'Chế độ Khách — xem hướng dẫn cơ bản hoặc đăng nhập để thực hành. JWT Inspector là luồng thử riêng.');
    }
    dot.classList.toggle('online', !!user);
    label.textContent = user ? user.username + ' [' + (user.is_owner ? 'System Owner' : user.is_staff && user.is_superuser ? 'Super Admin' : user.is_staff ? 'Admin' : 'User') + ']' : 'Chưa đăng nhập';
    logoutBtn.classList.toggle('hidden', !user);
    let avatar = document.getElementById('nav-avatar');
    if (!avatar) { avatar = createEl('span', {attrs: {id: 'nav-avatar'}}); label.before(avatar); }
    clearNode(avatar);
    if (user) {
      const fallback = () => { clearNode(avatar); avatar.textContent = (user.username || '?').charAt(0).toUpperCase(); };
      fallback();
      if (isSafeHttpUrl(user.avatar)) {
        const img = createEl('img', {attrs: {src: user.avatar, alt: '', width: '28', height: '28', referrerpolicy: 'no-referrer'}});
        img.onerror = fallback; clearNode(avatar); avatar.appendChild(img);
      }
    }
  }

  function initShell() {
    applyTheme(getThemePreference());
    document.querySelectorAll('.theme-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        applyTheme(btn.getAttribute('data-theme-choice'));
      });
    });
    if (global.matchMedia) {
      const media = global.matchMedia('(prefers-color-scheme: dark)');
      const onSystemChange = function () {
        if (getThemePreference() === 'system') {
          applyTheme('system');
        }
      };
      if (typeof media.addEventListener === 'function') {
        media.addEventListener('change', onSystemChange);
      }
    }

    verifySession();
    global.addEventListener('storage', function (event) {
      if ([STORAGE_KEYS.access, STORAGE_KEYS.refresh].includes(event.key)) verifySession();
    });
    if (channel) channel.onmessage = () => verifySession();
    global.addEventListener('focus', () => verifySession());
    global.setInterval(() => verifySession(), 10000);
    global.addEventListener('pageshow', () => verifySession());
    const logoutBtn = document.getElementById('nav-logout-btn');
    if (logoutBtn) {
      logoutBtn.addEventListener('click', logout);
    }
  }

  document.addEventListener('DOMContentLoaded', initShell);

  global.HttpLab = {
    getThemePreference: getThemePreference,
    applyTheme: applyTheme,
    getTokens: getTokens,
    setTokens: setTokens,
    getCachedUser: getCachedUser,
    setCachedUser: setCachedUser,
    clearSession: clearSession,
    clearNode: clearNode,
    createEl: createEl,
    isSafeHttpUrl: isSafeHttpUrl,
    showAlert: showAlert,
    formatApiError: formatApiError,
    getMethodBadgeClass: getMethodBadgeClass,
    getStatusBadgeClass: getStatusBadgeClass,
    tryRefreshAccessToken: tryRefreshAccessToken,
    apiRequest: apiRequest,
    decodeJwtExpiry: decodeJwtExpiry,
    renderSessionPill: renderSessionPill,
    verifySession: verifySession,
    redactForDisplay: redactForDisplay,
    establishBrowserSession: establishBrowserSession,
    logout: logout,
  };
})(window);
