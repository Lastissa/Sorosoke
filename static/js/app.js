// OFFLINE BANNER
// Shows the banner from templates/base.html while the phone has no network, and hides it when the network returns.
(function () {
  // The banner element. Pages without it skip this script.
  const banner = document.getElementById('offline-banner');
  if (!banner) return;

  // Hidden while online, visible while offline.
  function updateBanner() {
    banner.hidden = navigator.onLine;
  }

  // Set the right state on page load, then follow network changes.
  updateBanner();
  window.addEventListener('online', updateBanner);
  window.addEventListener('offline', updateBanner);
})();
