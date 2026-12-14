(function () {
  var STORAGE_KEY = 'alvento_consent';

  function getStoredChoice() {
    try {
      return localStorage.getItem(STORAGE_KEY);
    } catch (e) {
      return null;
    }
  }

  function setStoredChoice(value) {
    try {
      localStorage.setItem(STORAGE_KEY, value);
    } catch (e) {
      /* ignore */
    }
  }

  function updateConsent(granted) {
    if (typeof window.gtag === 'function') {
      window.gtag('consent', 'update', {
        analytics_storage: granted ? 'granted' : 'denied',
      });
    }
  }

  function injectBanner() {
    var el = document.createElement('div');
    el.setAttribute('role', 'dialog');
    el.setAttribute('aria-label', 'Cookie preferences');
    el.style.cssText = [
      'position:fixed', 'left:16px', 'right:16px', 'bottom:16px', 'z-index:9999',
      'max-width:560px', 'margin:0 auto',
      'background:#141414', 'color:#e8e8e8', 'border:1px solid #2a2a2a',
      'border-radius:8px', 'padding:20px 24px',
      'font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif',
      'font-size:0.9rem', 'line-height:1.5',
      'box-shadow:0 8px 32px rgba(0,0,0,0.4)',
    ].join(';');

    var text = document.createElement('p');
    text.style.cssText = 'margin:0 0 14px;color:#c8c8c8;';
    text.textContent = 'We use analytics cookies to understand how visitors use this site. You can accept or decline; declining does not affect anything else on the site.';

    var btnRow = document.createElement('div');
    btnRow.style.cssText = 'display:flex;gap:12px;flex-wrap:wrap;';

    function makeBtn(labelText, primary) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = labelText;
      b.style.cssText = [
        'font-family:inherit', 'font-size:0.85rem', 'font-weight:600',
        'padding:10px 20px', 'border-radius:4px', 'cursor:pointer',
        primary ? 'background:#c4f042;color:#0a0a0a;border:none;' : 'background:transparent;color:#e8e8e8;border:1px solid #2a2a2a;',
      ].join(';');
      return b;
    }

    var acceptBtn = makeBtn('Accept analytics', true);
    var declineBtn = makeBtn('Decline', false);

    acceptBtn.addEventListener('click', function () {
      setStoredChoice('granted');
      updateConsent(true);
      el.remove();
    });
    declineBtn.addEventListener('click', function () {
      setStoredChoice('denied');
      updateConsent(false);
      el.remove();
    });

    btnRow.appendChild(acceptBtn);
    btnRow.appendChild(declineBtn);
    el.appendChild(text);
    el.appendChild(btnRow);

    // Phones: a slim full-width bar, and the page gets matching bottom padding
    // while the banner is open, so no button stays hidden underneath it.
    if (window.matchMedia && window.matchMedia('(max-width: 640px)').matches) {
      el.style.left = '0';
      el.style.right = '0';
      el.style.bottom = '0';
      el.style.maxWidth = 'none';
      el.style.borderRadius = '0';
      el.style.border = '0';
      el.style.borderTop = '1px solid #2a2a2a';
      el.style.padding = '12px 16px';
      el.style.fontSize = '0.8rem';
      text.style.margin = '0 0 10px';
      [acceptBtn, declineBtn].forEach(function (b) {
        b.style.flex = '1';
        b.style.padding = '9px 12px';
      });
    }

    var previousPadding = document.body.style.paddingBottom;
    function closeBanner() {
      document.body.style.paddingBottom = previousPadding;
    }
    acceptBtn.addEventListener('click', closeBanner);
    declineBtn.addEventListener('click', closeBanner);

    document.body.appendChild(el);
    document.body.style.paddingBottom = (el.offsetHeight + 16) + 'px';
  }

  function init() {
    var choice = getStoredChoice();
    if (choice === 'granted' || choice === 'denied') {
      // Consent default in <head> already reflects this; nothing more to do here.
      return;
    }
    if (document.body) {
      injectBanner();
    } else {
      document.addEventListener('DOMContentLoaded', injectBanner);
    }
  }

  init();

  // Every lead path on the site is a mailto link, so count clicks on them as leads.
  document.addEventListener('click', function (e) {
    var link = e.target && e.target.closest && e.target.closest('a[href^="mailto:"]');
    if (!link || typeof window.gtag !== 'function') return;
    var subject = '';
    try {
      subject = new URL(link.href).searchParams.get('subject') || '';
    } catch (err) {
      /* ignore */
    }
    window.gtag('event', 'generate_lead', {
      method: 'email',
      lead_subject: subject.slice(0, 100),
      transport_type: 'beacon',
    });
  }, true);

  // Count clicks on the NullKey store links so store clicks can be compared by page.
  document.addEventListener('click', function (e) {
    var link = e.target && e.target.closest && e.target.closest('a[href^="https://play.google.com/"], a[href^="https://apps.apple.com/"]');
    if (!link || typeof window.gtag !== 'function') return;
    window.gtag('event', 'store_click', {
      store: link.hostname === 'apps.apple.com' ? 'app_store' : 'google_play',
      page_path: location.pathname,
      transport_type: 'beacon',
    });
  }, true);
})();
