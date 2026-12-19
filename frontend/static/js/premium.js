/* PDCN CRM by Taxly - shared UI polish: consistent line icons (no emoji). */
(function () {
  var P = {
    grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    plus: '<circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/>',
    doc: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
    table: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M9 4v16"/>',
    chat: '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1.1-4.2A8 8 0 1 1 21 12z"/>',
    download: '<path d="M12 4v11m0 0 4-4m-4 4-4-4M5 20h14"/>',
    book: '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5M9 7h6"/>',
    tag: '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.2"/>',
    play: '<circle cx="12" cy="12" r="9"/><path d="m10 8.5 5 3.5-5 3.5z"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    users: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.4A6.5 6.5 0 0 1 21.5 20"/>',
    building: '<path d="M4 21V5a1 1 0 0 1 1-1h8a1 1 0 0 1 1 1v16"/><path d="M14 10h5a1 1 0 0 1 1 1v10M2 21h20M8 8h2M8 12h2M8 16h2"/>',
    list: '<path d="M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01"/>',
    wallet: '<path d="M4 7a2 2 0 0 1 2-2h12v4"/><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M16 14h2"/>',
    dot: '<circle cx="12" cy="12" r="3"/>',
    power: '<path d="M12 3v8"/><path d="M6.3 7a8 8 0 1 0 11.4 0"/>',
    bell: '<path d="M6 9a6 6 0 1 1 12 0c0 6 2.5 7.5 2.5 7.5h-17S6 15 6 9z"/><path d="M10 20a2 2 0 0 0 4 0"/>'
  };
  function svg(k) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + (P[k] || P.dot) + '</svg>'; }
  function pick(label) {
    var t = (label || '').toLowerCase();
    if (/sales register/.test(t)) return 'table';
    if (/new claim/.test(t)) return 'plus';
    if (/dashboard|overview/.test(t)) return 'grid';
    if (/claim/.test(t)) return 'doc';
    if (/chat|message/.test(t)) return 'chat';
    if (/template|report|download/.test(t)) return 'download';
    if (/help|training|knowledge/.test(t)) return 'book';
    if (/pric|plan|billing/.test(t)) return 'tag';
    if (/tenant|organi[sz]ation|compan/.test(t)) return 'building';
    if (/distributor|user|team|member/.test(t)) return 'users';
    if (/profile|account|setting/.test(t)) return 'user';
    if (/log|audit|activity/.test(t)) return 'list';
    return 'dot';
  }
  function run() {
    document.querySelectorAll('.nav-item').forEach(function (a) {
      var ic = a.querySelector('.nav-icon');
      if (ic && !ic.firstElementChild) ic.innerHTML = svg(pick(a.textContent));
    });
    document.querySelectorAll('.logout-btn').forEach(function (b) { if (!b.firstElementChild) b.innerHTML = svg('power'); });
    document.querySelectorAll('.notif-bell').forEach(function (b) {
      if (b.querySelector('svg.pd-bell')) return;
      Array.prototype.slice.call(b.childNodes).forEach(function (n) { if (n.nodeType === 3) b.removeChild(n); });
      var s = document.createElement('span'); s.className = 'pd-ico'; s.innerHTML = svg('bell').replace('<svg', '<svg class="pd-bell"');
      b.insertBefore(s, b.firstChild);
    });
  }
  window.pdIcon = svg;
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
})();

/* Indian-grouped rupee formatting: pdInr("1809") -> "1,809.00" */
window.pdInr = function (v) {
  var n = parseFloat(v);
  if (isNaN(n)) return v == null || v === '' ? '0.00' : String(v);
  return n.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
};

