const CACHE = 'cea-runtime-v67';

self.addEventListener('install', event => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil(
  caches.keys()
    .then(keys => Promise.all(keys.filter(key => key !== CACHE && key !== 'cea-bundle-v8').map(key => caches.delete(key))))
    .then(() => self.clients.claim())
));

function fetchWithTimeout(request, ms) {
  if (typeof AbortController === 'undefined') return fetch(request);
  const ctrl = new AbortController();
  const id = setTimeout(() => ctrl.abort(), ms);
  return fetch(request, { signal: ctrl.signal }).finally(() => clearTimeout(id));
}

function fetchWithRetry(request, delayMs) {
  return fetchWithTimeout(request, 8000).catch(() =>
    new Promise(resolve => setTimeout(resolve, delayMs || 400)).then(() => fetchWithTimeout(request, 10000))
  );
}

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

  /* 图片与带 ?v= 的 CSS/JS 与分片包：Cache-First，8 秒超时自动断流重试，杜绝 30 秒卡死或裂图 */
  if (isImage || isGz || isVersionedAsset) {
    event.respondWith(caches.match(request).then(cached => {
      if (cached) return cached;
      return fetchWithRetry(request, 400).then(response => {
        if (response.ok) event.waitUntil(caches.open(CACHE).then(cache => cache.put(request, response.clone())));
        return response;
      }).catch(() => {
        if (isImage) return caches.match(request, { ignoreSearch: true }).then(hit => hit || Response.error());
        return Response.error();
      });
    }));
    return;
  }

  /* HTML 文档与数据清单：网络优先；若已有本地缓存且网络超过 3 秒未响应，立即回退缓存并继续后台更新 */
  if (isNav || isManifest) {
    event.respondWith(caches.match(request).then(cached => {
      const net = fetchWithTimeout(request, 12000).then(response => {
        if (response.ok) event.waitUntil(caches.open(CACHE).then(cache => cache.put(request, response.clone())));
        return response;
      });
      if (!cached) return net.catch(() => caches.match(request));
      return Promise.race([
        net.catch(() => cached),
        new Promise(resolve => setTimeout(() => resolve(cached), 3000))
      ]);
    }));
  }
});
