(function () {
  'use strict';
  var BUNDLE_CACHE = 'cea-bundle-v8';
  var fullLoaded = false;
  var fullPromise = null;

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
      var script = document.createElement('script');
      script.src = src;
      script.async = true;
      script.onload = resolve;
      script.onerror = function () { reject(new Error('无法加载 ' + src)); };
      document.head.appendChild(script);
    });
  }

  async function readBytes(url, lowPriority) {
    if ('caches' in window) {
      try {
        var cache = await caches.open(BUNDLE_CACHE);
        var hit = await cache.match(url);
        if (hit && hit.ok) return new Uint8Array(await hit.arrayBuffer());
      } catch (e) { /* optional */ }
    }
    var lastError;
    for (var attempt = 0; attempt < 3; attempt++) {
      try {
        var opts = { cache: 'force-cache' };
        if (!lowPriority) opts.priority = 'high';
        var response = await fetch(url, opts);
        if (!response.ok) throw new Error('文献分片请求失败：' + response.status);
        var copy = response.clone();
        var bytes = new Uint8Array(await response.arrayBuffer());
        if ('caches' in window && !(navigator.serviceWorker && navigator.serviceWorker.controller)) {
          caches.open(BUNDLE_CACHE).then(function (cache) { return cache.put(url, copy); }).catch(function () {});
        }
        return bytes;
      } catch (error) {
        lastError = error;
        if (attempt < 2) await new Promise(function (r) { setTimeout(r, 300 * (attempt + 1)); });
      }
    }
    throw lastError;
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

  async function loadShard(url, lowPriority) {
    if (!Array.isArray(url)) {
      var data = await decodeGzipJSON(await readBytes(url, lowPriority));
      return Array.isArray(data) ? data : unpackColumnar(data);
    }
    var chunks;
    if (lowPriority) {
      chunks = [];
      for (var i = 0; i < url.length; i++) chunks.push(await loadShard(url[i], true));
    } else {
      chunks = await Promise.all(url.map(function (u) { return loadShard(u, false); }));
    }
    var merged = [];
    chunks.forEach(function (items) { merged = merged.concat(items); });
    return merged;
  }

  function assignGlobals(items) {
    window.LIB = items;
    window.ERA = [];
    window.LONGTERM = [];
    window.LEAD = [];
  }

  function mergeUnique(base, extra) {
    var seen = Object.create(null);
    var out = [];
    var lists = [base || [], extra || []];
    for (var l = 0; l < lists.length; l++) {
      var arr = lists[l];
      for (var i = 0; i < arr.length; i++) {
        var item = arr[i];
        if (item && item.id && !seen[item.id]) {
          seen[item.id] = 1;
          out.push(item);
        }
      }
    }
    return out;
  }

  function loadRemainingShards(shards, skipColl) {
    if (fullPromise) return fullPromise;
    var skipMap = (typeof skipColl === 'object' && skipColl) ? skipColl : (skipColl ? (function(){ var o={}; o[skipColl]=1; return o; })() : {}); var keys = Object.keys(shards).filter(function (k) { return !skipMap[k]; });
    if (!keys.length) {
      fullLoaded = true;
      return Promise.resolve(window.LIB || []);
    }
    fullPromise = (async function () {
      var chunks = new Array(keys.length);
      var next = 0;
      async function worker() {
        while (next < keys.length) {
          var index = next++;
          var key = keys[index];
          if (collPromises[key]) {
            await collPromises[key];
            chunks[index] = [];
          } else {
            chunks[index] = await loadShard(shards[key], true);
          }
        }
      }
      await Promise.all([worker(), worker()]);
      var flat = [];
      chunks.forEach(function (arr) { if (arr && arr.length) flat = flat.concat(arr); });
      var merged = mergeUnique(window.LIB || [], flat);
      assignGlobals(merged);
      fullLoaded = true;
      document.documentElement.dataset.libraryFull = 'true';
      window.dispatchEvent(new CustomEvent('libraryfull', { detail: { items: merged, total: merged.length } }));
      return merged;
    })().catch(function (err) {
      console.warn('后台补全文献分片失败：', err);
      fullPromise = null;
      return window.LIB || [];
    });
    return fullPromise;
  }

  async function load() {
    var forceFallback = new URLSearchParams(location.search).get('data') === 'fallback';
    var shards = window.LIBRARY_SHARDS;
    if (!forceFallback && shards && window.fetch && window.DecompressionStream && window.Response && window.Blob) {
      try {
        var params = new URLSearchParams(location.search);
        var coll = params.get('coll');
        var hasFilter = !!(params.get('id') || params.get('q') || params.get('side') || params.get('cat') || params.get('type') || params.get('year'));
        var primaryColl = (coll && coll !== 'all' && shards[coll]) ? coll : null;
        if (primaryColl) {
          /* 单专题极速首屏：仅下载当前压缩分片 */
          var primary = await loadShard(shards[primaryColl], false);
          assignGlobals(primary);
          document.documentElement.dataset.libraryReady = 'true';
          document.documentElement.dataset.libraryPartial = 'true';
          window.dispatchEvent(new CustomEvent('libraryready', { detail: { total: primary.length, partial: true, coll: primaryColl } }));
          var idle = window.requestIdleCallback || function (cb) { return setTimeout(cb, 800); };
          idle(function () { loadRemainingShards(shards, primaryColl); }, { timeout: 1800 });
          return { partial: true, coll: primaryColl };
        }
        if (!hasFilter && shards['02'] && shards['01']) {
          /* 全部专题首屏：并行预载核心 02（官方政策与一揽子/里程碑）与 01（法律法规），确保学理置顶立刻可见 */
          var topPair = await Promise.all([loadShard(shards['02'], false), loadShard(shards['01'], false)]);
          var primaryPair = topPair[0].concat(topPair[1]);
          assignGlobals(primaryPair);
          document.documentElement.dataset.libraryReady = 'true';
          document.documentElement.dataset.libraryPartial = 'true';
          window.dispatchEvent(new CustomEvent('libraryready', { detail: { total: primaryPair.length, partial: true, coll: 'all' } }));
          var idleAll = window.requestIdleCallback || function (cb) { return setTimeout(cb, 400); };
          idleAll(function () { loadRemainingShards(shards, {'01': 1, '02': 1}); }, { timeout: 1200 });
          return { partial: true, coll: 'all' };
        }
        /* 全量模式：9 个分片通过 HTTP/2 并行下载（复用已缓存分片） */
        var allKeys = Object.keys(shards);
        var chunks = await Promise.all(allKeys.map(function (k) { return loadShard(shards[k], false); }));
        var merged = [];
        chunks.forEach(function (arr) { merged = merged.concat(arr); });
        assignGlobals(merged);
        fullLoaded = true;
        document.documentElement.dataset.libraryReady = 'true';
        document.documentElement.dataset.libraryFull = 'true';
        window.dispatchEvent(new CustomEvent('libraryready', { detail: { total: merged.length, partial: false } }));
        return { partial: false };
      } catch (error) {
        console.warn('分片文献包不可用，改用兼容数据源。', error);
      }
    }
    var sources = window.LIBRARY_FALLBACK || [];
    if (!sources.length) throw new Error('缺少兼容数据源');
    await Promise.all(sources.map(loadScript));
    assignGlobals(
      (window.LIB || []).concat(window.ERA || [], window.LONGTERM || [], window.LEAD || [], window.COUNTRY_EXT || [])
    );
    fullLoaded = true;
    document.documentElement.dataset.libraryReady = 'true';
    document.documentElement.dataset.libraryFull = 'true';
    return { partial: false };
  }


  var collPromises = {};
  function ensureColl(collKey) {
    if (fullLoaded) return Promise.resolve(window.LIB || []);
    if (!collKey || collKey === 'all') return ensureFull();
    var existing = window.LIB || [];
    for (var i = 0; i < existing.length; i++) {
      if (existing[i].coll === collKey) return Promise.resolve(existing);
    }
    var shards = window.LIBRARY_SHARDS;
    if (!shards || !shards[collKey]) return ensureFull();
    if (collPromises[collKey]) return collPromises[collKey];
    collPromises[collKey] = loadShard(shards[collKey], false).then(function (rows) {
      var merged = mergeUnique(window.LIB || [], rows);
      assignGlobals(merged);
      window.dispatchEvent(new CustomEvent('librarycoll', { detail: { coll: collKey, items: merged } }));
      return merged;
    });
    return collPromises[collKey];
  }

  function isFull() { return fullLoaded; }
  function ensureFull() {
    if (fullLoaded) return Promise.resolve(window.LIB || []);
    return fullPromise || Promise.resolve(window.LIB || []);
  }

  window.LibraryData = {
    load: load,
    loadScript: loadScript,
    isFull: isFull,
    ensureFull: ensureFull,
    ensureColl: ensureColl
  };
})();
