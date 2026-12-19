/* SOROSOKE offline shell and asset cache. */

var CACHE_NAME = 'sorosoke-shell-v1';
var CORE_ASSETS = [
  '/',
  '/static/css/mini.css',
  '/static/css/base.css',
  '/static/css/components.css',
  '/static/css/pages.css',
  '/static/js/app.js',
  '/static/js/htmx.min.js',
  '/static/js/alpine.min.js',
  '/static/fonts/figtree-latin.woff2',
  '/static/icons.svg',
  '/static/img/logo.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(caches.open(CACHE_NAME).then(function (cache) {
    return cache.addAll(CORE_ASSETS);
  }));
  self.skipWaiting();
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (key) { return key !== CACHE_NAME; }).map(function (key) {
        return caches.delete(key);
      }));
    })
  );
  self.clients.claim();
});

self.addEventListener('fetch', function (event) {
  var request = event.request;
  if (request.method !== 'GET') return;

  if (request.mode === 'navigate') {
    event.respondWith(fetch(request).then(function (response) {
      var copy = response.clone();
      caches.open(CACHE_NAME).then(function (cache) { cache.put(request, copy); });
      return response;
    }).catch(function () {
      return caches.match(request).then(function (cached) {
        return cached || caches.match('/');
      });
    }));
    return;
  }

  if (request.url.indexOf('/static/') !== -1) {
    event.respondWith(caches.match(request).then(function (cached) {
      return cached || fetch(request).then(function (response) {
        var copy = response.clone();
        caches.open(CACHE_NAME).then(function (cache) { cache.put(request, copy); });
        return response;
      });
    }));
  }
});
