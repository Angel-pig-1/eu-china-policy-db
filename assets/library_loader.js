(function () {
  'use strict';
  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var script = document.createElement('script');
      script.src = src;
      script.async = true;
      script.onload = resolve;
      script.onerror = function () { reject(new Error('无法加载 ' + src)); };
      document.head.appendChild(script);
    });
  }
  function verify(data) {
    var keys = ['LIB', 'ERA', 'LONGTERM', 'LEAD'];
    keys.forEach(function (key) {
      if (!Array.isArray(data[key])) throw new Error('文献数据不完整：' + key);
      window[key] = data[key];
    });
    var total = keys.reduce(function (sum, key) { return sum + data[key].length; }, 0);
    var expected = window.LIBRARY_PREVIEW && window.LIBRARY_PREVIEW.total;
    if (expected && total !== expected) throw new Error('文献总量校验失败：' + total + ' / ' + expected);
    document.documentElement.dataset.libraryReady = 'true';
    window.dispatchEvent(new CustomEvent('libraryready', { detail: { total: total } }));
  }
  var BUNDLE_CACHE = 'cea-bundle-v1';
  async function readCachedBundle(url) {
    if (!('caches' in window)) return null;
    try {
      var cache = await caches.open(BUNDLE_CACHE);
      var hit = await cache.match(url);
      if (hit && hit.ok) return new Uint8Array(await hit.arrayBuffer());
    } catch (error) { /* optional */ }
    return null;
  }
  async function writeCachedBundle(url, response) {
    if (!('caches' in window) || !response || !response.ok) return;
    try {
      var cache = await caches.open(BUNDLE_CACHE);
      await cache.put(url, response);
    } catch (error) { /* optional */ }
  }
  async function downloadPacked(version) {
    var url = 'library_bundle.json.gz?v=' + encodeURIComponent(version);
    var cached = await readCachedBundle(url);
    if (cached) return cached;
    var lastError;
    for (var attempt = 0; attempt < 3; attempt++) {
      try {
        var response = await fetch(url, { cache: 'force-cache', priority: 'high' });
        if (!response.ok) throw new Error('压缩文献包请求失败：' + response.status);
        var copy = response.clone();
        var bytes = new Uint8Array(await response.arrayBuffer());
        writeCachedBundle(url, copy);
        return bytes;
      } catch (error) {
        lastError = error;
        if (attempt < 2) await new Promise(function (resolve) { setTimeout(resolve, 350 * (attempt + 1)); });
      }
    }
    throw lastError;
  }
  async function loadPacked() {
    var version = window.LIBRARY_BUNDLE_VERSION || '';
    var bytes = await downloadPacked(version);
    var text;
    if (bytes[0] === 0x1f && bytes[1] === 0x8b) {
      var stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
      text = await new Response(stream).text();
    } else {
      text = new TextDecoder('utf-8').decode(bytes);
    }
    var data = JSON.parse(text);
    verify(data);
  }
  function prefetchBundle(version) {
    if (!version || !window.fetch || !('caches' in window)) return;
    var conn = navigator.connection;
    if (conn && (conn.saveData || /2g/.test(conn.effectiveType || ''))) return;
    var url = 'library_bundle.json.gz?v=' + encodeURIComponent(version);
    caches.open(BUNDLE_CACHE).then(function (cache) {
      return cache.match(url).then(function (hit) {
        if (hit && hit.ok) return;
        return fetch(url, { cache: 'force-cache' }).then(function (res) {
          if (res && res.ok) return cache.put(url, res);
        });
      });
    }).catch(function () { /* silent background prefetch */ });
  }
  async function load() {
    var forceFallback = new URLSearchParams(location.search).get('data') === 'fallback';
    if (!forceFallback && window.fetch && window.DecompressionStream && window.Response && window.Blob) {
      try {
        await loadPacked();
        return;
      } catch (error) {
        console.warn('压缩文献包不可用，改用兼容数据源。', error);
      }
    }
    var sources = window.LIBRARY_FALLBACK || [];
    if (!sources.length) throw new Error('缺少兼容数据源');
    await Promise.all(sources.map(loadScript));
    verify({
      LIB: typeof LIB !== 'undefined' ? LIB : window.LIB,
      ERA: typeof ERA !== 'undefined' ? ERA : window.ERA,
      LONGTERM: typeof LONGTERM !== 'undefined' ? LONGTERM : window.LONGTERM,
      LEAD: typeof LEAD !== 'undefined' ? LEAD : window.LEAD,
    });
  }
  window.LibraryData = { load: load, loadScript: loadScript, prefetch: prefetchBundle };
})();
