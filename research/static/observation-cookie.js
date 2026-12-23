/* Trusted fixed observer. Return only presence of the two synthetic cookie names. */
(() => {
  const names = document.cookie.split(';').map(value => value.trim().split('=')[0]);
  const result = {visible: names.includes('lab_observation_visible'), httponly: names.includes('lab_observation_httponly')};
  document.getElementById('observation-result').textContent = JSON.stringify(result);
  if (window.parent !== window) window.parent.postMessage({lab:'cookie-observation', ...result}, location.origin);
})();
