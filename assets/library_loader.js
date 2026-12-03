(function () {
  'use strict';
  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var script = document.createElement('script');
      script.src = src;
      script.onload = resolve;
      script.onerror = function () { reject(new Error('无法加载 ' + src)); };
      document.head.appendChild(script);
    });
  }
  async function loadPacked() {
    var response = await fetch('library_bundle.json.gz?v=' + encodeURIComponent(window.LIBRARY_BUNDLE_VERSION || ''));
    if (!response.ok) throw new Error('压缩文献包请求失败');
    var stream = response.body.pipeThrough(new DecompressionStream('gzip'));
    var data = JSON.parse(await new Response(stream).text());
    ['LIB', 'ERA', 'LONGTERM', 'LEAD'].forEach(function (key) { window[key] = data[key]; });
  }
  async function load() {
    var forceFallback = new URLSearchParams(location.search).get('data') === 'fallback';
    if (!forceFallback && window.fetch && window.DecompressionStream && window.Response) {
      try {
        await loadPacked();
        return;
      } catch (error) {
        console.warn('压缩文献包不可用，改用兼容数据源。', error);
      }
    }
    var sources = window.LIBRARY_FALLBACK || [];
    for (var i = 0; i < sources.length; i++) await loadScript(sources[i]);
  }
  window.LibraryData = { load: load, loadScript: loadScript };
})();
