(function () {
  'use strict';
  document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('login-form');
    const button = document.getElementById('login-submit');
    form.addEventListener('submit', async function (event) {
      event.preventDefault(); button.disabled = true;
      try {
        await HttpLab.establishBrowserSession(document.getElementById('login-username').value.trim(),
          document.getElementById('login-password').value);
        document.getElementById('login-password').value = '';
      } catch (error) { HttpLab.showAlert(document.getElementById('login-alert'), 'danger', error.message); }
      finally { document.getElementById('login-password').value = ''; button.disabled = false; }
    });
  });
})();
