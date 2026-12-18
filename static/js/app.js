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

// Offline assets and report queue.
if ('serviceWorker' in navigator) {
  window.addEventListener('load', function () {
    navigator.serviceWorker.register('/sw.js').catch(function () {});
  });
}

(function () {
  var dbName = 'sorosoke-offline';
  var storeName = 'reports';

  function openDb() {
    return new Promise(function (resolve, reject) {
      var request = indexedDB.open(dbName, 1);
      request.onupgradeneeded = function () {
        if (!request.result.objectStoreNames.contains(storeName)) {
          request.result.createObjectStore(storeName, {keyPath: 'id', autoIncrement: true});
        }
      };
      request.onsuccess = function () { resolve(request.result); };
      request.onerror = function () { reject(request.error); };
    });
  }

  function queueReport(form) {
    var data = new FormData(form);
    var fields = {};
    data.forEach(function (value, key) {
      if (typeof value === 'string') fields[key] = value;
    });
    var photo = data.get('photo');
    if (!(photo instanceof Blob) || photo.size === 0) photo = null;
    return openDb().then(function (db) {
      return new Promise(function (resolve, reject) {
        var tx = db.transaction(storeName, 'readwrite');
        tx.objectStore(storeName).put({
          fields: fields,
          photo: photo,
          queuedAt: new Date().toISOString()
        });
        tx.oncomplete = function () { resolve(); db.close(); };
        tx.onerror = function () { reject(tx.error); db.close(); };
      });
    });
  }

  function getQueued(db) {
    return new Promise(function (resolve, reject) {
      var request = db.transaction(storeName, 'readonly').objectStore(storeName).getAll();
      request.onsuccess = function () { resolve(request.result); };
      request.onerror = function () { reject(request.error); };
    });
  }

  function syncQueue() {
    if (!navigator.onLine) return;
    openDb().then(function (db) {
      getQueued(db).then(function (items) {
        if (!items.length) return;
        items.reduce(function (chain, item) {
          return chain.then(function () {
            var formData = new FormData();
            Object.keys(item.fields).forEach(function (key) {
              if (key !== 'photo') formData.append(key, item.fields[key]);
            });
            if (item.photo) formData.append('photo', item.photo, 'offline-photo.jpg');
            var csrf = item.fields.csrfmiddlewaretoken || '';
            return fetch('/report/', {
              method: 'POST',
              body: formData,
              headers: {'X-CSRFToken': csrf},
              credentials: 'same-origin'
            }).then(function (response) {
              if (!response.ok) throw new Error('Report submission failed');
              return new Promise(function (resolve, reject) {
                var tx = db.transaction(storeName, 'readwrite');
                tx.objectStore(storeName).delete(item.id);
                tx.oncomplete = function () { resolve(); };
                tx.onerror = function () { reject(tx.error); };
              });
            });
          });
        }, Promise.resolve()).then(function () {
          if (items.length) {
            document.body.dispatchEvent(new CustomEvent('sorosoke-toast', {detail:{type:'success',message:'Saved reports sent.'}}));
          }
        }).catch(function () {}).finally(function () { db.close(); });
      });
    }).catch(function () {});
  }

  window.addEventListener('online', syncQueue);

  document.addEventListener('submit', function (event) {
    var form = event.target;
    if (!form.matches('.report-form')) return;
    if (navigator.onLine) return;
    event.preventDefault();
    queueReport(form).then(function () {
      document.body.dispatchEvent(new CustomEvent('sorosoke-toast', {detail:{type:'success',message:'Report saved on this device. It will send when the network returns.'}}));
    }).catch(function () {
      document.body.dispatchEvent(new CustomEvent('sorosoke-toast', {detail:{type:'error',message:'This report could not be saved offline.'}}));
    });
  }, true);

  document.body.addEventListener('htmx:sendError', function (event) {
    var form = event.target.closest && event.target.closest('form');
    if (!form || !form.matches('.report-form')) return;
    queueReport(form).then(function () {
      document.body.dispatchEvent(new CustomEvent('sorosoke-toast', {detail:{type:'success',message:'Report saved offline. It will send when the network returns.'}}));
    });
  });

  if (navigator.onLine) {
    window.addEventListener('load', function () { syncQueue(); });
  }
})();