/* Demo workspace banner: shown only to the shared demo users. */
(function () {
  var u; try { u = JSON.parse(localStorage.getItem('user') || 'null'); } catch (e) { u = null; }
  if (!u || !/@demo\.taxlyindia\.com$/i.test(u.email || '')) return;
  var s = document.createElement('script'); s.src = '/static/js/demo.js'; document.body.appendChild(s);
  var bar = document.createElement('div');
  bar.setAttribute('role', 'status');
  bar.style.cssText = 'position:sticky;top:0;z-index:40;background:#F7EEDC;color:#5E4210;border-bottom:1px solid #E6D2A5;padding:8px 20px;font:600 13px "Hanken Grotesk",system-ui,sans-serif;display:flex;gap:14px;align-items:center;flex-wrap:wrap';
  bar.innerHTML = '<span>Demo workspace: sample data that resets every few hours. Passwords and personal details are disabled.</span><span style="margin-left:auto;display:flex;gap:14px"><a href="#" id="pd-demo-switch" style="color:#0B5D57;text-decoration:none">Switch role</a><a href="#" id="pd-demo-exit" style="color:#0B5D57;text-decoration:none">Exit demo</a></span>';
  var main = document.querySelector('.main-content') || document.body;
  main.insertBefore(bar, main.firstChild);
  document.getElementById('pd-demo-switch').onclick = function (e) { e.preventDefault(); if (window.pdDemo) window.pdDemo.open(); };
  document.getElementById('pd-demo-exit').onclick = function (e) {
    e.preventDefault();
    ['access_token', 'refresh_token', 'user'].forEach(function (k) { localStorage.removeItem(k); });
    window.location.href = '/';
  };
})();

/* Date helper: pdDate(iso) -> "17 Dec 2026" */
window.pdDate = function (v) {
  if (!v) return '—';
  var d = new Date(v);
  if (isNaN(d)) return '—';
  return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
};
window.pdDateTime = function (v) {
  if (!v) return '—';
  var d = new Date(v);
  if (isNaN(d)) return '—';
  return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }) + ', ' +
    d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
};

/* Plain-language role names in the sidebar user card */
(function () {
  var M = { dealer: 'Distributor', cn_team: 'CN team', finance_team: 'Finance', cfa_team: 'CFA', finance_cfa_team: 'Finance + CFA', tenant_admin: 'Organisation admin', super_admin: 'Platform admin' };
  function fix(el) {
    var t = (el.textContent || '').trim().toLowerCase().replace(/ /g, '_');
    if (M[t] && el.textContent !== M[t]) el.textContent = M[t];
    else if (/^dealer$/i.test(el.textContent.trim())) el.textContent = 'Distributor';
  }
  var el = document.getElementById('t-role');
  if (!el) return;
  fix(el);
  new MutationObserver(function () { fix(el); }).observe(el, { childList: true, characterData: true, subtree: true });
})();

/* Readable names for approval-log actions and roles */
window.pdRole = function (r) {
  var M = { dealer: 'Distributor', cn_team: 'CN team', finance_team: 'Finance', cfa_team: 'CFA', finance_cfa_team: 'Finance + CFA', tenant_admin: 'Organisation admin', super_admin: 'Platform admin' };
  return M[r] || (r || '').replace(/_/g, ' ');
};
window.pdAction = function (a) {
  var M = { SUBMITTED: 'Submitted', CN_APPROVED: 'Approved by CN team', CN_REJECTED: 'Rejected by CN team', SENT_BACK: 'Sent back for correction',
    FINANCE_APPROVED: 'Approved by Finance', FINANCE_REJECTED: 'Rejected by Finance', CN_GENERATED: 'Credit note issued', COMPLETED: 'Completed',
    CANCELLED: 'Cancelled', RESUBMITTED: 'Resubmitted', MANUAL_INVOICE_FLAG: 'Manual invoice flagged' };
  if (M[a]) return M[a];
  var t = (a || '').toLowerCase().replace(/_/g, ' ');
  return t.charAt(0).toUpperCase() + t.slice(1);
};

/* Mobile: menu button that opens the sidebar */
(function () {
  var sb = document.querySelector('.sidebar'), tb = document.querySelector('.topbar');
  if (!sb || !tb || tb.querySelector('.pd-menu-btn')) return;
  var b = document.createElement('button');
  b.className = 'pd-menu-btn'; b.type = 'button'; b.setAttribute('aria-label', 'Open menu');
  b.innerHTML = '<span></span><span></span><span></span>';
  b.onclick = function (e) { e.stopPropagation(); sb.classList.toggle('open'); };
  tb.insertBefore(b, tb.firstChild);
  document.addEventListener('click', function (e) { if (sb.classList.contains('open') && !sb.contains(e.target)) sb.classList.remove('open'); });
})();
