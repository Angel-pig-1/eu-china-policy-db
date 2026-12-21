/* CEA 中欧档案 — 轻量隐私友好访问统计采集器（无 Cookie，零外部依赖） */
(function () {
  'use strict';
  var STORE_KEY = 'cea-analytics-v1';
  var SID_KEY = 'cea-analytics-sid';
  var ENDPOINT_KEY = 'cea-analytics-endpoint';
  var MAX_EVENTS = 120;

  function todayStr(d) {
    var dt = d || new Date();
    return dt.getFullYear() + '-' + String(dt.getMonth() + 1).padStart(2, '0') + '-' + String(dt.getDate()).padStart(2, '0');
  }

  function getPageName() {
    var p = (location.pathname || '/').split('/').pop() || 'index.html';
    if (!p || p === '/') return 'index.html';
    return p;
  }

  function getDevice() {
    return window.matchMedia && window.matchMedia('(max-width: 768px)').matches ? 'mobile' : 'desktop';
  }

  function getSid() {
    try {
      var cur = sessionStorage.getItem(SID_KEY);
      if (cur) return cur;
      var rnd = (Date.now().toString(36) + Math.random().toString(36).slice(2, 10));
      sessionStorage.setItem(SID_KEY, rnd);
      return rnd;
    } catch (e) {
      return 'ephemeral-' + Date.now().toString(36);
    }
  }

  function readStore() {
    try {
      var raw = localStorage.getItem(STORE_KEY);
      if (raw) {
        var parsed = JSON.parse(raw);
        if (parsed && typeof parsed === 'object') return parsed;
      }
    } catch (e) { /* ignore */ }
    return {
      pv: 0,
      sessions: {},
      days: {},
      pages: {},
      colls: {},
      queries: {},
      pdfs: {},
      devices: { desktop: 0, mobile: 0 },
      searches: 0,
      pdfOpens: 0,
      exports: 0,
      events: []
    };
  }

  function writeStore(st) {
    try {
      // Keep only latest 60 unique days to bound storage size
      var dKeys = Object.keys(st.days).sort();
      if (dKeys.length > 60) dKeys.slice(0, dKeys.length - 60).forEach(function (k) { delete st.days[k]; });
      var sKeys = Object.keys(st.sessions);
      if (sKeys.length > 500) sKeys.slice(0, sKeys.length - 500).forEach(function (k) { delete st.sessions[k]; });
      if (st.events.length > MAX_EVENTS) st.events = st.events.slice(-MAX_EVENTS);
      localStorage.setItem(STORE_KEY, JSON.stringify(st));
    } catch (e) { /* storage quota optional */ }
  }

  function getEndpoint() {
    if (window.CEA_ANALYTICS_ENDPOINT) return String(window.CEA_ANALYTICS_ENDPOINT).replace(/\/+$/, '');
    try {
      var saved = localStorage.getItem(ENDPOINT_KEY);
      if (saved) return saved.replace(/\/+$/, '');
    } catch (e) { /* ignore */ }
    return '';
  }

  function sendRemote(payload) {
    var ep = getEndpoint();
    if (!ep) return;
    var url = ep + '/collect';
    var body = JSON.stringify(payload);
    try {
      if (navigator.sendBeacon) {
        var blob = new Blob([body], { type: 'application/json' });
        if (navigator.sendBeacon(url, blob)) return;
      }
      fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: body, keepalive: true, mode: 'cors' }).catch(function () {});
    } catch (e) { /* silent */ }
  }

  function inc(map, key) {
    if (!key) return;
    var k = String(key).trim().slice(0, 120);
    if (!k) return;
    map[k] = (map[k] || 0) + 1;
  }

  function track(type, extra) {
    extra = extra || {};
    var page = extra.page || getPageName();
    if (page === 'analytics.html') return; // Do not pollute stats with admin page views
    var day = todayStr();
    var device = getDevice();
    var sid = getSid();
    var coll = extra.coll || '';
    var label = extra.label ? String(extra.label).trim().slice(0, 120) : '';

    var st = readStore();
    if (type === 'pv') {
      st.pv = (st.pv || 0) + 1;
      st.sessions[sid] = day;
      st.days[day] = (st.days[day] || 0) + 1;
      inc(st.pages, page);
      st.devices[device] = (st.devices[device] || 0) + 1;
      if (coll && coll !== 'all') inc(st.colls, coll);
    } else if (type === 'coll') {
      if (coll && coll !== 'all') inc(st.colls, coll);
    } else if (type === 'search') {
      st.searches = (st.searches || 0) + 1;
      if (label) inc(st.queries, label);
    } else if (type === 'pdf') {
      st.pdfOpens = (st.pdfOpens || 0) + 1;
      if (label) inc(st.pdfs, label);
    } else if (type === 'export') {
      st.exports = (st.exports || 0) + 1;
    }

    st.events.push({
      ts: Date.now(),
      day: day,
      type: type,
      page: page,
      coll: coll,
      label: label,
      device: device
    });
    writeStore(st);

    sendRemote({
      ts: Date.now(),
      day: day,
      type: type,
      page: page,
      coll: coll,
      label: label,
      device: device,
      sid: sid
    });
  }

  function autoWire() {
    var params = new URLSearchParams(location.search);
    var page = getPageName();
    var coll = params.get('coll') || '';
    track('pv', { page: page, coll: coll });

    var initialQ = (params.get('q') || '').trim();
    if (initialQ) track('search', { page: page, label: initialQ });

    var lastQ = initialQ;
    var qTimer = null;
    document.addEventListener('input', function (ev) {
      var el = ev.target;
      if (!el || el.id !== 'f-q') return;
      clearTimeout(qTimer);
      qTimer = setTimeout(function () {
        var val = (el.value || '').trim();
        if (val && val !== lastQ) {
          lastQ = val;
          track('search', { page: page, label: val });
        }
      }, 900);
    }, true);

    document.addEventListener('change', function (ev) {
      var el = ev.target;
      if (el && el.id === 'f-coll' && el.value && el.value !== 'all') {
        track('coll', { page: page, coll: el.value });
      }
    }, true);

    document.addEventListener('click', function (ev) {
      var link = ev.target && ev.target.closest ? ev.target.closest('a[href], button') : null;
      if (!link) return;
      if (link.id === 'btn-csv') {
        track('export', { page: page, label: page });
        return;
      }
      var href = link.getAttribute('href') || '';
      if (/\.pdf(?:[?#]|$)/i.test(href) || /releases\/download\//i.test(href)) {
        var titleEl = document.getElementById('detail-title');
        var lbl = (titleEl && titleEl.textContent.trim()) || href.split('/').pop();
        track('pdf', { page: page, label: lbl });
      } else if (link.getAttribute('role') === 'tab' && /原始/.test(link.textContent || '')) {
        var tEl = document.getElementById('detail-title');
        if (tEl && tEl.textContent.trim()) track('pdf', { page: page, label: tEl.textContent.trim() });
      }
    }, true);
  }

  window.CEATelemetry = {
    track: track,
    readLocal: readStore,
    storeKey: STORE_KEY,
    endpointKey: ENDPOINT_KEY
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', autoWire, { once: true });
  } else {
    autoWire();
  }
})();
