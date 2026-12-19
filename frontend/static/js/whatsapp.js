/* Floating WhatsApp chat button. Number/message come from /public-config (WHATSAPP_NUMBER in backend/.env). */
(function () {
  if (window.__pdWa) return; window.__pdWa = true;
  var css = '.pd-wa{position:fixed;right:20px;bottom:20px;z-index:900;display:flex;align-items:center;gap:10px;' +
    'background:#25D366;color:#fff;text-decoration:none;font:600 14px/1 "Hanken Grotesk",system-ui,sans-serif;' +
    'padding:12px 16px 12px 12px;border-radius:999px;box-shadow:0 6px 18px rgba(15,31,30,.25);transition:transform .15s,box-shadow .15s}' +
    '.pd-wa:hover{transform:translateY(-2px);box-shadow:0 10px 24px rgba(15,31,30,.3)}' +
    '.pd-wa:focus-visible{outline:3px solid #0B5D57;outline-offset:3px}' +
    '.pd-wa svg{width:26px;height:26px;flex:none}' +
    '@media(max-width:640px){.pd-wa{right:14px;bottom:14px;padding:12px}.pd-wa span{display:none}}';
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  function add(num, msg) {
    var a = document.createElement('a');
    a.className = 'pd-wa'; a.target = '_blank'; a.rel = 'noopener';
    a.setAttribute('aria-label', 'Chat with us on WhatsApp');
    a.href = 'https://wa.me/' + (num || '') + '?text=' + encodeURIComponent(msg || 'Hello Taxly, I would like to know more about PDCN CRM.');
    a.innerHTML = '<svg viewBox="0 0 32 32" fill="#fff" aria-hidden="true"><path d="M16.04 3C9.4 3 4 8.4 4 15.03c0 2.12.55 4.19 1.6 6.01L4 29l8.13-1.56a12 12 0 0 0 3.9.65h.01C22.68 28.09 28 22.7 28 16.07 28 9.4 22.68 3 16.04 3zm0 22.04h-.01c-1.18 0-2.34-.32-3.35-.92l-.24-.14-4.83.93.98-4.7-.16-.25a9.97 9.97 0 0 1-1.52-5.3c0-5.5 4.5-9.97 10.03-9.97 5.52 0 10.02 4.47 10.02 9.97s-4.5 10.38-10 10.38zm5.5-7.5c-.3-.15-1.78-.88-2.06-.98-.28-.1-.48-.15-.68.15-.2.3-.78.98-.95 1.18-.18.2-.35.22-.65.07-.3-.15-1.27-.47-2.42-1.49-.9-.8-1.5-1.78-1.67-2.08-.18-.3-.02-.46.13-.6.14-.13.3-.35.45-.52.15-.18.2-.3.3-.5.1-.2.05-.38-.02-.53-.08-.15-.68-1.64-.93-2.25-.24-.59-.49-.5-.68-.51h-.58c-.2 0-.53.08-.8.38-.28.3-1.05 1.03-1.05 2.5s1.08 2.9 1.23 3.1c.15.2 2.1 3.2 5.1 4.5.71.3 1.27.49 1.7.63.72.23 1.37.2 1.88.12.57-.09 1.78-.73 2.03-1.43.25-.7.25-1.3.18-1.43-.08-.13-.28-.2-.58-.35z"/></svg><span>Chat on WhatsApp</span>';
    document.body.appendChild(a);
  }
  function go() {
    fetch('/public-config').then(function (r) { return r.json(); })
      .then(function (c) { add(c.whatsapp_number, c.whatsapp_message); })
      .catch(function () { add('', ''); });
  }
  if (document.body) go(); else document.addEventListener('DOMContentLoaded', go);
})();
