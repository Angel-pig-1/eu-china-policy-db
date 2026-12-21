(function () {
  'use strict';
  var esc = Site.escapeHTML;
  var STORE_KEY = 'cea-analytics-v1';
  var EP_KEY = 'cea-analytics-endpoint';
  var TOKEN_KEY = 'cea-analytics-token';
  var PAGE_NAMES = {
    'index.html': '首页',
    'policies.html': '政策库',
    'library.html': '文献库',
    'stats.html': '数据总览'
  };
  var COLL_NAMES = {
    '01': '01 法律法规与条约',
    '02': '02 官方政策文件',
    '03': '03 会议公报与纪要',
    '04': '04 领导讲话与声明',
    '05': '05 中文学术论文',
    '06': '06 外语学术论文',
    '07': '07 智库报告与社会评论',
    '08': '08 法律实务与案例资料',
    '09': '09 公开数据与索引'
  };
  var TYPE_LABELS = {
    pv: '页面浏览',
    coll: '专题切换',
    search: '站内检索',
    pdf: 'PDF 打开/下载',
    export: '导出 CSV'
  };

  var currentMode = 'local';
  var lastData = null;

  function todayStr(offsetDays) {
    var d = new Date();
    d.setDate(d.getDate() + (offsetDays || 0));
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }

  function loadLocalData() {
    var raw = {};
    try { raw = JSON.parse(localStorage.getItem(STORE_KEY) || '{}') || {}; } catch (e) { raw = {}; }
    var today = todayStr(0);
    var days = raw.days || {};
    var trend = [];
    for (var i = -13; i <= 0; i++) {
      var k = todayStr(i);
      trend.push({ day: k, count: days[k] || 0 });
    }
    return {
      source: 'local',
      pv: raw.pv || 0,
      uv: Object.keys(raw.sessions || {}).length,
      todayPv: days[today] || 0,
      searches: raw.searches || 0,
      pdfOpens: raw.pdfOpens || 0,
      exports: raw.exports || 0,
      trend: trend,
      pages: raw.pages || {},
      colls: raw.colls || {},
      queries: raw.queries || {},
      pdfs: raw.pdfs || {},
      devices: raw.devices || { desktop: 0, mobile: 0 },
      events: (raw.events || []).slice().reverse().slice(0, 50)
    };
  }

  async function loadCloudData() {
    var ep = (document.getElementById('an-endpoint').value || '').trim().replace(/\/+$/, '');
    var token = (document.getElementById('an-token').value || '').trim();
    if (!ep) throw new Error('请先填写 Cloudflare Worker 统计端点 URL');
    localStorage.setItem(EP_KEY, ep);
    if (token) localStorage.setItem(TOKEN_KEY, token);
    var headers = {};
    if (token) headers['Authorization'] = 'Bearer ' + token;
    var res = await fetch(ep + '/stats', { headers: headers });
    if (!res.ok) throw new Error('云端接口返回 ' + res.status + '（请检查 URL 或管理令牌）');
    var data = await res.json();
    data.source = 'cloud';
    return data;
  }

  function mapToSorted(obj, labelFn) {
    return Object.keys(obj || {}).map(function (k) {
      return { key: k, label: labelFn ? labelFn(k) : k, count: obj[k] || 0 };
    }).sort(function (a, b) { return b.count - a.count; });
  }

  function renderRankList(elId, items, emptyText) {
    var el = document.getElementById(elId);
    if (!items.length) {
      el.innerHTML = '<p class="an-empty">' + esc(emptyText) + '</p>';
      return;
    }
    var max = Math.max(1, items[0].count);
    el.innerHTML = items.map(function (item) {
      return '<div class="rank-row neutral">' +
        '<span class="rank-label" title="' + esc(item.label) + '">' + esc(item.label) + '</span>' +
        '<span class="rank-bar-track"><span class="rank-bar" style="width:' + (item.count / max * 100).toFixed(1) + '%"></span></span>' +
        '<span class="rank-count">' + item.count + '</span></div>';
    }).join('');
  }

  function renderTrend(trend) {
    var el = document.getElementById('an-trend');
    if (!trend || !trend.length) {
      el.innerHTML = '<p class="an-empty">暂无趋势数据</p>';
      return;
    }
    var max = Math.max(1, Math.max.apply(null, trend.map(function (t) { return t.count || 0; })));
    el.innerHTML = '<div class="an-trend-bars">' + trend.map(function (t) {
      var pct = Math.max(t.count ? 6 : 1, Math.round((t.count / max) * 100));
      var shortDate = String(t.day || '').slice(5);
      return '<div class="an-trend-col" title="' + esc(t.day + '：' + t.count + ' 次浏览') + '">' +
        '<span class="an-trend-val">' + (t.count || 0) + '</span>' +
        '<div class="an-trend-track"><div class="an-trend-bar" style="height:' + pct + '%"></div></div>' +
        '<span class="an-trend-lbl">' + esc(shortDate) + '</span></div>';
    }).join('') + '</div>';
  }

  function renderEvents(events) {
    var tbody = document.getElementById('an-events-body');
    if (!events || !events.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="an-empty">暂无访问流水。先在首页、政策库、文献库浏览或检索几下再回来刷新即可看到真实数据。</td></tr>';
      return;
    }
    tbody.innerHTML = events.map(function (ev) {
      var dt = ev.ts ? new Date(ev.ts) : null;
      var timeStr = dt ? (String(dt.getMonth() + 1).padStart(2, '0') + '-' + String(dt.getDate()).padStart(2, '0') + ' ' + String(dt.getHours()).padStart(2, '0') + ':' + String(dt.getMinutes()).padStart(2, '0') + ':' + String(dt.getSeconds()).padStart(2, '0')) : (ev.day || '—');
      var detail = ev.label || (ev.coll ? (COLL_NAMES[ev.coll] || ev.coll) : '—');
      return '<tr>' +
        '<td class="an-mono">' + esc(timeStr) + '</td>' +
        '<td><span class="badge ' + (ev.type === 'pdf' ? 'badge-cn' : ev.type === 'search' ? 'badge-eu' : 'badge-src') + '">' + esc(TYPE_LABELS[ev.type] || ev.type) + '</span></td>' +
        '<td>' + esc(PAGE_NAMES[ev.page] || ev.page || '—') + '</td>' +
        '<td class="an-detail-cell" title="' + esc(detail) + '">' + esc(detail) + '</td>' +
        '<td>' + (ev.device === 'mobile' ? '移动端' : '桌面端') + '</td></tr>';
    }).join('');
  }

  function render(data) {
    lastData = data;
    document.getElementById('an-status').textContent =
      data.source === 'cloud' ? '数据来源：云端全国汇总（Cloudflare Worker + D1）' : '数据来源：当前浏览器本地实时统计（接入云端端点后可查看全国全量访客）';

    document.getElementById('an-kpis').innerHTML = [
      { num: data.pv, lbl: '总浏览量（PV）' },
      { num: data.uv, lbl: '独立会话（UV）' },
      { num: data.todayPv, lbl: '今日访问' },
      { num: data.searches, lbl: '站内检索' },
      { num: data.pdfOpens, lbl: 'PDF 打开/下载' }
    ].map(function (k) {
      return '<div class="metric-cell"><div class="num">' + esc(String(k.num)) + '</div><div class="lbl">' + esc(k.lbl) + '</div></div>';
    }).join('');

    renderTrend(data.trend);
    renderRankList('an-pages', mapToSorted(data.pages, function (k) { return PAGE_NAMES[k] || k; }), '暂无页面浏览记录');
    renderRankList('an-colls', mapToSorted(data.colls, function (k) { return COLL_NAMES[k] || k; }), '暂无专题访问记录');
    renderRankList('an-queries', mapToSorted(data.queries).slice(0, 12), '暂无检索关键词记录');
    renderRankList('an-pdfs', mapToSorted(data.pdfs).slice(0, 10), '暂无 PDF 打开/下载记录');

    var dDesk = (data.devices && data.devices.desktop) || 0;
    var dMob = (data.devices && data.devices.mobile) || 0;
    var dTot = Math.max(1, dDesk + dMob);
    document.getElementById('an-devices').innerHTML =
      '<div class="an-dev-row"><span>桌面端</span><strong>' + dDesk + '（' + Math.round(dDesk / dTot * 100) + '%）</strong></div>' +
      '<div class="an-dev-track"><span style="width:' + (dDesk / dTot * 100).toFixed(1) + '%;background:#173f63"></span></div>' +
      '<div class="an-dev-row" style="margin-top:14px"><span>移动端</span><strong>' + dMob + '（' + Math.round(dMob / dTot * 100) + '%）</strong></div>' +
      '<div class="an-dev-track"><span style="width:' + (dMob / dTot * 100).toFixed(1) + '%;background:#c19a46"></span></div>' +
      '<div class="an-dev-row" style="margin-top:16px;padding-top:12px;border-top:1px solid #d9e0e6"><span>CSV 导出次数</span><strong>' + (data.exports || 0) + '</strong></div>';

    renderEvents(data.events);
  }

  async function refresh() {
    if (currentMode === 'cloud') {
      try {
        render(await loadCloudData());
      } catch (err) {
        Site.toast(err.message);
        document.getElementById('an-status').textContent = '云端加载失败：' + err.message;
      }
    } else {
      render(loadLocalData());
    }
  }

  Site.initHeader('analytics');
  Site.initFooter();

  try {
    document.getElementById('an-endpoint').value = localStorage.getItem(EP_KEY) || '';
    document.getElementById('an-token').value = localStorage.getItem(TOKEN_KEY) || '';
  } catch (e) { /* ignore */ }

  document.querySelectorAll('#an-mode button').forEach(function (btn) {
    btn.addEventListener('click', function () {
      currentMode = btn.dataset.mode;
      document.querySelectorAll('#an-mode button').forEach(function (b) {
        b.setAttribute('aria-pressed', b === btn ? 'true' : 'false');
      });
      document.getElementById('an-cloud-bar').hidden = currentMode !== 'cloud';
      refresh();
    });
  });

  document.getElementById('an-refresh').addEventListener('click', refresh);
  document.getElementById('an-connect').addEventListener('click', function () {
    currentMode = 'cloud';
    refresh();
  });
  document.getElementById('an-clear').addEventListener('click', function () {
    if (!confirm('确认清空当前浏览器的本地测试统计数据？（不影响云端数据）')) return;
    localStorage.removeItem(STORE_KEY);
    Site.toast('已清空本地统计数据');
    refresh();
  });
  document.getElementById('an-export-json').addEventListener('click', function () {
    if (!lastData) return;
    var blob = new Blob([JSON.stringify(lastData, null, 2)], { type: 'application/json;charset=utf-8' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = 'cea-analytics-' + Site.todayStamp() + '.json';
    a.click();
    setTimeout(function () { URL.revokeObjectURL(url); }, 200);
  });
  document.getElementById('an-export-csv').addEventListener('click', function () {
    if (!lastData || !lastData.events) return;
    Site.downloadCSV(
      'cea-analytics-events-' + Site.todayStamp() + '.csv',
      ['日期', '时间戳', '类型', '页面', '专题', '详情', '设备'],
      lastData.events.map(function (ev) {
        return [ev.day || '', ev.ts || '', TYPE_LABELS[ev.type] || ev.type, PAGE_NAMES[ev.page] || ev.page, ev.coll || '', ev.label || '', ev.device || ''];
      })
    );
  });

  refresh();
})();
