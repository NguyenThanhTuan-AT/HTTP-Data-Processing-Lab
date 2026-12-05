(function () {
  'use strict';
  const script = document.currentScript;
  const version = Number(script.dataset.browserVersion);
  const userId = script.dataset.userId;
  const channel = window.BroadcastChannel ? new BroadcastChannel('http-lab-auth') : null;
  let checking = false;
  let leaving = false;
  async function check() {
    if (checking || leaving) return;
    checking = true;
    try {
      const response = await fetch('/api/browser-session/', {cache: 'no-store'});
      if (!response.ok) return;
      const state = await response.json();
      if (state.version !== version || !state.user || String(state.user.id) !== userId ||
          !state.user.is_active || !state.user.is_staff || !state.user.is_superuser) {
        leaving = true;
        if (!state.user) {
          ['http_lab_access_token', 'http_lab_refresh_token', 'http_lab_user_cache']
            .forEach(key => localStorage.removeItem(key));
        }
        if (channel) channel.postMessage('changed');
        const canAdmin = state.user && state.user.is_active && state.user.is_staff && state.user.is_superuser;
        window.location.replace(canAdmin ? '/admin/' : (state.user ? '/profile/' : '/login/?next=%2Fadmin%2F'));
      }
    } catch (_) { /* Network failure does not authorize any admin action. */ }
    finally { checking = false; }
  }
  if (channel) channel.onmessage = check;
  window.addEventListener('storage', check);
  window.addEventListener('focus', check);
  window.addEventListener('pageshow', check);
  window.setInterval(check, 10000);
  check();
})();
