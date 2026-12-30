/* ==========================================================================
   政策库 — 主从式研究工作台
   状态驱动 + URL 深链 + 键盘导航 + CSV 导出 + 原始文件懒加载
   ========================================================================== */
(function () {
  'use strict';

  var esc = Site.escapeHTML;
  var DATA_ALL = (typeof DATA !== 'undefined') ? DATA : [];
  if (typeof LEGAL !== 'undefined') DATA_ALL = DATA_ALL.concat(LEGAL);
  if (typeof LEAD_POLICY !== 'undefined') DATA_ALL = DATA_ALL.concat(LEAD_POLICY);
  if (typeof POLICY_ARCHIVE !== 'undefined') DATA_ALL = DATA_ALL.concat(POLICY_ARCHIVE);

  function policyFileUrl(file) {
    if (/^https?:\/\//.test(file)) return Site.resolvePdfUrl ? Site.resolvePdfUrl(file) : file;
    return Site.fileUrl(/^(originals|library)\//.test(file) ? file : 'originals/' + file);
  }

  /* ---------- 派生数据（全部运行时计算） ---------- */
  var NUM = {}; // id -> 三位档案序号
  DATA_ALL.forEach(function (d, i) { NUM[d.id] = String(i + 1).padStart(3, '0'); });

  var YEARS = [];
  (function () {
    var s = {};
    DATA_ALL.forEach(function (d) { s[d.date.slice(0, 4)] = 1; });
    YEARS = Object.keys(s).sort();
  })();

  var latestDate = DATA_ALL.reduce(function (a, b) { return a.date > b.date ? a : b; }).date;

  /* ---------- 状态 ---------- */
  var state = { q: '', side: 'all', coll: 'all', year: 'all', source: 'all', jurisdiction: 'all', legalType: 'all', china: 'all', sort: 'topic', selectedId: null, rows: [] };
  var validSides = { all: 1, EU: 1, CN: 1, INTL: 1 };
  var validColls = { all: 1, '01': 1, '02': 1, '03': 1, '04': 1 };
  var validSources = { all: 1, core: 1, official: 1, ext: 1 };
  var validSorts = { topic: 1, desc: 1, asc: 1, title: 1 };
  var JURISDICTIONS = [], LEGAL_TYPES = [];
  var POLICY_GENRE = {'01': 0, '02': 1, '03': 2, '04': 3};
  var POLICY_GENRE_NAMES = {'01': '法律法规', '02': '官方政策', '03': '会议公报', '04': '领导声明'};
  function policyGenre(d) {
    var coll = String(d.archiveCollection || '');
    return POLICY_GENRE[coll] === undefined ? 1 : POLICY_GENRE[coll];
  }
  function policyGenreName(d) {
    var coll = String(d.archiveCollection || '');
    return POLICY_GENRE_NAMES[coll] || '官方政策';
  }
  function policyTopic(d) {
    return String((d.themes && d.themes[0]) || d.archiveType || d.backgroundZh || d.background || '其他政策').trim().toLowerCase();
  }
  var AXIS_ORDER = {'工业竞争与经济安全': 0, '财政与主权债务': 1, '防务与再军事化': 2, '区域传导与中东欧转型': 3, '中欧关系与多边治理': 4};
  function scholarlyScore(d) {
    if (d.displayRank !== undefined && d.displayRank !== null) return Number(d.displayRank) || 0;
    var label = String(d.nameZh || d.cnLabel || d.name || '');
    if (/DiversifyEU|多元化一揽子/i.test(label)) return 100;
    if (d.source === 'core') return 90;
    return 70 - policyGenre(d) * 3;
  }
  function axisRank(d) { var r = AXIS_ORDER[d.analyticalAxis]; return r === undefined ? 9 : r; }
  function browseGroup(d) {
    if (d.policyTier && d.analyticalAxis) return d.policyTier + ' · ' + d.analyticalAxis;
    var coll = String(d.archiveCollection || '');
    if (coll === '01' || coll === '02') return (d.region || '国际与多边机制') + ' · ' + (d.jurisdiction || '未标明法域') + ' · ' + (d.legalType || d.archiveType || '其他文件');
    if (coll === '03' || coll === '04') return (d.region || '国际与多边机制') + ' · ' + (d.jurisdiction || '未标明机构');
    return String((d.themes && d.themes[0]) || d.archiveType || '其他政策');
  }
  var REGION_ORDER = {'欧盟机构': 0, '欧盟成员国': 1, '非欧盟欧洲': 2, '中国': 3, '国际与多边机制': 4};
  function browseRegionRank(d) { var rank = REGION_ORDER[d.region]; return rank === undefined ? 9 : rank; }
  function browseCompare(a, b) {
    var scoreDiff = scholarlyScore(b) - scholarlyScore(a);
    if (scoreDiff) return scoreDiff;
    var axDiff = axisRank(a) - axisRank(b);
    if (axDiff) return axDiff;
    var da = String(a.date || ''), db = String(b.date || '');
    if (da !== db) return da < db ? 1 : -1;
    var gDiff = policyGenre(a) - policyGenre(b);
    if (gDiff) return gDiff;
    var rDiff = browseRegionRank(a) - browseRegionRank(b);
    if (rDiff) return rDiff;
    return cmpZh(a.nameZh || a.name, b.nameZh || b.name);
  }

  /* ---------- DOM ---------- */
  var elQ = document.getElementById('f-q');
  var elSide = document.getElementById('f-side');
  var elYear = document.getElementById('f-year');
  var elSource = document.getElementById('f-source');
  var elColl = document.getElementById('f-coll');
  var elJurisdiction = document.getElementById('f-jurisdiction');
  var elLegalType = document.getElementById('f-legal-type');
  var elChina = document.getElementById('f-china');
  var elSort = document.getElementById('f-sort');
  var elCount = document.getElementById('result-count');
  var elChips = document.getElementById('chip-row');
  var elList = document.getElementById('result-list');
  var elDetail = document.getElementById('detail-pane');
  var elDetailInner = document.getElementById('detail-inner');
  var mobileQuery = window.matchMedia('(max-width: 900px)');

  /* ---------- 初始化控件选项 ---------- */
  function fillSelect(sel, options, current) {
    sel.innerHTML = options.map(function (o) {
      return '<option value="' + esc(o.v) + '"' + (o.v === current ? ' selected' : '') + '>' + esc(o.t) + '</option>';
    }).join('');
  }

  function fillScopeControls() {
    var jurisdictions = {}, legalTypes = {};
    DATA_ALL.forEach(function (d) {
      if (d.jurisdiction) jurisdictions[d.jurisdiction] = 1;
      if (d.legalType) legalTypes[d.legalType] = 1;
    });
    JURISDICTIONS = Object.keys(jurisdictions).sort(cmpZh);
    LEGAL_TYPES = Object.keys(legalTypes).sort(cmpZh);
    fillSelect(elJurisdiction, [{ v: 'all', t: '全部国家与法域' }].concat(JURISDICTIONS.map(function (x) { return { v: x, t: x }; })), state.jurisdiction);
    fillSelect(elLegalType, [{ v: 'all', t: '全部法律文件类型' }].concat(LEGAL_TYPES.map(function (x) { return { v: x, t: x }; })), state.legalType);
    fillSelect(elChina, [{ v: 'all', t: '全部涉华属性' }, { v: 'yes', t: '仅涉华法律与政策' }, { v: 'no', t: '排除涉华' }], state.china);
  }
  fillScopeControls();
  fillSelect(elYear, [{ v: 'all', t: '全部年份' }].concat(YEARS.map(function (y) { return { v: y, t: y + ' 年' }; })), 'all');
  fillSelect(elSource, [
    { v: 'all', t: '全部来源' },
    { v: 'core', t: '核心收录' },
    { v: 'official', t: '官方收录' },
    { v: 'ext', t: '延伸收录' }
  ], 'all');
  fillSelect(elSort, [
    { v: 'topic', t: '学理层级 · 重要性（推荐）' },
    { v: 'desc', t: '日期 ↓ 新→旧' },
    { v: 'asc', t: '日期 ↑ 旧→新' },
    { v: 'title', t: '按标题排序' }
  ], 'topic');
  var collCounts = { all: DATA_ALL.length };
  DATA_ALL.forEach(function (d) {
    var coll = String(d.archiveCollection || '02');
    collCounts[coll] = (collCounts[coll] || 0) + 1;
  });
  fillSelect(elColl, [{ v: 'all', t: '全部专题（' + collCounts.all + '）' }].concat(Object.keys(POLICY_GENRE_NAMES).map(function (coll) {
    return { v: coll, t: coll + ' ' + POLICY_GENRE_NAMES[coll] + '（' + (collCounts[coll] || 0) + '）' };
  })), 'all');

  document.getElementById('search-icon').innerHTML = Site.icon('search');
  var btnReset = document.getElementById('btn-reset');
  btnReset.innerHTML = Site.icon('reset') + '<span>重置</span>';
  var btnCsv = document.getElementById('btn-csv');
  btnCsv.innerHTML = Site.icon('download') + '<span>导出 CSV</span>';

  /* ---------- URL 参数解析 ---------- */
  function fromURL() {
    var p = new URLSearchParams(location.search);
    if (p.has('q')) state.q = p.get('q').slice(0, 200);
    if (p.has('side') && validSides[p.get('side')]) state.side = p.get('side');
    if (p.has('coll') && validColls[p.get('coll')]) state.coll = p.get('coll');
    if (p.has('year')) {
      var y = p.get('year');
      if (y === 'all' || YEARS.indexOf(y) !== -1) state.year = y;
    }
    if (p.has('source') && validSources[p.get('source')]) state.source = p.get('source');
    if (p.has('jurisdiction') && (p.get('jurisdiction') === 'all' || JURISDICTIONS.indexOf(p.get('jurisdiction')) !== -1)) state.jurisdiction = p.get('jurisdiction');
    if (p.has('legalType') && (p.get('legalType') === 'all' || LEGAL_TYPES.indexOf(p.get('legalType')) !== -1)) state.legalType = p.get('legalType');
    if (p.has('china') && ['all', 'yes', 'no'].indexOf(p.get('china')) !== -1) state.china = p.get('china');
    if (p.has('sort') && validSorts[p.get('sort')]) state.sort = p.get('sort');
    if (p.has('id')) {
      var id = p.get('id');
      if (DATA_ALL.some(function (d) { return d.id === id; })) state.selectedId = id;
    }
  }

  function toURL(push) {
    var p = new URLSearchParams();
    if (state.q) p.set('q', state.q);
    if (state.side !== 'all') p.set('side', state.side);
    if (state.coll !== 'all') p.set('coll', state.coll);
    if (state.year !== 'all') p.set('year', state.year);
    if (state.source !== 'all') p.set('source', state.source);
    if (state.jurisdiction !== 'all') p.set('jurisdiction', state.jurisdiction);
    if (state.legalType !== 'all') p.set('legalType', state.legalType);
    if (state.china !== 'all') p.set('china', state.china);
    if (state.sort !== 'topic') p.set('sort', state.sort);
    if (state.selectedId) p.set('id', state.selectedId);
    var qs = p.toString();
    var url = location.pathname + (qs ? '?' + qs : '');
    if (push) history.pushState({ ceaDetail: true }, '', url);
    else history.replaceState(history.state, '', url);
  }

  /* ---------- 搜索匹配 ---------- */
  var zhCollator = typeof Intl !== 'undefined' && Intl.Collator ? new Intl.Collator('zh-Hans-CN') : null;
  function cmpZh(a, b) { return zhCollator ? zhCollator.compare(a, b) : String(a).localeCompare(String(b), 'zh-Hans-CN'); }
  function haystack(d) {
    var parts = [d.name, d.nameZh, d.cnLabel, d.side, d.background, d.backgroundZh, d.significance, d.significanceZh, d.status, d.statusZh];
    if (d.themes) parts = parts.concat(d.themes);
    if (d.sectors) parts = parts.concat(d.sectors);
    return Site.norm(parts.filter(Boolean).join(' '));
  }
  var HAY = {};
  var TITLE_NORM = {};
  function getHay(d) {
    var v = HAY[d.id];
    if (v === undefined) {
      v = haystack(d);
      HAY[d.id] = v;
    }
    return v;
  }
  function getTitleNorm(d) {
    var v = TITLE_NORM[d.id];
    if (v === undefined) {
      v = Site.norm((d.nameZh || '') + ' ' + d.name);
      TITLE_NORM[d.id] = v;
    }
    return v;
  }

  /* ---------- 筛选 + 排序 ---------- */
  function applyFilters() {
    var compiled = SemanticSearch.compile ? SemanticSearch.compile(state.q) : null;
    var q = compiled ? compiled.q : Site.norm(state.q.trim());
    var scores = {};
    var usedFuzzy = false;
    var candidates = [];
    for (var i = 0; i < DATA_ALL.length; i++) {
      var d = DATA_ALL[i];
      if (state.side !== 'all' && d.side !== state.side) continue;
      if (state.coll !== 'all' && String(d.archiveCollection || '02') !== state.coll) continue;
      if (state.year !== 'all' && d.date.slice(0, 4) !== state.year) continue;
      if (state.source !== 'all' && d.source !== state.source) continue;
      if (state.jurisdiction !== 'all' && d.jurisdiction !== state.jurisdiction) continue;
      if (state.legalType !== 'all' && d.legalType !== state.legalType) continue;
      if (state.china === 'yes' && !d.chinaRelated) continue;
      if (state.china === 'no' && d.chinaRelated) continue;
      candidates.push(d);
    }
    var rows;
    if (!q) {
      rows = candidates;
    } else {
      rows = [];
      for (var j = 0; j < candidates.length; j++) {
        var c = candidates[j];
        var sc = SemanticSearch.scoreCompiled ? SemanticSearch.scoreCompiled(getHay(c), getTitleNorm(c), compiled, false) : SemanticSearch.score(getHay(c), getTitleNorm(c), q);
        if (sc >= 0) { scores[c.id] = sc; rows.push(c); }
      }
      if (!rows.length) {
        for (var k = 0; k < candidates.length; k++) {
          var c2 = candidates[k];
          var sc2 = SemanticSearch.scoreCompiled ? SemanticSearch.scoreCompiled(getHay(c2), getTitleNorm(c2), compiled, true) : SemanticSearch.score(getHay(c2), getTitleNorm(c2), q, true);
          if (sc2 >= 0) { scores[c2.id] = sc2; rows.push(c2); }
        }
      }
      if (!rows.length && SemanticSearch.scoreFuzzy && compiled) {
        for (var m = 0; m < candidates.length; m++) {
          var c3 = candidates[m];
          var sc3 = SemanticSearch.scoreFuzzy(getHay(c3), getTitleNorm(c3), compiled);
          if (sc3 >= 0) { scores[c3.id] = sc3; rows.push(c3); }
        }
        if (rows.length) usedFuzzy = true;
      }
    }
    state.fuzzy = usedFuzzy;
    if (q && state.sort === 'topic') rows.sort(function (a, b) {
      var relevance = scores[b.id] - scores[a.id];
      if (relevance) return relevance;
      var rank = policyGenre(a) - policyGenre(b);
      if (rank) return rank;
      var ta = policyTopic(a), tb = policyTopic(b);
      return (ta < tb ? -1 : (ta > tb ? 1 : 0)) || (a.date < b.date ? 1 : (a.date > b.date ? -1 : 0)) || cmpZh(a.nameZh || a.name, b.nameZh || b.name);
    });
    else if (q) rows.sort(function (a, b) { return scores[b.id] - scores[a.id]; });
    else if (state.sort === 'topic') rows.sort(browseCompare);
    else if (state.sort === 'desc') rows.sort(function (a, b) { return a.date < b.date ? 1 : (a.date > b.date ? -1 : 0); });
    else if (state.sort === 'asc') rows.sort(function (a, b) { return a.date < b.date ? -1 : (a.date > b.date ? 1 : 0); });
    else rows.sort(function (a, b) { return cmpZh(a.nameZh || a.name, b.nameZh || b.name); });
    state.rows = rows;

    // 选中项被新筛选排除 → 桌面端自动切换首条，移动端关闭抽屉
    if (state.selectedId && !rows.some(function (r) { return r.id === state.selectedId; })) {
      closeDetail(true);
    }
    renderAll();
    if (!state.selectedId && !mobileQuery.matches && rows.length) {
      selectItem(rows[0].id, false, false, true);
    }
  }

  /* ---------- 渲染 ---------- */
  function renderAll() {
    renderCount();
    renderChips();
    renderList();
    syncControls();
    toURL();
  }

  function renderCount() {
    elCount.textContent = '结果 ' + state.rows.length + ' / ' + DATA_ALL.length + ' 条' + (state.fuzzy ? '（含模糊匹配）' : '');
  }

  var CHIP_DEFS = [
    { key: 'q', label: function () { return '搜索：“' + state.q + '”'; } },
    { key: 'side', label: function () { return '侧别：' + state.side; } },
    { key: 'coll', label: function () { return '专题：' + state.coll + ' ' + (POLICY_GENRE_NAMES[state.coll] || ''); } },
    { key: 'year', label: function () { return '年份：' + state.year; } },
    { key: 'source', label: function () { return '来源：' + (state.source === 'core' ? '核心收录' : state.source === 'official' ? '官方收录' : '延伸收录'); } },
    { key: 'jurisdiction', label: function () { return '法域：' + state.jurisdiction; } },
    { key: 'legalType', label: function () { return '法律类型：' + state.legalType; } },
    { key: 'china', label: function () { return state.china === 'yes' ? '仅涉华' : '排除涉华'; } }
  ];

  function renderChips() {
    var html = '';
    CHIP_DEFS.forEach(function (c) {
      var active = state[c.key] !== 'all' && state[c.key] !== '';
      if (active) {
        var label = c.label();
        html += '<button type="button" class="filter-chip" data-chip="' + c.key + '" aria-label="清除筛选：' + esc(label) + '">' +
          '<span class="filter-chip-label">' + esc(label) + '</span></button>';
      }
    });
    elChips.innerHTML = html;
  }

  function sideBadge(side) {
    return '<span class="badge badge-' + side.toLowerCase() + '">' + side + '</span>';
  }

  var PAGE_SIZE = 40;
  var renderedCount = 0;
  var loadMoreNode = null;

  function rowHTML(d) {
    var sel = d.id === state.selectedId;
    var tags = (d.themes || []).slice(0, 2).map(function (f) {
      return '<span class="tag-chip">' + esc(f) + '</span>';
    }).join('');
    return '<li><a class="result-row' + (sel ? ' selected' : '') + '" id="opt-' + esc(d.id) + '" data-id="' + esc(d.id) + '" href="?id=' + encodeURIComponent(d.id) + '"' + (sel ? ' aria-current="true"' : '') + '>' +
      '<span class="row-num">' + NUM[d.id] + '</span>' +
      '<span class="row-main">' +
        '<span class="row-meta">' + sideBadge(d.side) +
          '<span class="badge badge-src">' + esc(policyGenreName(d)) + '</span>' +
          '<span class="badge badge-src">' + (d.source === 'core' ? '核心' : d.source === 'official' ? '官方' : '延伸') + '</span>' +
          '<span class="row-date">' + esc(Site.formatDate(d.date)) + '</span>' +
        '</span>' +
        '<span class="row-title-zh">' + esc(d.nameZh || d.name) + '</span>' +
        '<span class="row-title-en">' + esc(d.name) + '</span>' +
        (tags ? '<span class="row-tags">' + tags + '</span>' : '') +
      '</span>' +
    '</a></li>';
  }

  function initialRenderCount() {
    var count = Math.min(PAGE_SIZE, state.rows.length);
    if (state.selectedId) {
      for (var i = 0; i < state.rows.length; i++) {
        if (state.rows[i].id === state.selectedId) {
          count = Math.max(count, Math.min(state.rows.length, Math.ceil((i + 1) / PAGE_SIZE) * PAGE_SIZE));
          break;
        }
      }
    }
    return count;
  }

  function loadMoreBarHTML() {
    var total = state.rows.length;
    if (renderedCount >= total) {
      return total > PAGE_SIZE
        ? '<li class="list-load-more is-done"><span>已显示全部 ' + total + ' 条记录</span></li>'
        : '';
    }
    var rem = total - renderedCount;
    var nextBatch = Math.min(PAGE_SIZE, rem);
    return '<li class="list-load-more">' +
      '<span class="load-more-meta">已显示 ' + renderedCount + ' / ' + total + ' 条</span>' +
      '<button type="button" class="btn btn-load-more" data-act="loadmore">继续加载后面 ' + nextBatch + ' 条</button>' +
    '</li>';
  }

  function syncLoadMoreBar() {
    if (loadMoreNode && loadMoreNode.parentNode) {
      loadMoreNode.remove();
      loadMoreNode = null;
    }
    var html = loadMoreBarHTML();
    if (html) {
      elList.insertAdjacentHTML('beforeend', html);
      loadMoreNode = elList.lastElementChild;
    }
  }

  function groupedRowsHTML(start, end) {
    var html = '', previous = start > 0 && state.sort === 'topic' ? browseGroup(state.rows[start - 1]) : '';
    for (var i = start; i < end; i++) {
      var d = state.rows[i], group = browseGroup(d);
      if (state.sort === 'topic' && group !== previous) {
        html += '<li class="result-group">' + esc(group) + '</li>';
        previous = group;
      }
      html += rowHTML(d);
    }
    return html;
  }

  function renderList() {
    loadMoreNode = null;
    renderedCount = initialRenderCount();
    if (!state.rows.length) {
      elList.innerHTML =
        '<li class="empty-state"><p>没有符合条件的政策记录。</p>' +
        '<button type="button" class="btn" id="btn-clear-all">清除全部筛选</button></li>';
      var c = document.getElementById('btn-clear-all');
      if (c) c.addEventListener('click', resetFilters);
      return;
    }
    var html = groupedRowsHTML(0, renderedCount) + loadMoreBarHTML();
    elList.innerHTML = html;
    loadMoreNode = elList.querySelector('.list-load-more');
  }

  function appendRows(start, end) {
    if (start >= end) { syncLoadMoreBar(); return; }
    var template = document.createElement('template');
    template.innerHTML = groupedRowsHTML(start, end);
    elList.insertBefore(template.content, loadMoreNode);
    syncLoadMoreBar();
  }

  function loadMore() {
    if (renderedCount >= state.rows.length) return;
    var start = renderedCount;
    renderedCount = Math.min(state.rows.length, renderedCount + PAGE_SIZE);
    appendRows(start, renderedCount);
  }

  function ensureItemRendered(id) {
    for (var i = renderedCount; i < state.rows.length; i++) {
      if (state.rows[i].id === id) {
        var start = renderedCount;
        renderedCount = Math.min(state.rows.length, Math.max(i + 1, renderedCount + PAGE_SIZE));
        appendRows(start, renderedCount);
        return;
      }
    }
  }

  function syncSelectedRows() {
    Array.prototype.forEach.call(elList.querySelectorAll('.result-row.selected, .result-row[aria-current="true"]'), function (row) {
      row.classList.remove('selected');
      row.removeAttribute('aria-current');
    });
    if (!state.selectedId) return;
    var row = elList.querySelector('[data-id="' + CSS.escape(state.selectedId) + '"]');
    if (row) {
      row.classList.add('selected');
      row.setAttribute('aria-current', 'true');
    }
  }

  function syncControls() {
    if (document.activeElement !== elQ && elQ.value !== state.q) elQ.value = state.q;
    Array.prototype.forEach.call(elSide.querySelectorAll('button'), function (b) {
      b.setAttribute('aria-pressed', b.dataset.val === state.side ? 'true' : 'false');
    });
    elYear.value = state.year;
    elSource.value = state.source;
    elColl.value = state.coll;
    elJurisdiction.value = state.jurisdiction;
    elLegalType.value = state.legalType;
    elChina.value = state.china;
    elSort.value = state.sort;
  }

  /* ---------- 详情 ---------- */
  function findItem(id) {
    for (var i = 0; i < DATA_ALL.length; i++) if (DATA_ALL[i].id === id) return DATA_ALL[i];
    return null;
  }

  function detailHTML(d) {
    var srcLabel = d.source === 'core' ? '核心收录' : d.source === 'official' ? '官方收录' : '延伸收录';
    var fileUrl = d.file ? policyFileUrl(d.file) : null;
    var link = location.origin === 'null' || location.origin === 'file://'
      ? location.pathname + '?id=' + encodeURIComponent(d.id)
      : location.origin + location.pathname + '?id=' + encodeURIComponent(d.id);

    var actions =
      '<button type="button" class="btn" data-act="copylink">' + Site.icon('link') + '<span>复制链接</span></button>' +
      '<button type="button" class="btn" data-act="copycite">' + Site.icon('copy') + '<span>复制引文</span></button>' +
      '<button type="button" class="btn" data-act="print">' + Site.icon('print') + '<span>打印摘要</span></button>' +
      (d.url ? '<a class="btn" href="' + esc(d.url) + '" target="_blank" rel="noopener">' + Site.icon('external') + '<span>官方来源</span></a>' : '');

    function bilingual(zh, en) {
      return '<div class="detail-bilingual">' +
        '<p class="detail-zh">' + esc(zh || '—') + '</p>' +
        '<p class="detail-en">' + esc(en || '—') + '</p></div>';
    }
    function section(title, zh, en) {
      return '<section class="detail-section"><h3>' + title + '</h3>' + bilingual(zh, en) + '</section>';
    }

    var tagsBlock = '';
    var fr = (d.themes || []).map(function (f) {
      return '<button type="button" class="tag-chip" data-search="' + esc(f) + '">' + esc(f) + '</button>';
    }).join('');
    var ind = (d.sectors || []).map(function (f) {
      return '<button type="button" class="tag-chip" data-search="' + esc(f) + '">' + esc(f) + '</button>';
    }).join('');
    if (fr || ind) {
      tagsBlock = '<div class="detail-section"><div class="detail-tags-block">' +
        (fr ? '<div class="detail-tags-row"><span class="detail-tags-label">议题主题</span>' + fr + '</div>' : '') +
        (ind ? '<div class="detail-tags-row"><span class="detail-tags-label">涉及行业</span>' + ind + '</div>' : '') +
        '</div></div>';
    }

    return '' +
      '<button type="button" class="icon-btn detail-close" data-act="close" aria-label="关闭详情">' + Site.icon('close') + '</button>' +
      '<div class="detail-top">' + sideBadge(d.side) +
        '<span class="badge badge-src">' + srcLabel + '</span>' +
        '<span class="row-date">' + esc(Site.formatDate(d.date)) + '</span>' +
        '<span class="row-date">№ ' + NUM[d.id] + '</span>' +
      '</div>' +
      '<h2 class="detail-title-zh" id="detail-title">' + esc(d.nameZh || d.name) + '</h2>' +
      '<p class="detail-title-en">' + esc(d.name) + '</p>' +
      (d.cnLabel && d.cnLabel !== d.nameZh ? '<p class="detail-cn-label">' + esc(d.cnLabel) + '</p>' : '') +
      '<div class="detail-actions">' + actions + '</div>' +
      '<div class="tablist" role="tablist" aria-label="政策内容">' +
        '<button type="button" role="tab" id="tab-summary" aria-controls="panel-summary" aria-selected="true">政策摘要</button>' +
        '<button type="button" role="tab" id="tab-original" aria-controls="panel-original" aria-selected="false" tabindex="-1">原始文件</button>' +
      '</div>' +
      '<div role="tabpanel" id="panel-summary" aria-labelledby="tab-summary" tabindex="0">' +
        '<dl class="detail-meta-grid">' +
          '<div class="detail-meta-cell"><dt>侧别</dt><dd>' + d.side + '</dd></div>' +
          '<div class="detail-meta-cell"><dt>来源</dt><dd>' + srcLabel + '</dd></div>' +
          '<div class="detail-meta-cell"><dt>日期</dt><dd>' + esc(Site.formatDate(d.date)) + '</dd></div>' +
          '<div class="detail-meta-cell"><dt>关联领域数</dt><dd>' + esc(String(d.affectedCount != null ? d.affectedCount : '—')) + '</dd></div>' +
          (d.url ? '<div class="detail-meta-cell"><dt>官方链接</dt><dd><a href="' + esc(d.url) + '" target="_blank" rel="noopener" style="word-break:break-all">' + esc(d.url) + '</a></dd></div>' : '') +
          (d.file ? '<div class="detail-meta-cell"><dt>本地文件</dt><dd>' + esc(d.file) + '</dd></div>' : '') +
        '</dl>' +
        section('执行状态', d.statusZh, d.status) +
        section('政策背景', d.backgroundZh, d.background) +
        section('政策意义', d.significanceZh, d.significance) +
        tagsBlock +
        '<section class="detail-section related-section" id="related-docs" aria-label="关联文献" hidden></section>' +
      '</div>' +
      '<div role="tabpanel" id="panel-original" aria-labelledby="tab-original" tabindex="0" hidden>' +
        (d.file
          ? '<div class="original-frame-wrap" id="original-mount">' +
              '<div class="original-frame-bar"><span title="' + esc(d.file) + '">' + esc(d.file) + '</span>' +
              (Site.isDownloadOnlyPdf && Site.isDownloadOnlyPdf(fileUrl)
                ? '<a class="btn btn-ghost" href="' + esc(fileUrl) + '" download rel="noopener">' + Site.icon('download') + '<span>下载 PDF</span></a></div>'
                : '<a class="btn btn-ghost" href="' + esc(fileUrl) + '" target="_blank" rel="noopener">' + Site.icon('external') + '<span>新窗口打开</span></a></div>') +
            '</div>'
          : '<div class="original-missing"><p>本地未收录该文件的原文镜像。</p>' +
            (d.url ? '<p style="margin-top:10px"><a class="btn" href="' + esc(d.url) + '" target="_blank" rel="noopener">' + Site.icon('external') + '<span>前往官方来源阅读</span></a></p>' : '') +
            '</div>') +
      '</div>';
  }

  var originalLoaded = false;
  var currentItem = null;
  var relatedVersion = 0;
  var relatedDataPromise = null;

  function readRelatedData() {
    if (!relatedDataPromise) {
      relatedDataPromise = fetch(window.RELATIONS_URL, { credentials: 'same-origin' }).then(function (response) {
        if (!response.ok) throw new Error('related data unavailable');
        return response.arrayBuffer();
      }).then(function (buffer) {
        var bytes = new Uint8Array(buffer);
        if (bytes[0] === 0x1f && bytes[1] === 0x8b) {
          var stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
          return new Response(stream).text();
        }
        return new TextDecoder('utf-8').decode(bytes);
      }).then(JSON.parse);
    }
    return relatedDataPromise;
  }

  function loadRelated(d) {
    var request = ++relatedVersion;
    var mount = elDetailInner.querySelector('#related-docs');
    if (!mount || !window.RELATIONS_URL || !window.DecompressionStream) return;
    mount.hidden = true;
    readRelatedData().then(function (data) {
      if (request !== relatedVersion || !mount.isConnected) return;
      var ids = (data.r[d.id] || []).filter(function (id) { return data.d[id] || findItem(id); }).slice(0, 6);
      if (!ids.length) return;
      var series = data.s[data.m[d.id]];
      var heading = series ? '同系列与专题 · ' + series.name + ' · ' + series.items.length + ' 份' : '同主题与相关资料';
      var links = ids.map(function (id) {
        var meta = data.d[id];
        var pol = findItem(id);
        var href = pol
          ? 'policies.html?id=' + encodeURIComponent(id)
          : 'library.html?coll=' + encodeURIComponent(meta.c) + '&id=' + encodeURIComponent(id);
        var yr = (meta && (meta.y || meta.d)) || (pol && String(pol.date || '').slice(0, 4)) || '—';
        var title = (meta && meta.t) || (pol && (pol.nameZh || pol.name)) || id;
        return '<a class="related-doc-link" data-rel-id="' + esc(id) + '" href="' + href + '">' +
          '<span class="related-doc-year">' + esc(yr) + '</span>' +
          '<span class="related-doc-title">' + esc(title) + '</span><span aria-hidden="true">→</span></a>';
      }).join('');
      mount.innerHTML = '<div class="related-docs-head"><h3>关联文献</h3><p>' + esc(heading) + '</p></div><div class="related-docs-list">' + links + '</div>';
      mount.hidden = false;
    }).catch(function () {
      if (request === relatedVersion) mount.hidden = true;
    });
  }

  function syncDetailMode() {
    var mobile = mobileQuery.matches;
    if (mobile && state.selectedId) {
      if (elDetail.open && !elDetail.classList.contains('open')) elDetail.close();
      if (!elDetail.open) elDetail.showModal();
      elDetail.classList.add('open');
      document.body.classList.add('detail-open');
    } else {
      if (elDetail.open && (!mobile || elDetail.classList.contains('open'))) elDetail.close();
      elDetail.classList.remove('open');
      document.body.classList.remove('detail-open');
      if (!mobile && !elDetail.open) elDetail.show();
    }
  }

  function selectItem(id, focusRow, userInitiated, skipURL) {
    var d = findItem(id);
    if (!d) return;
    var push = !!(userInitiated && mobileQuery.matches && !elDetail.classList.contains('open'));
    state.selectedId = id;
    ensureItemRendered(id);
    syncSelectedRows();
    currentItem = d;
    originalLoaded = false;
    elDetailInner.innerHTML = detailHTML(d);
    initTabs(d);
    loadRelated(d);
    syncDetailMode();
    if (!skipURL) toURL(push);
    elDetail.scrollTop = 0;

    if (mobileQuery.matches) {
      var c = elDetail.querySelector('.detail-close');
      if (c) c.focus();
    } else if (focusRow) {
      var row = elList.querySelector('[data-id="' + CSS.escape(id) + '"]');
      if (row) row.focus();
    }
  }

  function clearClosedDetail() {
    if (state.selectedId || elDetail.classList.contains('open')) return;
    elDetailInner.innerHTML = placeholderHTML();
    tabRefs = null;
  }

  function closeDetail(skipURL) {
    var returnId = state.selectedId;
    var mobile = elDetail.classList.contains('open');
    state.selectedId = null;
    currentItem = null;
    if (elDetail.open) elDetail.close();
    elDetail.classList.remove('open');
    document.body.classList.remove('detail-open');
    clearClosedDetail();
    syncDetailMode();
    syncSelectedRows();
    if (!skipURL) {
      toURL();
      var row = returnId ? elList.querySelector('[data-id="' + CSS.escape(returnId) + '"]') : null;
      if (mobile && row) row.focus();
      else elList.focus();
    }
  }

  function requestCloseDetail() {
    if (mobileQuery.matches && elDetail.classList.contains('open') && history.state && history.state.ceaDetail) {
      history.back();
      return;
    }
    closeDetail();
  }

  elDetail.addEventListener('cancel', function (ev) {
    ev.preventDefault();
    if (state.selectedId) requestCloseDetail();
  });

  elDetail.addEventListener('click', function (ev) {
    if (ev.target !== elDetail || !mobileQuery.matches) return;
    var rect = elDetail.getBoundingClientRect();
    if (ev.clientX < rect.left || ev.clientX > rect.right || ev.clientY < rect.top || ev.clientY > rect.bottom) {
      requestCloseDetail();
    }
  });

  mobileQuery.addEventListener('change', function () {
    syncDetailMode();
    if (typeof observeListSentinel === 'function') observeListSentinel();
  });
  Site.enableSwipeDismiss(elDetail, { axis: 'y', onDismiss: requestCloseDetail });

  function placeholderHTML() {
    return '<div class="empty-state" style="padding-top:96px"><p id="detail-title" style="font-family:var(--serif);font-size:19px;font-weight:700;color:var(--muted)">选择左侧记录开始阅读</p>' +
      '<p style="font-size:13px">点击列表中的任意政策，查看中英双语摘要与原始文件。</p></div>';
  }

  /* 详情操作：启动时绑定一次委托监听 */
  elDetailInner.addEventListener('click', function (ev) {
    if (!currentItem) return;
    var d = currentItem;
    var act = ev.target.closest('[data-act]');
    if (act) {
      var a = act.dataset.act;
      if (a === 'copylink') {
        var link = location.pathname + '?id=' + encodeURIComponent(d.id);
        Site.copyText(location.origin === 'null' ? link : location.origin + link, '记录链接已复制');
      } else if (a === 'copycite') {
        var cite = (d.nameZh || d.name) + '（' + d.name + '）. ' + d.date + '. CEA 中欧档案. ' + (d.url || (location.origin === 'null' ? '' : location.origin) + location.pathname + '?id=' + d.id);
        Site.copyText(cite, '引文信息已复制');
      } else if (a === 'print') window.print();
      else if (a === 'close') requestCloseDetail();
      return;
    }
    var chip = ev.target.closest('[data-search]');
    if (chip) {
      state.q = chip.dataset.search;
      closeDetail(true);
      applyFilters();
      elQ.focus();
    }
  });

  /* 标签页（每次渲染后重新取元素） */
  var tabRefs = null;
  function initTabs(d) {
    var tabSummary = elDetailInner.querySelector('#tab-summary');
    var tabOriginal = elDetailInner.querySelector('#tab-original');
    var panelSummary = elDetailInner.querySelector('#panel-summary');
    var panelOriginal = elDetailInner.querySelector('#panel-original');
    tabRefs = { d: d, tabSummary: tabSummary, tabOriginal: tabOriginal, panelSummary: panelSummary, panelOriginal: panelOriginal };
  }

  function activateTab(isSummary) {
    if (!tabRefs) return;
    tabRefs.tabSummary.setAttribute('aria-selected', isSummary ? 'true' : 'false');
    tabRefs.tabOriginal.setAttribute('aria-selected', isSummary ? 'false' : 'true');
    tabRefs.tabSummary.tabIndex = isSummary ? 0 : -1;
    tabRefs.tabOriginal.tabIndex = isSummary ? -1 : 0;
    tabRefs.panelSummary.hidden = !isSummary;
    tabRefs.panelOriginal.hidden = isSummary;
    if (!isSummary && !originalLoaded && tabRefs.d.file) {
      var mount = elDetailInner.querySelector('#original-mount');
      if (mount) {
        var item = tabRefs.d;
        var fileUrl = policyFileUrl(item.file);
        if (/^https?:\/\//.test(item.file)) {
          var fallback = document.createElement('div');
          fallback.className = 'original-missing';
          var dlOnly = Site.isDownloadOnlyPdf ? Site.isDownloadOnlyPdf(fileUrl) : false;
          fallback.innerHTML = dlOnly
            ? '<p>原文 PDF 由外部归档服务器托管，点击即可直接下载。</p>' +
              '<div style="display:flex;gap:10px;flex-wrap:wrap;justify-content:center">' +
              '<a class="btn btn-primary" href="' + esc(fileUrl) + '" download rel="noopener">' + Site.icon('download') + '<span>下载 PDF</span></a>' +
              '</div>'
            : '<p>原文 PDF 由外部归档服务器托管，可新窗口打开或直接下载。</p>' +
              '<div style="display:flex;gap:10px;flex-wrap:wrap;justify-content:center">' +
              '<a class="btn btn-primary" href="' + esc(fileUrl) + '" target="_blank" rel="noopener">新窗口打开原文</a>' +
              '<a class="btn" href="' + esc(fileUrl) + '" download rel="noopener">直接下载</a>' +
              '</div>';
          mount.appendChild(fallback);
        } else {
          var f = document.createElement('iframe');
          f.loading = 'lazy';
          f.src = fileUrl;
          f.title = '原始文件：' + item.name;
          mount.appendChild(f);
        }
        originalLoaded = true;
      }
    }
  }

  elDetailInner.addEventListener('click', function (ev) {
    var t = ev.target.closest('[role="tab"]');
    if (!t || !tabRefs) return;
    activateTab(t.id === 'tab-summary');
  });

  elDetailInner.addEventListener('keydown', function (ev) {
    if (!tabRefs) return;
    if (ev.target.closest && ev.target.closest('[role="tab"]')) {
      if (ev.key === 'ArrowRight') { activateTab(false); tabRefs.tabOriginal.focus(); }
      else if (ev.key === 'ArrowLeft') { activateTab(true); tabRefs.tabSummary.focus(); }
    }
  });

  /* ---------- 筛选事件 ---------- */
  var isComposing = false;
  var debouncedQ = Site.debounce(function () {
    if (isComposing) return;
    if (state.q === elQ.value) return;
    state.q = elQ.value;
    applyFilters();
  }, 320);
  elQ.addEventListener('compositionstart', function () { isComposing = true; });
  elQ.addEventListener('compositionend', function () {
    isComposing = false;
    state.q = elQ.value;
    applyFilters();
  });
  elQ.addEventListener('input', function (ev) {
    if ((ev && ev.isComposing) || isComposing) return;
    debouncedQ();
  });
  elQ.addEventListener('keydown', function (ev) {
    if (ev.key !== 'Enter') return;
    if (ev.isComposing || isComposing) { ev.preventDefault(); return; }
    ev.preventDefault();
    if (state.q !== elQ.value) {
      state.q = elQ.value;
      applyFilters();
    }
  });

  elSide.addEventListener('click', function (ev) {
    var b = ev.target.closest('button[data-val]');
    if (!b) return;
    state.side = b.dataset.val;
    applyFilters();
  });
  elYear.addEventListener('change', function () { state.year = elYear.value; applyFilters(); });
  elSource.addEventListener('change', function () { state.source = elSource.value; applyFilters(); });
  elColl.addEventListener('change', function () { state.coll = elColl.value; applyFilters(); });
  elJurisdiction.addEventListener('change', function () { state.jurisdiction = elJurisdiction.value; applyFilters(); });
  elLegalType.addEventListener('change', function () { state.legalType = elLegalType.value; applyFilters(); });
  elChina.addEventListener('change', function () { state.china = elChina.value; applyFilters(); });
  elSort.addEventListener('change', function () { state.sort = elSort.value; applyFilters(); });

  elChips.addEventListener('click', function (ev) {
    var b = ev.target.closest('button[data-chip]');
    if (!b) return;
    var k = b.dataset.chip;
    if (k === 'q') { state.q = ''; elQ.value = ''; }
    else state[k] = 'all';
    applyFilters();
  });

  function resetFilters() {
    state.q = ''; state.side = 'all'; state.coll = 'all'; state.year = 'all'; state.source = 'all'; state.jurisdiction = 'all'; state.legalType = 'all'; state.china = 'all'; state.sort = 'topic';
    applyFilters();
  }
  btnReset.addEventListener('click', resetFilters);

  /* ---------- CSV 导出 ---------- */
  btnCsv.addEventListener('click', function () {
    if (!state.rows.length) { Site.toast('当前没有可导出的记录'); return; }
    var headers = ['ID', '侧别', '日期', '中文标题', '英文标题', '区域', '国家与法域', '法律文件类型', '是否涉华', '状态（中）', '状态（英）', '背景（中）', '背景（英）', '政策意义（中）', '政策意义（英）', '议题主题', '涉及行业', '官方链接', '本地文件'];
    var rows = state.rows.map(function (d) {
      return [d.id, d.side, d.date, d.nameZh || '', d.name || '', d.region || '', d.jurisdiction || '', d.legalType || '', d.chinaRelated ? '是' : '否', d.statusZh || '', d.status || '',
        d.backgroundZh || '', d.background || '', d.significanceZh || '', d.significance || '',
        (d.themes || []).join('；'), (d.sectors || []).join('；'), d.url || '', d.file || ''];
    });
    Site.downloadCSV('cea-policies-' + Site.todayStamp() + '.csv', headers, rows);
    Site.toast('已导出 ' + rows.length + ' 条记录');
  });

  /* ---------- 列表交互 ---------- */
  /* 悬停预取本地 PDF，点击「原始文件」即可瞬开 */
  var prefetchedPolPdfs = {};
  elList.addEventListener('pointerenter', function (ev) {
    var row = ev.target && ev.target.closest ? ev.target.closest('a[data-id]') : null;
    if (!row) return;
    var conn = navigator.connection;
    if (conn && (conn.saveData || /2g/.test(conn.effectiveType || ''))) return;
    var item = findItem(row.dataset.id);
    if (!item || !item.file || /^https?:\/\//.test(item.file)) return;
    var url = policyFileUrl(item.file);
    if (prefetchedPolPdfs[url]) return;
    prefetchedPolPdfs[url] = 1;
    var link = document.createElement('link');
    link.rel = 'prefetch';
    link.href = url;
    document.head.appendChild(link);
  }, true);

  elList.addEventListener('click', function (ev) {
    var lm = ev.target.closest('[data-act="loadmore"]');
    if (lm) {
      ev.preventDefault();
      loadMore();
      return;
    }
    var row = ev.target.closest('a[data-id]');
    if (!row || ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    ev.preventDefault();
    selectItem(row.dataset.id, true, true);
  });

  elList.addEventListener('keydown', function (ev) {
    if (ev.key !== 'ArrowDown' && ev.key !== 'ArrowUp') return;
    ev.preventDefault();
    var ids = state.rows.map(function (r) { return r.id; });
    if (!ids.length) return;
    var idx = state.selectedId ? ids.indexOf(state.selectedId) : -1;
    if (ev.key === 'ArrowDown') idx = Math.min(ids.length - 1, idx + 1);
    else idx = Math.max(0, idx === -1 ? 0 : idx - 1);
    selectItem(ids[idx], true, true);
    var row = elList.querySelector('[data-id="' + CSS.escape(ids[idx]) + '"]');
    if (row) row.scrollIntoView({ block: 'nearest' });
  });

  /* ---------- 全局键盘 ---------- */
  document.addEventListener('keydown', function (ev) {
    var t = ev.target;
    var typing = t && (t.tagName === 'INPUT' || t.tagName === 'SELECT' || t.tagName === 'TEXTAREA' || t.isContentEditable);
    if (ev.key === '/' && !typing) {
      ev.preventDefault();
      elQ.focus();
      elQ.select();
    } else if (ev.key === 'Escape' && state.selectedId && !elDetail.classList.contains('open')) {
      requestCloseDetail();
    }
  });

  window.addEventListener('popstate', function () {
    closeDetail(true);
    state.q = ''; state.side = 'all'; state.coll = 'all'; state.year = 'all'; state.source = 'all'; state.jurisdiction = 'all'; state.legalType = 'all'; state.china = 'all'; state.sort = 'topic';
    state.selectedId = null; state.rows = [];
    fromURL();
    syncControls();
    applyFilters();
    if (state.selectedId) selectItem(state.selectedId, false);
  });

  /* ---------- 启动 ---------- */
  Site.initHeader('policies');
  var euN = DATA_ALL.filter(function (d) { return d.side === 'EU'; }).length;
  var cnN = DATA_ALL.filter(function (d) { return d.side === 'CN'; }).length;
  var footStats = '政策 ' + DATA_ALL.length + ' 条（EU ' + euN + ' / CN ' + cnN + '）' +
    (typeof LIB !== 'undefined' ? ' · 文献 ' + LIB.length + ' 条' : '');
  Site.initFooter({ stats: footStats, latestYear: latestDate });

  fromURL();
  syncControls();
  elDetailInner.innerHTML = placeholderHTML();
  applyFilters();
  if (state.selectedId && (!currentItem || currentItem.id !== state.selectedId)) selectItem(state.selectedId, false);
  else if (!state.selectedId) syncDetailMode();
})();
