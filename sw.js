const CACHE = 'cea-runtime-v9';

self.addEventListener('install', event => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil(
  caches.keys().then(keys => Promise.all(keys.filter(key => key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim())
));

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || url.pathname.includes('/assets/pdfjs/')) return;
  const bundle = url.pathname.endsWith('/library_bundle.json.gz');
  const codeAsset = ['script', 'style'].includes(request.destination);
  const mediaAsset = ['image', 'font'].includes(request.destination);
  if (!bundle && !codeAsset && !mediaAsset) return;
  event.respondWith(caches.match(request).then(cached => {
    const network = fetch(request).then(response => {
      if (response.ok) event.waitUntil(caches.open(CACHE).then(cache => cache.put(request, response.clone())));
      return response;
    }).catch(() => cached);
    return codeAsset ? network : (cached || network);
  }));
});
