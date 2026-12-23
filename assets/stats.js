/* 中欧关系官方权威数据可视化（人民币 + 欧元双口径） */
(function () {
  'use strict';
  var esc = Site.escapeHTML;

  Site.initHeader('stats');
  Site.initFooter();

  /* 1. 核心 KPI（中国海关 / Eurostat / 欧委会 / 外交部 / 国家移民管理局） */
  var KPIS = [
    { num: '¥5.93万亿 / €770.8B', lbl: '2025 货物贸易总额 · 海关 / Eurostat' },
    { num: '¥2.49万亿 / €319.1B', lbl: '双向 FDI 存量 · 欧委会' },
    { num: '25 届', lbl: '中欧领导人会晤 · 外交部' },
    { num: '3,008 万', lbl: '2025 免签入境人次 · 移民局' }
  ];
  document.getElementById('stats-kpi-grid').innerHTML = KPIS.map(function (k) {
    return '<div class="metric-cell"><div class="num">' + esc(k.num) + '</div><div class="lbl">' + esc(k.lbl) + '</div></div>';
  }).join('');

  /* 2. 中欧货物贸易 2020–2025（Eurostat 十亿欧元 / 中国海关 万亿人民币） */
  var TRADE = {
    eurostat: {
      prefix: '€',
      suffix: 'B',
      max: 680,
      ticks: [0, 200, 400, 600],
      aLabel: '欧盟自华进口',
      bLabel: '欧盟对华出口',
      rows: [
        { y: '2020', a: 383.5, b: 202.5, total: 586.0 },
        { y: '2021', a: 472.0, b: 223.0, total: 695.0 },
        { y: '2022', a: 626.0, b: 230.0, total: 856.0 },
        { y: '2023', a: 514.8, b: 223.6, total: 738.4 },
        { y: '2024', a: 522.0, b: 210.0, total: 732.0 },
        { y: '2025', a: 571.3, b: 199.5, total: 770.8 }
      ]
    },
    customs: {
      prefix: '¥',
      suffix: '万亿',
      max: 4.5,
      ticks: [0, 1.5, 3.0, 4.5],
      aLabel: '中国对欧出口',
      bLabel: '中国自欧进口',
      rows: [
        { y: '2020', a: 2.70, b: 1.79, total: 4.49 },
        { y: '2021', a: 3.35, b: 2.00, total: 5.35 },
        { y: '2022', a: 3.74, b: 1.91, total: 5.65 },
        { y: '2023', a: 3.52, b: 1.99, total: 5.51 },
        { y: '2024', a: 3.70, b: 1.95, total: 5.65 },
        { y: '2025', a: 3.94, b: 1.99, total: 5.93 }
      ]
    }
  };

  function renderTrade(key) {
    var cfg = TRADE[key] || TRADE.eurostat;
    var p = cfg.prefix, s = cfg.suffix;
    document.getElementById('trade-legend').innerHTML =
      '<span class="legend-item"><span class="legend-swatch eu"></span>' + esc(cfg.aLabel) + '</span>' +
      '<span class="legend-item"><span class="legend-swatch cn"></span>' + esc(cfg.bLabel) + '</span>' +
      '<span class="legend-item"><span class="legend-swatch total"></span>双边总额</span>';

    var W = 760, H = 264, padL = 54, padR = 20, padT = 26, padB = 34;
    var plotW = W - padL - padR, plotH = H - padT - padB;
    var step = plotW / cfg.rows.length;
    var barW = Math.min(34, step * 0.28);
    var dec = key === 'customs' ? 2 : 0;

    var gridLines = cfg.ticks.map(function (v) {
      var y = padT + plotH - (v / cfg.max) * plotH;
      return '<line x1="' + padL + '" y1="' + y.toFixed(1) + '" x2="' + (W - padR) + '" y2="' + y.toFixed(1) + '" stroke="#dde4ec" stroke-width="1"/>' +
        '<text x="' + (padL - 8) + '" y="' + (y + 4).toFixed(1) + '" text-anchor="end" font-size="11" fill="#5b6b7c">' + p + v + s + '</text>';
    }).join('');

    var bars = cfg.rows.map(function (d, i) {
      var cx = padL + step * (i + 0.5);
      var hA = (d.a / cfg.max) * plotH;
      var hB = (d.b / cfg.max) * plotH;
      var yA = padT + plotH - hA;
      var yB = padT + plotH - hB;
      var xA = cx - barW - 3;
      var xB = cx + 3;
      return '<g class="stats-bar-group">' +
        '<rect x="' + xA.toFixed(1) + '" y="' + yA.toFixed(1) + '" width="' + barW.toFixed(1) + '" height="' + hA.toFixed(1) + '" fill="#111c24"><title>' + d.y + ' ' + cfg.aLabel + ': ' + p + d.a + s + '</title></rect>' +
        '<text x="' + (xA + barW / 2).toFixed(1) + '" y="' + (yA - 6).toFixed(1) + '" text-anchor="middle" font-size="10.5" font-weight="600" fill="#111c24">' + d.a.toFixed(dec) + '</text>' +
        '<rect x="' + xB.toFixed(1) + '" y="' + yB.toFixed(1) + '" width="' + barW.toFixed(1) + '" height="' + hB.toFixed(1) + '" fill="#d4a843"><title>' + d.y + ' ' + cfg.bLabel + ': ' + p + d.b + s + '</title></rect>' +
        '<text x="' + (xB + barW / 2).toFixed(1) + '" y="' + (yB - 6).toFixed(1) + '" text-anchor="middle" font-size="10.5" font-weight="600" fill="#8a6520">' + d.b.toFixed(dec) + '</text>' +
        '<text x="' + cx.toFixed(1) + '" y="' + (H - 12) + '" text-anchor="middle" font-size="12" font-weight="700" fill="#111c24">' + esc(d.y) + '</text>' +
        '<text x="' + cx.toFixed(1) + '" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="#1f6193">' + p + d.total.toFixed(key === 'customs' ? 2 : 1) + s + '</text>' +
      '</g>';
    }).join('');

    document.getElementById('trade-chart').innerHTML =
      '<svg class="stats-svg" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="2020至2025年中欧货物贸易柱状图">' +
        gridLines + bars +
      '</svg>';
  }

  renderTrade('eurostat');
  document.querySelectorAll('[data-trade-src]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var src = btn.getAttribute('data-trade-src');
      document.querySelectorAll('[data-trade-src]').forEach(function (b) {
        var active = b === btn;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-selected', active ? 'true' : 'false');
      });
      renderTrade(src);
    });
  });

  /* 3. 双向直接投资（人民币 + 欧元） */
  document.getElementById('invest-viz').innerHTML =
    '<div class="invest-stack">' +
      '<div class="invest-row">' +
        '<div class="invest-meta"><span>欧盟对华 FDI 存量</span><strong>¥1.87 万亿 · €239.3B</strong></div>' +
        '<div class="invest-track"><span class="invest-fill is-eu" style="width:75%"></span></div>' +
      '</div>' +
      '<div class="invest-row">' +
        '<div class="invest-meta"><span>中国对欧 FDI 存量</span><strong>¥6,220 亿 · €79.8B</strong></div>' +
        '<div class="invest-track"><span class="invest-fill is-cn" style="width:25%"></span></div>' +
      '</div>' +
    '</div>' +
    '<div class="invest-split">' +
      '<div class="invest-card"><span class="invest-num">¥1,310 亿 / €16.8B</span><span class="invest-lbl">2025 中国对欧投资（+67%）</span></div>' +
      '<div class="invest-card"><span class="invest-num">¥694 亿 / €8.9B</span><span class="invest-lbl">2025 绿地投资</span></div>' +
      '<div class="invest-card"><span class="invest-num">¥616 亿 / €7.9B</span><span class="invest-lbl">2025 并购投资</span></div>' +
    '</div>';

  /* 4. 核心对话机制 */
  var DIALOGUES = [
    { name: '中欧领导人会晤', tag: '第 25 届', pct: 100, q: '领导人会晤' },
    { name: '高级别战略对话', tag: '第 13 轮', pct: 86, q: '战略对话' },
    { name: '经贸高层对话（HLED）', tag: '经贸', pct: 82, q: '经贸' },
    { name: '环境与气候高层对话', tag: '气候', pct: 76, q: '气候' },
    { name: '科技合作联委会', tag: '第 16 次', pct: 70, q: '科技' }
  ];
  document.getElementById('dialogue-rank').innerHTML = DIALOGUES.map(function (d) {
    return '<a class="rank-row neutral" href="policies.html?q=' + encodeURIComponent(d.q) + '">' +
      '<span class="rank-label">' + esc(d.name) + '</span>' +
      '<span class="rank-bar-track"><span class="rank-bar" style="width:' + d.pct + '%"></span></span>' +
      '<span class="rank-count">' + esc(d.tag) + '</span></a>';
  }).join('');

  /* 5. 政治与外交交流（锐利建筑网格风格） */
  var DIPLOMACY = [
    { date: '2025.07', title: '第 25 次中欧领导人会晤', tag: '峰会' },
    { date: '2025.07', title: '第 13 轮中欧高级别战略对话', tag: '外交' },
    { date: '2025.05', title: '中欧建交 50 周年', tag: '1975—2025' },
    { date: '2024.10', title: '第 16 次中欧科技合作联委会', tag: '科技' },
    { date: '2023.12', title: '第 24 次中欧领导人会晤（北京）', tag: '峰会' }
  ];
  document.getElementById('diplomacy-timeline').innerHTML = DIPLOMACY.map(function (d) {
    return '<div class="stats-tl-item">' +
      '<span class="stats-tl-date">' + esc(d.date) + '</span>' +
      '<span class="stats-tl-title">' + esc(d.title) + '</span>' +
      '<span class="stats-tl-tag">' + esc(d.tag) + '</span>' +
    '</div>';
  }).join('');

  /* 6. 文化与人文交流（深色高对比模块化区块） */
  var CULTURE = [
    { num: '1.545 亿', lbl: '2025 中国入境游客（+17.1%）' },
    { num: '3,008 万', lbl: '2025 免签入境外国人（+49.5%）' },
    { num: '¥9,400 亿 / €1,210 亿', lbl: '2025 入境旅游消费（+39.2%）' },
    { num: '240 小时', lbl: '过境免签政策' },
    { num: '2025.07', lbl: '中欧青年科学家交流计划' },
    { num: '32 国', lbl: '欧洲国家开放研究覆盖' }
  ];
  document.getElementById('culture-grid').innerHTML = CULTURE.map(function (c) {
    return '<div class="culture-card"><span class="culture-num">' + esc(c.num) + '</span><span class="culture-lbl">' + esc(c.lbl) + '</span></div>';
  }).join('');
})();
