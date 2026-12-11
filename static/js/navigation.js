(function () {
  'use strict';
  const toggle = document.getElementById('sidebar-toggle');
  const sidebar = document.getElementById('main-sidebar');
  function close() { sidebar.classList.remove('is-open'); toggle.setAttribute('aria-expanded', 'false'); }
  toggle.addEventListener('click', () => {
    const open = sidebar.classList.toggle('is-open');
    toggle.setAttribute('aria-expanded', String(open));
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') { close(); toggle.focus(); } });
  document.addEventListener('click', e => { if (!sidebar.contains(e.target) && !toggle.contains(e.target)) close(); });
  document.querySelectorAll('.nav-item.active').forEach(node => {
    node.setAttribute('aria-current', 'page');
    const parent = node.closest('details'); if (parent) parent.open = true;
  });
  const heading = document.querySelector('main h1');
  if (heading) document.getElementById('breadcrumb-current').textContent = heading.textContent;
})();
