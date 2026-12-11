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

  function getTokens() {
    return {
      access: global.localStorage.getItem(STORAGE_KEYS.access) || '',
      refresh: global.localStorage.getItem(STORAGE_KEYS.refresh) || '',
    };
  }

  function setTokens(access, refresh) {
    if (typeof access === 'string' && access) {
      global.localStorage.setItem(STORAGE_KEYS.access, access);
    }
    if (typeof refresh === 'string' && refresh) {
      global.localStorage.setItem(STORAGE_KEYS.refresh, refresh);
    }
    renderSessionPill();
  }

  let verifiedUser = null;
  let authResolved = false;
  let refreshFlight = null;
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
  async function bridge(method, refresh, version) {
    return fetch('/api/browser-session/', {
      method: method, headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf(),
        Authorization: 'Bearer ' + getTokens().access},
      body: JSON.stringify({refresh: refresh, version: version,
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
    // Cookie authenticates revocation even when the access JWT has expired.
    try {
      const response = await bridge('DELETE', undefined, browserVersion);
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
        const snapshot = getTokens();
        if (!snapshot.access && !snapshot.refresh) {
          verifiedUser = authority.user; authResolved = true; renderSessionPill(); return;
        }
        let response = await apiRequest('/api/update-profile/');
        if (epoch !== authEpoch) return;
        if (!response.ok) { if (response.status === 401) { clearSession(); redirectForUser(null); } return; }
        if (getTokens().refresh !== snapshot.refresh) return;
        if (String(response.data.id) !== String(authority.user.id)) {
          clearSession(); return;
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

  async function establishBrowserSession(access, refresh) {
    authEpoch++;
    const work = async function () {
      const initial = await fetch('/api/browser-session/', {cache: 'no-store'});
      if (!initial.ok) throw new Error('Không thể kiểm tra phiên.');
      const state = await initial.json();
      // Pass the explicit login pair; polling never establishes or changes identity.
      const response = await fetch('/api/browser-session/', {
        method: 'POST', headers: {'Content-Type': 'application/json',
          'X-CSRFToken': csrf(), Authorization: 'Bearer ' + access},
        body: JSON.stringify({refresh: refresh, version: state.version,
          next: new URL(global.location.href || global.location.origin).searchParams.get('next')})
      });
      if (!response.ok) throw new Error('Phiên đã thay đổi hoặc đăng nhập không hợp lệ. Vui lòng thử lại.');
      const linked = await response.json();
      authEpoch++;
      browserVersion = linked.version;
      setTokens(access, refresh);
      verifiedUser = linked.user; authResolved = true; renderSessionPill();
      if (channel) channel.postMessage('changed');
      global.location.replace(linked.next);
    };
    return global.navigator.locks ? global.navigator.locks.request('http-lab-login', work) : work();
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

  function maskHeadersForDisplay(headers) {
    const masked = {};
    Object.keys(headers || {}).forEach(function (key) {
      if (key.toLowerCase() === 'authorization') {
        masked[key] = 'Bearer ******** (đã che)';
      } else {
        masked[key] = headers[key];
      }
    });
    return masked;
  }

  async function tryRefreshAccessToken() {
    if (refreshFlight) return refreshFlight;
    const work = async function () {
      const tokens = getTokens();
      if (!tokens.refresh) return false;
      try {
        const response = await fetch('/api/token/refresh/', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({refresh: tokens.refresh})
        });
        if (!response.ok) return false;
        const payload = await response.json();
        if (getTokens().refresh !== tokens.refresh) return false;
        setTokens(payload.access, payload.refresh || tokens.refresh);
        return true;
      } catch (_) { return false; }
    };
    refreshFlight = (global.navigator.locks ? global.navigator.locks.request('http-lab-refresh', work) : work())
      .finally(() => { refreshFlight = null; });
    return refreshFlight;
  }

  async function apiRequest(path, options) {
    const opts = options || {};
    const method = (opts.method || 'GET').toUpperCase();
    const useAuth = opts.auth !== false;
    const autoRefresh = opts.autoRefresh !== false;
    const requestRefresh = getTokens().refresh;
    const headers = Object.assign({ Accept: 'application/json' }, opts.headers || {});

    if (opts.rawBody !== undefined) {
      if (!headers['Content-Type']) headers['Content-Type'] = 'application/json';
    } else if (opts.body !== undefined) {
      headers['Content-Type'] = 'application/json';
    }

    if (useAuth) {
      const token = opts.customToken !== undefined ? opts.customToken : getTokens().access;
      if (token) {
        headers.Authorization = 'Bearer ' + token;
      }
    }

    const fetchOptions = { method: method, headers: headers };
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

    if (response.status === 401 && useAuth && autoRefresh && opts.customToken === undefined && getTokens().refresh === requestRefresh) {
      const refreshed = await tryRefreshAccessToken();
      if (refreshed && getTokens().refresh === requestRefresh) {
        headers.Authorization = 'Bearer ' + getTokens().access;
        const retryStarted = global.performance.now();
        response = await fetch(path, fetchOptions);
        durationMs = Math.max(0, global.performance.now() - retryStarted);
      }
    }

    if (response.status === 401 && useAuth && autoRefresh && opts.customToken === undefined && getTokens().refresh === requestRefresh) {
      // A stale tab cannot revoke a newer authority: DELETE compares its version.
      await bridge('DELETE', undefined, browserVersion);
      if (getTokens().refresh === requestRefresh) clearSession();
    }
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
    dot.classList.toggle('online', !!user);
    label.textContent = user ? user.username + ' [' + (user.is_staff && user.is_superuser ? 'Super Admin' : user.is_staff ? 'Admin' : 'User') + ']' : 'Chưa đăng nhập';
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
    establishBrowserSession: establishBrowserSession,
    logout: logout,
  };
})(window);
