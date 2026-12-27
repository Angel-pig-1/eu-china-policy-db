const CACHE = 'cea-runtime-v43';

self.addEventListener('install', event => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil(
  caches.keys()
    .then(keys => Promise.all(keys.filter(key => key !== CACHE && key !== 'cea-bundle-v8').map(key => caches.delete(key))))
    .then(() => self.clients.claim())
));

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || url.pathname.includes('/assets/pdfjs/')) return;

  const isNav = request.mode === 'navigate' || request.destination === 'document';
  const isManifest = url.pathname.endsWith('/data/manifest.json');
  const isGz = url.pathname.endsWith('.json.gz');
  const isVersionedAsset = ['script', 'style'].includes(request.destination) && url.searchParams.has('v');
  const isImage = request.destination === 'image';

  if (isImage) {
    event.respondWith(caches.match(request).then(cached => {
      const network = fetch(request).then(response => {
        if (response.ok) event.waitUntil(caches.open(CACHE).then(cache => cache.put(request, response.clone())));
        return response;
      }).catch(() => null);
      if (cached) {
        event.waitUntil(network);
        return cached;
      }
      return network.then(response => response || Response.error());
    }));
    return;
  }

  /* 带 ?v= 的 CSS/JS 与分片包：Cache-First */
  if (isGz || isVersionedAsset) {
    event.respondWith(caches.match(request).then(cached => {
      if (cached) return cached;
      return fetch(request).then(response => {
        if (response.ok) event.waitUntil(caches.open(CACHE).then(cache => cache.put(request, response.clone())));
        return response;
      }).catch(() => Response.error());
    }));
    return;
  }

  /* HTML 文档与数据清单：网络优先（保证始终拿到最新 ?v= 入口），断网回退缓存 */
  if (isNav || isManifest) {
    event.respondWith(fetch(request).then(response => {
      if (response.ok) event.waitUntil(caches.open(CACHE).then(cache => cache.put(request, response.clone())));
      return response;
    }).catch(() => caches.match(request)));
  }
});
