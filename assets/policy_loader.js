(function () {
  'use strict';
  var CACHE_NAME = 'cea-bundle-v8';

  function unpackColumnar(packed) {
    if (!packed || !Array.isArray(packed.k) || !Array.isArray(packed.r)) return [];
    var keys = packed.k;
    var klen = keys.length;
    var rows = packed.r;
    var out = new Array(rows.length);
    for (var i = 0; i < rows.length; i++) {
      var row = rows[i];
      var obj = {};
      for (var j = 0; j < klen; j++) {
        var val = row[j];
        if (val !== null && val !== undefined) obj[keys[j]] = val;
      }
      out[i] = obj;
    }
    return out;
  }

  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement('script');
      s.src = src;
      s.async = true;
      s.onload = resolve;
      s.onerror = function () { reject(new Error('无法加载 ' + src)); };
      document.head.appendChild(s);
    });
  }

  async function readBytes(url) {
    if ('caches' in window) {
      try {
        var cache = await caches.open(CACHE_NAME);
        var hit = await cache.match(url);
        if (hit && hit.ok) return new Uint8Array(await hit.arrayBuffer());
      } catch (e) { /* ignore cache errors */ }
    }
    var lastErr;
    for (var i = 0; i < 3; i++) {
      try {
        var res = await fetch(url, { cache: 'force-cache', priority: 'high' });
        if (!res.ok) throw new Error('请求失败 ' + res.status);
        var copy = res.clone();
        var buf = new Uint8Array(await res.arrayBuffer());
        if ('caches' in window && !(navigator.serviceWorker && navigator.serviceWorker.controller)) {
          caches.open(CACHE_NAME).then(function (c) { return c.put(url, copy); }).catch(function () {});
        }
        return buf;
      } catch (e) {
        lastErr = e;
        if (i < 2) await new Promise(function (r) { setTimeout(r, 300 * (i + 1)); });
      }
    }
    throw lastErr;
  }

  async function decodeGzipJSON(bytes) {
    var text;
    if (bytes[0] === 0x1f && bytes[1] === 0x8b) {
      var stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
      text = await new Response(stream).text();
    } else {
      text = new TextDecoder('utf-8').decode(bytes);
    }
    return JSON.parse(text);
  }

  async function load() {
    var shards = window.POLICY_BUNDLE_SHARDS;
    if (shards && window.fetch && window.DecompressionStream && window.Response && window.Blob) {
      try {
        var keys = Object.keys(shards);
        var chunks = await Promise.all(keys.map(async function (key) {
          return decodeGzipJSON(await readBytes(shards[key].file));
        }));
        keys.forEach(function (key, index) {
          var items = unpackColumnar(chunks[index]);
          if (key.indexOf('POLICY_ARCHIVE_') === 0) {
            window.POLICY_ARCHIVE = (window.POLICY_ARCHIVE || []).concat(items);
          } else {
            window[key] = items;
          }
        });
        return;
      } catch (e) {
        console.warn('并行政策分片不可用，改用完整压缩包。', e);
      }
    }
    var url = window.POLICY_BUNDLE_URL;
    if (url && window.fetch && window.DecompressionStream && window.Response && window.Blob) {
      try {
        var data = await decodeGzipJSON(await readBytes(url));
        window.DATA = unpackColumnar(data.DATA);
        window.LEGAL = unpackColumnar(data.LEGAL);
        window.LEAD_POLICY = unpackColumnar(data.LEAD_POLICY);
        window.POLICY_ARCHIVE = unpackColumnar(data.POLICY_ARCHIVE);
        return;
      } catch (e) {
        console.warn('压缩政策包不可用，改用原始数据源。', e);
      }
    }
    var fallback = window.POLICY_FALLBACK || [];
    await Promise.all(fallback.map(loadScript));
  }

  function prefetch(url) {
    if (!url || !window.fetch || !('caches' in window)) return;
    var conn = navigator.connection;
    if (conn && (conn.saveData || /2g/.test(conn.effectiveType || ''))) return;
    caches.open(CACHE_NAME).then(function (cache) {
      return cache.match(url).then(function (hit) {
        if (hit && hit.ok) return;
        return fetch(url, { cache: 'force-cache', priority: 'low' }).then(function (res) {
          if (res && res.ok) return cache.put(url, res);
        });
      });
    }).catch(function () {});
  }

  window.PolicyData = { load: load, loadScript: loadScript, prefetch: prefetch };
})();
