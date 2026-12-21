/* 数据总览消费预计算摘要，图表仍链接到完整检索。 */
(function () {
  'use strict';
  var esc = Site.escapeHTML;
  var summary = typeof ARCHIVE_SUMMARY !== 'undefined' ? ARCHIVE_SUMMARY : null;
  if (!summary) return;
  var policies = summary.policies;
  var nPol = policies.total, nEU = policies.EU, nCN = policies.CN, nINTL = policies.INTL || Math.max(0, nPol - nEU - nCN), nLib = summary.library.total;

  Site.initHeader('stats');
  Site.initFooter({
    stats: '政策 ' + nPol + ' 条（EU ' + nEU + ' / CN ' + nCN + (nINTL ? ' / INTL ' + nINTL : '') + '）· 文献 ' + nLib + ' 条',
    latestYear: summary.latestDate
  });
  document.getElementById('stats-asof').textContent = '资料日期截至 ' + summary.latestDate + (nINTL ? ' · 含 EU ' + nEU + ' / CN ' + nCN + ' / INTL ' + nINTL + '（文献共 ' + nLib + ' 条）' : '');
  document.getElementById('stats-grid').innerHTML = [
    { num: nPol, lbl: '政策总数' }, { num: nEU, lbl: 'EU 政策' },
    { num: nCN, lbl: 'CN 政策' }, { num: nINTL, lbl: '多边 / INTL' }
  ].map(function (s) {
    return '<div class="metric-cell"><div class="num">' + esc(String(s.num)) + '</div><div class="lbl">' + esc(s.lbl) + '</div></div>';
  }).join('');

  var maxV = Math.max(1, Math.max.apply(null, policies.years.map(function (d) { return Math.max(d.EU, d.CN); })));
  document.getElementById('diverging-chart').innerHTML = policies.years.map(function (d) {
    return '<div class="diverging-row"><span class="y-label">' + esc(d.year) + '</span>' +
      '<span class="dv-count cn">' + d.CN + '</span>' +
      '<span class="dv-track cn"><a class="dv-link" href="policies.html?year=' + esc(d.year) + '&side=CN" aria-label="' + esc(d.year) + ' 年 CN 政策 ' + d.CN + ' 条">' +
        '<span class="dv-bar cn' + (d.CN ? '' : ' is-zero') + '" style="width:' + (d.CN / maxV * 100).toFixed(1) + '%"></span></a></span>' +
      '<span class="dv-track"><a class="dv-link" href="policies.html?year=' + esc(d.year) + '&side=EU" aria-label="' + esc(d.year) + ' 年 EU 政策 ' + d.EU + ' 条">' +
        '<span class="dv-bar' + (d.EU ? '' : ' is-zero') + '" style="width:' + (d.EU / maxV * 100).toFixed(1) + '%"></span></a></span>' +
      '<span class="dv-count eu">' + d.EU + '</span></div>';
  }).join('') + '<div class="diverging-axis"><span></span><span class="axis-mid">CN ← 数量 → EU</span><span></span></div>';

  var R = 64, CIRC = 2 * Math.PI * R;
  var euLen = CIRC * (nPol ? nEU / nPol : 0);
  var cnLen = CIRC * (nPol ? nCN / nPol : 0);
  var intlLen = Math.max(0, CIRC - euLen - cnLen);
  document.getElementById('donut').innerHTML =
    '<svg class="donut-svg" viewBox="0 0 168 168" role="img" aria-label="EU、CN 与 INTL 政策占比环图">' +
      '<circle cx="84" cy="84" r="' + R + '" fill="none" stroke="var(--stats-eu)" stroke-width="20" stroke-opacity="0.82" stroke-dasharray="' + euLen.toFixed(1) + ' ' + (CIRC - euLen).toFixed(1) + '" stroke-dashoffset="' + (CIRC / 4).toFixed(1) + '" transform="rotate(-90 84 84)"/>' +
      '<circle cx="84" cy="84" r="' + R + '" fill="none" stroke="var(--stats-cn)" stroke-width="20" stroke-opacity="0.82" stroke-dasharray="' + cnLen.toFixed(1) + ' ' + (CIRC - cnLen).toFixed(1) + '" stroke-dashoffset="' + (CIRC / 4 - euLen).toFixed(1) + '" transform="rotate(-90 84 84)"/>' +
      (nINTL ? '<circle cx="84" cy="84" r="' + R + '" fill="none" stroke="#64748b" stroke-width="20" stroke-opacity="0.72" stroke-dasharray="' + intlLen.toFixed(1) + ' ' + (CIRC - intlLen).toFixed(1) + '" stroke-dashoffset="' + (CIRC / 4 - euLen - cnLen).toFixed(1) + '" transform="rotate(-90 84 84)"/>' : '') +
      '<text x="84" y="80" text-anchor="middle" font-size="22" font-weight="700" fill="var(--ink)" font-family="var(--sans)">' + nPol + '</text>' +
      '<text x="84" y="100" text-anchor="middle" font-size="11" font-weight="600" fill="var(--muted)" font-family="var(--sans)">政策总数</text></svg>' +
    '<div class="donut-legend"><a href="policies.html?side=EU"><span class="dot eu"></span>EU<span class="cnt">' + nEU + ' 条</span></a>' +
      '<a href="policies.html?side=CN"><span class="dot cn"></span>CN<span class="cnt">' + nCN + ' 条</span></a>' +
      (nINTL ? '<a href="policies.html?side=INTL"><span class="dot" style="background:#64748b"></span>INTL<span class="cnt">' + nINTL + ' 条</span></a>' : '') + '</div>';

  function rankHTML(list) {
    var max = list.length ? list[0].count : 1;
    return list.map(function (r) {
      return '<a class="rank-row neutral" href="policies.html?q=' + encodeURIComponent(r.name) + '" aria-label="检索 ' + esc(r.name) + '，共 ' + r.count + ' 条">' +
        '<span class="rank-label" title="' + esc(r.name) + '">' + esc(r.name) + '</span>' +
        '<span class="rank-bar-track"><span class="rank-bar" style="width:' + (r.count / max * 100).toFixed(1) + '%"></span></span>' +
        '<span class="rank-count">' + r.count + '</span></a>';
    }).join('');
  }
  document.getElementById('framings-rank').innerHTML = rankHTML(summary.framings);
  document.getElementById('industries-rank').innerHTML = rankHTML(summary.industries);

  var seenLatest6 = {};
  var uniqueLatest6 = summary.latest6.filter(function (d) {
    var k = d.date + '|' + d.title;
    if (seenLatest6[k]) return false;
    seenLatest6[k] = true;
    return true;
  });
  document.getElementById('latest6').innerHTML = uniqueLatest6.map(function (d) {
    var badgeClass = d.side === 'EU' ? 'badge-eu' : d.side === 'CN' ? 'badge-cn' : 'badge-src';
    return '<a class="compact-item" href="' + d.page + '.html?id=' + encodeURIComponent(d.id) + '">' +
      '<span class="ci-date">' + esc(Site.formatDate(d.date)) + '</span>' +
      '<span class="badge ' + badgeClass + '" style="flex-shrink:0">' + esc(d.side) + '</span>' +
      '<span class="ci-title">' + esc(d.title) + '</span></a>';
  }).join('');
})();
