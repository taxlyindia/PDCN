/* Live demo launcher: window.pdDemo.open() shows a role picker, then signs in to the shared demo workspace. */
(function () {
  var ROLES = [
    ['distributor', 'Distributor', 'Raise and track price differential claims'],
    ['cn_team', 'CN team', 'Review, approve or send back submitted claims'],
    ['finance', 'Finance', 'Verify claims and manage the sales register'],
    ['cfa', 'CFA', 'Issue credit notes and close claims'],
    ['admin', 'Organisation admin', 'Manage users and see the whole workflow']
  ];
  var CSS = '.pd-demo-bg{position:fixed;inset:0;z-index:9999;background:rgba(10,39,36,.62);display:flex;align-items:center;justify-content:center;padding:20px}' +
    '.pd-demo{background:#fff;border-radius:14px;max-width:460px;width:100%;padding:26px 26px 22px;box-shadow:0 30px 60px rgba(0,0,0,.35);font-family:"Hanken Grotesk",system-ui,sans-serif;color:#0F1F1E}' +
    '.pd-demo h3{font-size:20px;font-weight:700;letter-spacing:-.02em}' +
    '.pd-demo p.sub{font-size:14px;color:#55646A;margin:6px 0 16px;line-height:1.5}' +
    '.pd-demo button.role{display:block;width:100%;text-align:left;background:#fff;border:1px solid #C5CFCC;border-radius:9px;padding:11px 14px;margin-bottom:8px;cursor:pointer;font:inherit;transition:border-color .15s,background .15s}' +
    '.pd-demo button.role:hover,.pd-demo button.role:focus-visible{border-color:#0B5D57;background:#E6F0EE;outline:none}' +
    '.pd-demo button.role b{display:block;font-size:15px}.pd-demo button.role span{font-size:13px;color:#55646A}' +
    '.pd-demo .foot{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:10px;font-size:12.5px;color:#66757A}' +
    '.pd-demo .close{background:none;border:0;color:#0B5D57;font:inherit;font-weight:700;cursor:pointer}' +
    '.pd-demo .err{display:none;background:#FBE9E7;color:#8E1B14;border-radius:8px;padding:9px 12px;font-size:13px;margin-bottom:10px}';
  function css() { if (document.getElementById('pd-demo-css')) return; var s = document.createElement('style'); s.id = 'pd-demo-css'; s.textContent = CSS; document.head.appendChild(s); }
  function home(role) { return role === 'super_admin' ? '/templates/admin-dashboard.html' : role === 'tenant_admin' ? '/templates/tenant-dashboard.html' : '/templates/pdcn-dashboard.html'; }
  function close() { var e = document.getElementById('pd-demo-bg'); if (e) e.remove(); }
  function start(role, box) {
    var err = box.querySelector('.err'); err.style.display = 'none';
    box.querySelectorAll('button.role').forEach(function (b) { b.disabled = true; b.style.opacity = .6; });
    fetch('/api/v1/auth/demo-login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ role: role }) })
      .then(function (r) { return r.json().then(function (d) { if (!r.ok) throw new Error(d.detail || 'The demo could not start.'); return d; }); })
      .then(function (d) {
        localStorage.setItem('access_token', d.access_token);
        localStorage.setItem('refresh_token', d.refresh_token);
        localStorage.setItem('user', JSON.stringify(d.user));
        window.location.href = home(d.user.role);
      })
      .catch(function (e) {
        err.textContent = (e.message || 'The demo could not start.') + ' Please try again in a moment.'; err.style.display = 'block';
        box.querySelectorAll('button.role').forEach(function (b) { b.disabled = false; b.style.opacity = 1; });
      });
  }
  function open() {
    css(); close();
    var bg = document.createElement('div'); bg.className = 'pd-demo-bg'; bg.id = 'pd-demo-bg';
    var box = document.createElement('div'); box.className = 'pd-demo'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', 'Try the live demo');
    box.innerHTML = '<h3>Try the live demo</h3><p class="sub">Pick a role to explore PDCN CRM with sample claims. No sign-up needed. You can switch roles at any time.</p><div class="err" role="alert"></div>';
    ROLES.forEach(function (r) {
      var b = document.createElement('button'); b.type = 'button'; b.className = 'role';
      b.innerHTML = '<b>' + r[1] + '</b><span>' + r[2] + '</span>';
      b.onclick = function () { start(r[0], box); };
      box.appendChild(b);
    });
    var f = document.createElement('div'); f.className = 'foot';
    f.innerHTML = '<span>Sample data resets every few hours.</span>';
    var c = document.createElement('button'); c.type = 'button'; c.className = 'close'; c.textContent = 'Cancel'; c.onclick = close; f.appendChild(c);
    box.appendChild(f); bg.appendChild(box);
    bg.addEventListener('click', function (e) { if (e.target === bg) close(); });
    document.addEventListener('keydown', function esc(e) { if (e.key === 'Escape') { close(); document.removeEventListener('keydown', esc); } });
    document.body.appendChild(bg);
    var first = box.querySelector('button.role'); if (first) first.focus();
  }
  window.pdDemo = { open: open, close: close };
})();
