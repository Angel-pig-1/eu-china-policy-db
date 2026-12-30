(function () {
  'use strict';
  var preview = window.LIBRARY_PREVIEW;
  if (!preview) return;
  var params = new URLSearchParams(location.search);
  var coll = params.get('coll') || 'all';
  if (params.get('q') || params.get('id') || params.get('side') || params.get('cat') || params.get('type') || params.get('year')) return;
  if (coll !== 'all' && !preview.collections[coll]) return;
  var esc = Site.escapeHTML;
  var groups = coll === 'all' ? Object.keys(preview.collections).sort() : [coll];
  var rows = [];
  groups.forEach(function (key) { rows = rows.concat(preview.collections[key].rows); });
  if (coll === 'all') {
    rows.sort(function (a, b) {
      var sa = a.displayRank || (a.coll === '01' ? 89 : 70), sb = b.displayRank || (b.coll === '01' ? 89 : 70);
      if (sb !== sa) return sb - sa;
      var da = String(a.date || ''), db = String(b.date || '');
      return da < db ? 1 : (da > db ? -1 : 0);
    });
    rows = rows.slice(0, 24);
  }
  var count = coll === 'all' ? preview.total : preview.collections[coll].count;
  var list = document.getElementById('result-list');
  document.getElementById('result-count').textContent = '结果 ' + count + ' / ' + preview.total + ' 条';
  if (coll !== 'all') {
    document.getElementById('chip-row').innerHTML = '<span class="filter-chip"><span class="filter-chip-label">专题：' + esc(coll + ' ' + preview.collections[coll].name) + '</span></span>';
  }
  list.setAttribute('aria-busy', 'true');
  var collSelect = document.getElementById('f-coll');
  collSelect.innerHTML = '<option value="all">全部专题</option>' + Object.keys(preview.collections).sort().map(function (key) {
    var c = preview.collections[key];
    return '<option value="' + esc(key) + '"' + (key === coll ? ' selected' : '') + '>' + esc(key + ' ' + c.name + '（' + c.count + '）') + '</option>';
  }).join('');
  ['f-cat', 'f-type', 'f-year'].forEach(function (id) { document.getElementById(id).innerHTML = '<option value="all">全部</option>'; });
  document.getElementById('f-sort').innerHTML = '<option value="topic">学理层级 · 重要性（推荐）</option>';
  collSelect.addEventListener('change', function () {
    if (window.LIBRARY_SHELL_ACTIVE) location.href = 'library.html' + (collSelect.value === 'all' ? '' : '?coll=' + encodeURIComponent(collSelect.value));
  });
  list.innerHTML = rows.map(function (d, index) {
    var sideClass = d.side === 'EU' ? 'badge-eu' : d.side === 'CN' ? 'badge-cn' : 'badge-src';
    return '<li><a class="result-row" data-preview-id="' + esc(d.id) + '" href="?coll=' + esc(coll) + '&id=' + encodeURIComponent(d.id) + '">' +
      '<span class="row-num">' + String(index + 1).padStart(3, '0') + '</span><span class="row-main">' +
      '<span class="row-meta"><span class="badge ' + sideClass + '">' + esc(d.side) + '</span>' +
      '<span class="badge badge-src">' + esc(d.coll + ' ' + d.collName) + '</span>' +
      '<span class="badge badge-fmt">' + esc(String(d.fmt || '').toUpperCase()) + '</span>' +
      '<span class="row-date">' + esc(Site.formatDate(d.date)) + '</span></span>' +
      '<span class="row-title-zh">' + esc(d.title) + '</span>' +
      (d.inst ? '<span class="row-title-en">' + esc(d.inst) + (d.type ? ' · ' + esc(d.type) : '') + '</span>' : '') +
      '</span></a></li>';
  }).join('');
  window.LIBRARY_SHELL_ACTIVE = true;
  list.addEventListener('click', function (event) {
    if (!window.LIBRARY_SHELL_ACTIVE) return;
    var link = event.target.closest('[data-preview-id]');
    if (!link) return;
    event.preventDefault();
    var next = new URL(location.href);
    next.search = '';
    if (coll !== 'all') next.searchParams.set('coll', coll);
    next.searchParams.set('id', link.getAttribute('data-preview-id'));
    history.replaceState({ ceaDetail: true }, '', next);
  });
})();
