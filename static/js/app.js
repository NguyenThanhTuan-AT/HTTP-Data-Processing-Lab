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

  function getCachedUser() {
    const raw = global.localStorage.getItem(STORAGE_KEYS.user);
    if (!raw) return null;
    try {
      return JSON.parse(raw);
    } catch (_) {
      return null;
    }
  }

  function setCachedUser(user) {
    if (user && typeof user === 'object') {
      global.localStorage.setItem(STORAGE_KEYS.user, JSON.stringify(user));
    } else {
      global.localStorage.removeItem(STORAGE_KEYS.user);
    }
    renderSessionPill();
  }

  function clearSession() {
    global.localStorage.removeItem(STORAGE_KEYS.access);
    global.localStorage.removeItem(STORAGE_KEYS.refresh);
    global.localStorage.removeItem(STORAGE_KEYS.user);
    renderSessionPill();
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
    const tokens = getTokens();
    if (!tokens.refresh) return false;
    try {
      const response = await fetch('/api/token/refresh/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({ refresh: tokens.refresh }),
      });
      if (!response.ok) return false;
      const payload = await response.json();
      if (payload && payload.access) {
        setTokens(payload.access, tokens.refresh);
        return true;
      }
      return false;
    } catch (_) {
      return false;
    }
  }

  async function apiRequest(path, options) {
    const opts = options || {};
    const method = (opts.method || 'GET').toUpperCase();
    const useAuth = opts.auth !== false;
    const autoRefresh = opts.autoRefresh !== false;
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

    if (response.status === 401 && useAuth && autoRefresh && opts.customToken === undefined) {
      const refreshed = await tryRefreshAccessToken();
      if (refreshed) {
        headers.Authorization = 'Bearer ' + getTokens().access;
        const retryStarted = global.performance.now();
        response = await fetch(path, fetchOptions);
        durationMs = Math.max(0, global.performance.now() - retryStarted);
      }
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

    const tokens = getTokens();
    const user = getCachedUser();
    if (tokens.access) {
      dot.classList.add('online');
      if (user && user.username) {
        const roleTag = user.is_staff ? ' [Admin]' : ' [User]';
        label.textContent = user.username + roleTag;
      } else {
        label.textContent = 'Đã có JWT';
      }
      logoutBtn.classList.remove('hidden');
    } else {
      dot.classList.remove('online');
      label.textContent = 'Chưa đăng nhập';
      logoutBtn.classList.add('hidden');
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

    renderSessionPill();
    const logoutBtn = document.getElementById('nav-logout-btn');
    if (logoutBtn) {
      logoutBtn.addEventListener('click', async function () {
        const tokens = getTokens();
        if (tokens.access && tokens.refresh) {
          try {
            await apiRequest('/api/logout/', {
              method: 'POST',
              autoRefresh: false,
              body: { refresh: tokens.refresh },
            });
          } catch (_) {
            // Proceed to clear local session even if server revoke fails.
          }
        }
        clearSession();
        if (typeof global.onHttpLabLogout === 'function') {
          global.onHttpLabLogout();
        }
      });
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
  };
})(window);
