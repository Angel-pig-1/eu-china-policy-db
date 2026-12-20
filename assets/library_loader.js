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
  async function downloadPacked(version) {
    var url = 'library_bundle.json.gz?v=' + encodeURIComponent(version);
    var lastError;
    for (var attempt = 0; attempt < 3; attempt++) {
      try {
        var response = await fetch(url, { cache: 'force-cache', priority: 'high' });
        if (!response.ok) throw new Error('压缩文献包请求失败：' + response.status);
        return new Uint8Array(await response.arrayBuffer());
      } catch (error) {
        lastError = error;
        if (attempt < 2) await new Promise(function (resolve) { setTimeout(resolve, 400 * (attempt + 1)); });
      }
    }
    throw lastError;
  }
  async function loadPacked() {
    var version = window.LIBRARY_BUNDLE_VERSION || '';
    var cacheKey = 'cea-library-' + version;
    var bytes = null;
    var cached = null;
    try { cached = sessionStorage.getItem(cacheKey); } catch (error) { /* optional */ }
    if (cached) {
      var binary = atob(cached);
      bytes = new Uint8Array(binary.length);
      for (var i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    } else {
      bytes = await downloadPacked(version);
    }
    var text;
    if (bytes[0] === 0x1f && bytes[1] === 0x8b) {
      var stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
      text = await new Response(stream).text();
    } else {
      text = new TextDecoder('utf-8').decode(bytes);
    }
    var data = JSON.parse(text);
    verify(data);
    if (!cached) {
      try {
        var raw = '';
        for (var offset = 0; offset < bytes.length; offset += 16384) {
          raw += String.fromCharCode.apply(null, bytes.subarray(offset, Math.min(offset + 16384, bytes.length)));
        }
        sessionStorage.setItem(cacheKey, btoa(raw));
      } catch (error) { /* optional */ }
    }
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
  window.LibraryData = { load: load, loadScript: loadScript };
})();
