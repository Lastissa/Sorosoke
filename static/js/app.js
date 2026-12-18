// OFFLINE BANNER
// Shows the banner from templates/base.html while the phone has no network, and hides it when the network returns.
(function () {
  // The banner element. Pages without it skip this script.
  const banner = document.getElementById('offline-banner');
  if (banner) {

    // Hidden while online, visible while offline.
    function updateBanner() {
      banner.hidden = navigator.onLine;
    }

    // Set the right state on page load, then follow network changes.
    updateBanner();
    window.addEventListener('online', updateBanner);
    window.addEventListener('offline', updateBanner);
  }

  // Toast notifications from HTMX response headers or normal application events.
  document.body.addEventListener('sorosoke-toast', function (event) {
    showToast(event.detail);
  });

  function showToast(detail) {
    const region = document.getElementById('toast-region');
    if (!region || !detail) return;
    const toast = document.createElement('div');
    toast.className = 'toast toast--' + (detail.type || 'info');
    toast.setAttribute('role', detail.type === 'error' ? 'alert' : 'status');
    toast.textContent = detail.message || '';
    region.appendChild(toast);
    window.setTimeout(function () {
      toast.classList.add('toast--leaving');
      window.setTimeout(function () { toast.remove(); }, 220);
    }, 4200);
  }

  // HTMX request state: disable the form and every submit control until the response is handled.
  document.body.addEventListener('htmx:beforeRequest', function (event) {
    const form = event.target.closest && event.target.closest('form');
    if (!form) return;
    form.setAttribute('aria-busy', 'true');
    form.classList.add('is-loading');
    form.querySelectorAll('button,input,select,textarea').forEach(function (control) {
      control.disabled = true;
    });
  });

  document.body.addEventListener('htmx:afterRequest', function (event) {
    const form = event.target.closest && event.target.closest('form');
    if (!form) return;
    if (event.detail.successful && event.detail.xhr.getResponseHeader('HX-Redirect')) return;
    form.removeAttribute('aria-busy');
    form.classList.remove('is-loading');
    form.querySelectorAll('button,input,select,textarea').forEach(function (control) {
      control.disabled = false;
    });
  });
})();
