/* ==========================================================================
   文献库 — 复用政策库主从工作台，替换检索语义
   状态：{ q, side:all|EU|CN|INTL, coll:all|01–09, year, sort, selectedId, rows }
   ========================================================================== */
(function () {
  'use strict';
  window.LIBRARY_SHELL_ACTIVE = false;
  var esc = Site.escapeHTML;
  var LIB_ALL = (typeof LIB !== 'undefined') ? LIB : [];
  if (typeof ERA !== 'undefined') LIB_ALL = LIB_ALL.concat(ERA);
  if (typeof LONGTERM !== 'undefined') LIB_ALL = LIB_ALL.concat(LONGTERM);
  if (typeof LEAD !== 'undefined') LIB_ALL = LIB_ALL.concat(LEAD);

  var zhCollator = typeof Intl !== 'undefined' && Intl.Collator ? new Intl.Collator('zh-CN') : null;
  function cmpZh(a, b) { return zhCollator ? zhCollator.compare(a, b) : String(a).localeCompare(String(b), 'zh-CN'); }
  function normDateForSort(v) {
    var s = String(v || '').trim();
    if (/^\d{4}-\d{2}-\d{2}/.test(s)) return s.slice(0, 10);
    if (/^\d{4}-\d{2}$/.test(s)) return s + '-00';
    if (/^\d{4}$/.test(s)) return s + '-00-00';
    return '';
  }
  var SORT_DATE = {};
  var TITLE_NORM = {};
  function buildFastFields(items) {
    SORT_DATE = {};
    for (var i = 0; i < items.length; i++) {
      var d = items[i];
      SORT_DATE[d.id] = normDateForSort(d.date);
    }
  }
  function getTitleNorm(d) {
    var v = TITLE_NORM[d.id];
    if (v === undefined) {
      v = Site.norm(d.title || '');
      TITLE_NORM[d.id] = v;
    }
    return v;
  }
  buildFastFields(LIB_ALL);

  /* ---------- 派生数据（全部运行时计算） ---------- */
  var NUM = {};
  LIB_ALL.forEach(function (d, i) { NUM[d.id] = String(i + 1).padStart(3, '0'); });

  var COLL_ORDER = ['01', '02', '03', '04', '05', '06', '07', '08', '09'];
  var EVIDENCE_ORDER = {'01': 0, '02': 1, '03': 2, '04': 3, '07': 4, '05': 5, '06': 6, '08': 7, '09': 8};
  var AXIS_ORDER = {'工业竞争与经济安全': 0, '财政与主权债务': 1, '防务与再军事化': 2, '区域传导与中东欧转型': 3, '中欧关系与多边治理': 4};
  function topicKey(d) { return String(d.cat || d.topic || d.collName || '其他').trim().toLowerCase(); }
  function genreRank(d) { var rank = EVIDENCE_ORDER[String(d.coll)]; return rank === undefined ? 99 : rank; }
  function scholarlyScore(d) {
    if (d.displayRank !== undefined && d.displayRank !== null) return Number(d.displayRank) || 0;
    var title = String(d.title || '') + ' ' + String(d.originalTitle || '');
    if (/DiversifyEU|多元化一揽子/i.test(title)) return 100;
    if (d.coll === '01' && /Regulation|Directive|Treaty|条例|指令|条约|法案/i.test(title + ' ' + (d.legalType || ''))) return 89;
    return 70 - genreRank(d) * 3;
  }
  function axisRank(d) { var r = AXIS_ORDER[d.analyticalAxis]; return r === undefined ? 9 : r; }
  function browseGroup(d) {
    if (d.policyTier && d.analyticalAxis) return d.policyTier + ' · ' + d.analyticalAxis;
    if (d.coll === '01' || d.coll === '02') return (d.region || '国际与多边机制') + ' · ' + (d.jurisdiction || '未标明法域') + ' · ' + (d.legalType || d.type || '其他文件');
    if (d.coll === '03' || d.coll === '04') return (d.region || '国际与多边机制') + ' · ' + (d.jurisdiction || '未标明机构');
    if (d.coll === '07') return String(d.inst || d.cat || d.topic || '其他研究');
    return String(d.cat || d.topic || d.collName || '其他主题');
  }
  var REGION_ORDER = {'欧盟机构': 0, '欧盟成员国': 1, '非欧盟欧洲': 2, '中国': 3, '国际与多边机制': 4};
  function browseRegionRank(d) { var rank = REGION_ORDER[d.region]; return rank === undefined ? 9 : rank; }
  function browseCompare(a, b) {
    var scoreDiff = scholarlyScore(b) - scholarlyScore(a);
    if (scoreDiff) return scoreDiff;
    var axDiff = axisRank(a) - axisRank(b);
    if (axDiff) return axDiff;
    var dateDiff = compareDescDate(a, b);
    if (dateDiff) return dateDiff;
    var rank = state.coll === 'all' ? genreRank(a) - genreRank(b) : 0;
    if (rank) return rank;
    var regDiff = browseRegionRank(a) - browseRegionRank(b);
    if (regDiff) return regDiff;
    return cmpZh(a.title || '', b.title || '');
  }
  var COLL_DEFS = {};
  var TOTAL_EXPECTED = (window.LIBRARY_PREVIEW && window.LIBRARY_PREVIEW.total) || LIB_ALL.length;
  function rebuildIndexes(items) {
    var _seen = Object.create(null), _uniq = [];
    for (var _i = 0; _i < items.length; _i++) {
      var _it = items[_i];
      if (_it && _it.id && !_seen[_it.id]) { _seen[_it.id] = 1; _uniq.push(_it); }
    }
    LIB_ALL = _uniq;
    buildFastFields(LIB_ALL);
    LIB_ALL.sort(browseCompare);
    NUM = {};
    COLL_DEFS = {};
    var yearMap = {}, typeMap = {}, catMap = {};
    LIB_ALL.forEach(function (d, i) {
      NUM[d.id] = String(i + 1).padStart(3, '0');
      if (!COLL_DEFS[d.coll]) COLL_DEFS[d.coll] = { no: d.coll, name: d.collName, count: 0 };
      COLL_DEFS[d.coll].count++;
      if (d.year) yearMap[String(d.year)] = 1;
      if (d.type) typeMap[d.type] = 1;
      if (d.cat) catMap[d.cat] = 1;
    });
    /* 分片极速首屏阶段：补齐未加载专题的下拉名称与总计数 */
    if (window.LIBRARY_PREVIEW && window.LIBRARY_PREVIEW.collections) {
      Object.keys(window.LIBRARY_PREVIEW.collections).forEach(function (k) {
        var meta = window.LIBRARY_PREVIEW.collections[k];
        if (!COLL_DEFS[k]) COLL_DEFS[k] = { no: k, name: meta.name, count: meta.count };
      });
    }
    YEARS = Object.keys(yearMap).sort();
    TYPES = Object.keys(typeMap).sort(cmpZh);
    CATS = Object.keys(catMap).sort(cmpZh);
    TITLE_COUNTS = {};
    LIB_ALL.forEach(function (d) {
      var key = String(d.title || '').replace(/\.(?:pdf|html?|docx?|pptx?|xlsx?)$/i, '').replace(/_/g, ' ').replace(/\s+/g, ' ').trim().toLowerCase();
      if (key) TITLE_COUNTS[key] = (TITLE_COUNTS[key] || 0) + 1;
    });
  }
  LIB_ALL.forEach(function (d) {
    if (!COLL_DEFS[d.coll]) COLL_DEFS[d.coll] = { no: d.coll, name: d.collName, count: 0 };
    COLL_DEFS[d.coll].count++;
  });
  if (window.LIBRARY_PREVIEW && window.LIBRARY_PREVIEW.collections) {
    Object.keys(window.LIBRARY_PREVIEW.collections).forEach(function (k) {
      var meta = window.LIBRARY_PREVIEW.collections[k];
      if (!COLL_DEFS[k]) COLL_DEFS[k] = { no: k, name: meta.name, count: meta.count };
    });
  }

  var YEARS = (function () {
    var s = {};
    LIB_ALL.forEach(function (d) { if (d.year) s[String(d.year)] = 1; });
    return Object.keys(s).sort();
  })();
  var TYPES = (function () {
    var s = {};
    LIB_ALL.forEach(function (d) { if (d.type) s[d.type] = 1; });
    return Object.keys(s).sort(function (a, b) { return a.localeCompare(b, 'zh-CN'); });
  })();
  var CATS = (function () {
    var s = {};
    LIB_ALL.forEach(function (d) { if (d.cat) s[d.cat] = 1; });
    return Object.keys(s).sort(function (a, b) { return a.localeCompare(b, 'zh-CN'); });
  })();

  function displayTitle(t, d) {
    var s = String(t || '')
      .replace(/\.(?:pdf|html?|docx?|pptx?|xlsx?)$/i, '')
      .replace(/_/g, ' ')
      .replace(/([a-z])([A-Z])/g, '$1 $2')
      .replace(/([A-Za-z])(\d{4})/g, '$1 $2')
      .replace(/(\d{4})(?=[A-Z][a-z])/g, '$1 ')
      .replace(/\s+/g, ' ')
      .replace(/\s+([)\].,;:])/g, '$1')
      .trim();
    if (!s) return '未命名文献';
    if (/^(?:INDEX|文件清单|文献清单|可视化报告)$/i.test(s) && d) {
      var label = s.toUpperCase() === 'INDEX' ? '文献索引' : s;
      var scope = d.cat || d.collName || '当前专题';
      if (d.file) {
        var parts = String(d.file).split('/');
        var parent = parts.length > 1 ? parts[parts.length - 2].replace(/^\d+_/, '') : '';
        if (parent && parent !== 'library') scope = parent;
      }
      return scope + ' · ' + label;
    }
    if (d && TITLE_COUNTS[s.toLowerCase()] > 1 && d.year && s.indexOf(String(d.year)) === -1) {
      s += '（' + d.year + '）';
    }
    return s;
  }
  var TITLE_COUNTS = {};
  LIB_ALL.forEach(function (d) {
    var key = displayTitle(d.title).toLowerCase();
    TITLE_COUNTS[key] = (TITLE_COUNTS[key] || 0) + 1;
  });
  function fmtSize(kb) { return kb >= 1024 ? (kb / 1024).toFixed(1) + ' MB' : kb + ' KB'; }

  /* ---------- 状态 ---------- */
  var state = { q: '', side: 'all', coll: 'all', cat: 'all', type: 'all', year: 'all', jurisdiction: 'all', legalType: 'all', china: 'all', sort: 'topic', selectedId: null, rows: [] };
  var validSides = { all: 1, EU: 1, CN: 1, INTL: 1 };
  var validColls = { all: 1, '01': 1, '02': 1, '03': 1, '04': 1, '05': 1, '06': 1, '07': 1, '08': 1, '09': 1 };
  var validSorts = { topic: 1, desc: 1, asc: 1, title: 1 };

  /* ---------- DOM ---------- */
  var elQ = document.getElementById('f-q');
  var elSide = document.getElementById('f-side');
  var elColl = document.getElementById('f-coll');
  var elCat = document.getElementById('f-cat');
  var elType = document.getElementById('f-type');
  var elYear = document.getElementById('f-year');
  var elJurisdiction = document.getElementById('f-jurisdiction');
  var elLegalType = document.getElementById('f-legal-type');
  var elChina = document.getElementById('f-china');
  var elSort = document.getElementById('f-sort');
  var JURISDICTIONS = [], LEGAL_TYPES = [];
  var elCount = document.getElementById('result-count');
  var elChips = document.getElementById('chip-row');
  var elList = document.getElementById('result-list');
  var elDetail = document.getElementById('detail-pane');
  var elDetailInner = document.getElementById('detail-inner');
  var mobileQuery = window.matchMedia('(max-width: 900px)');

  /* ---------- 控件选项 ---------- */
  function fillSelect(sel, options, current) {
    sel.innerHTML = options.map(function (o) {
      return '<option value="' + esc(o.v) + '"' + (o.v === current ? ' selected' : '') + '>' + esc(o.t) + '</option>';
    }).join('');
  }

  function fillCats() {
    var s = {};
    LIB_ALL.forEach(function (d) {
      if (d.cat && (state.coll === 'all' || d.coll === state.coll)) s[d.cat] = 1;
    });
    var cats = Object.keys(s).sort(function (a, b) { return a.localeCompare(b, 'zh-CN'); });
    fillSelect(elCat, [{ v: 'all', t: '全部分类' }].concat(cats.map(function (c) { return { v: c, t: c }; })), state.cat);
  }

  fillSelect(elColl, [{ v: 'all', t: '全部专题' }].concat(
    COLL_ORDER.filter(function (c) { return COLL_DEFS[c]; }).map(function (c) {
      return { v: c, t: c + ' ' + COLL_DEFS[c].name + '（' + COLL_DEFS[c].count + '）' };
    })
  ), 'all');
  fillSelect(elType, [{ v: 'all', t: '全部类型' }].concat(TYPES.map(function (t) { return { v: t, t: t }; })), 'all');
  fillCats();
  fillSelect(elYear, [{ v: 'all', t: '全部年份' }].concat(YEARS.map(function (y) { return { v: y, t: y + ' 年' }; })), 'all');
  function fillScopeControls() {
    var jurisdictions = {}, legalTypes = {};
    LIB_ALL.forEach(function (d) {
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
  fillSelect(elSort, [
    { v: 'topic', t: '学理层级 · 重要性（推荐）' },
    { v: 'desc', t: '日期 ↓ 新→旧' },
    { v: 'asc', t: '日期 ↑ 旧→新' },
    { v: 'title', t: '标题字母' }
  ], 'topic');

  document.getElementById('search-icon').innerHTML = Site.icon('search');
  var btnReset = document.getElementById('btn-reset');
  btnReset.innerHTML = Site.icon('reset') + '<span>重置</span>';
  var btnCsv = document.getElementById('btn-csv');
  btnCsv.innerHTML = Site.icon('download') + '<span>导出 CSV</span>';

  /* ---------- URL 参数 ---------- */
  function fromURL() {
    var p = new URLSearchParams(location.search);
    if (p.has('q')) state.q = p.get('q').slice(0, 200);
    if (p.has('side') && validSides[p.get('side')]) state.side = p.get('side');
    if (p.has('coll') && validColls[p.get('coll')]) state.coll = p.get('coll');
    if (p.has('cat') && (p.get('cat') === 'all' || CATS.indexOf(p.get('cat')) !== -1)) state.cat = p.get('cat');
    if (p.has('type') && (p.get('type') === 'all' || TYPES.indexOf(p.get('type')) !== -1)) state.type = p.get('type');
    if (p.has('year')) {
      var y = p.get('year');
      if (y === 'all' || YEARS.indexOf(y) !== -1) state.year = y;
    }
    if (p.has('jurisdiction') && (p.get('jurisdiction') === 'all' || JURISDICTIONS.indexOf(p.get('jurisdiction')) !== -1)) state.jurisdiction = p.get('jurisdiction');
    if (p.has('legalType') && (p.get('legalType') === 'all' || LEGAL_TYPES.indexOf(p.get('legalType')) !== -1)) state.legalType = p.get('legalType');
    if (p.has('china') && ['all', 'yes', 'no'].indexOf(p.get('china')) !== -1) state.china = p.get('china');
    if (p.has('sort') && validSorts[p.get('sort')]) state.sort = p.get('sort');
    if (p.has('id')) {
      var id = p.get('id');
      if (LIB_ALL.some(function (d) { return d.id === id; })) state.selectedId = id;
    }
  }

  function toURL(push) {
    var p = new URLSearchParams();
    if (state.q) p.set('q', state.q);
    if (state.side !== 'all') p.set('side', state.side);
    if (state.coll !== 'all') p.set('coll', state.coll);
    if (state.cat !== 'all') p.set('cat', state.cat);
    if (state.type !== 'all') p.set('type', state.type);
    if (state.year !== 'all') p.set('year', state.year);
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

  /* ---------- 检索 ---------- */
  function haystack(d) {
    var parts = [d.title, d.originalTitle, d.authors, d.inst, d.side, d.cat, d.type, d.collName];
    if (d.tags) parts = parts.concat(d.tags);
    return Site.norm(parts.filter(Boolean).join(' '));
  }
  var HAY = {};
  function getHay(d) {
    var v = HAY[d.id];
    if (v === undefined) {
      v = haystack(d);
      HAY[d.id] = v;
    }
    return v;
  }

  function compareDescDate(a, b) {
    var da = SORT_DATE[a.id] || '', db = SORT_DATE[b.id] || '';
    if (da && !db) return -1;
    if (!da && db) return 1;
    return da < db ? 1 : (da > db ? -1 : 0);
  }
  function compareAscDate(a, b) {
    var da = SORT_DATE[a.id] || '', db = SORT_DATE[b.id] || '';
    if (da && !db) return -1;
    if (!da && db) return 1;
    return da < db ? -1 : (da > db ? 1 : 0);
  }
  function applyFilters() {
    var compiled = SemanticSearch.compile ? SemanticSearch.compile(state.q) : null;
    var q = compiled ? compiled.q : Site.norm(state.q.trim());
    var scores = {};
    var usedFuzzy = false;
    var candidates = [];
    for (var i = 0; i < LIB_ALL.length; i++) {
      var d = LIB_ALL[i];
      if (state.side !== 'all' && d.side !== state.side) continue;
      if (state.coll !== 'all' && d.coll !== state.coll) continue;
      if (state.cat !== 'all' && d.cat !== state.cat) continue;
      if (state.type !== 'all' && d.type !== state.type) continue;
      if (state.year !== 'all' && String(d.year) !== state.year) continue;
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
        var sc = SemanticSearch.scoreCompiled ? SemanticSearch.scoreCompiled(getHay(c), getTitleNorm(c), compiled, false) : SemanticSearch.score(getHay(c), c.title, q);
        if (sc >= 0) { scores[c.id] = sc; rows.push(c); }
      }
      if (!rows.length) {
        for (var k = 0; k < candidates.length; k++) {
          var c2 = candidates[k];
          var sc2 = SemanticSearch.scoreCompiled ? SemanticSearch.scoreCompiled(getHay(c2), getTitleNorm(c2), compiled, true) : SemanticSearch.score(getHay(c2), c2.title, q, true);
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
      var rank = genreRank(a) - genreRank(b);
      if (rank) return rank;
      var ta = topicKey(a), tb = topicKey(b);
      return (ta < tb ? -1 : (ta > tb ? 1 : 0)) || compareDescDate(a, b) || cmpZh(a.title || '', b.title || '');
    });
    else if (q) rows.sort(function (a, b) { return scores[b.id] - scores[a.id]; });
    else if (state.sort === 'topic') rows.sort(browseCompare);
    else if (state.sort === 'desc') rows.sort(function (a, b) { return compareDescDate(a, b) || cmpZh(a.title || '', b.title || ''); });
    else if (state.sort === 'asc') rows.sort(function (a, b) { return compareAscDate(a, b) || cmpZh(a.title || '', b.title || ''); });
    else rows.sort(function (a, b) { return cmpZh(a.title || '', b.title || ''); });
    state.rows = rows;

    if (state.selectedId && !rows.some(function (r) { return r.id === state.selectedId; })) {
      closeDetail(true);
    }
    renderAll();
    if (!state.selectedId && !mobileQuery.matches && rows.length) {
      selectItem(rows[0].id, false, false, true);
    }
  }

  /* ---------- 渲染 ---------- */
  var COLL_BANNERS = {
    '01': { file: 'european-parliament.webp', w: 800, h: 500, pos: 'center 62%' },
    '02': { file: 'eu-flags.webp', w: 1080, h: 675, pos: 'center 35%' },
    '03': { file: 'eu-china-summit-2025.webp', w: 1600, h: 900, pos: 'center 26%' },
    '04': { file: 'eu-china-summit-2025.webp', w: 1600, h: 900, pos: 'center 26%' },
    '05': { file: 'research-library.webp', w: 800, h: 500, pos: 'center 34%' },
    '06': { file: 'research-library.webp', w: 800, h: 500, pos: 'center 34%' },
    '07': { file: 'europa-building.webp', w: 960, h: 720, pos: 'center 45%' },
    '08': { file: 'european-parliament.webp', w: 800, h: 500, pos: 'center 62%' },
    '09': { file: 'europa-building.webp', w: 960, h: 720, pos: 'center 45%' }
  };
  function renderCollectionBanner() {
    var banner = document.getElementById('collection-banner');
    var cfg = COLL_BANNERS[state.coll];
    if (state.coll === 'all' || !cfg) {
      if (banner) banner.remove();
      return;
    }
    if (!banner) {
      banner = document.createElement('img');
      banner.id = 'collection-banner';
      banner.className = 'collection-banner';
      banner.loading = 'eager';
      banner.decoding = 'async';
      document.querySelector('.app-head').appendChild(banner);
    }
    var src = 'assets/photos/' + cfg.file;
    if (banner.getAttribute('src') !== src) {
      banner.src = src;
      var base = src.replace(/\.webp$/, '');
      var srcset = base + '-640.webp 640w, ' + src + ' ' + cfg.w + 'w';
      if (cfg.w > 960 && cfg.file !== 'europa-building.webp') srcset = base + '-640.webp 640w, ' + base + '-960.webp 960w, ' + src + ' ' + cfg.w + 'w';
      banner.srcset = srcset;
      banner.sizes = '100vw';
    }
    banner.dataset.coll = state.coll;
    banner.style.objectPosition = cfg.pos;
    banner.alt = COLL_DEFS[state.coll].name + '专题配图';
    banner.width = cfg.w;
    banner.height = cfg.h;
  }
  function renderAll() {
    renderCollectionBanner();
    renderCount();
    renderChips();
    renderList();
    syncControls();
    toURL();
  }

  function renderCount() {
    var total = window.LibraryData && !window.LibraryData.isFull() ? Math.max(TOTAL_EXPECTED, LIB_ALL.length) : LIB_ALL.length;
    elCount.textContent = '结果 ' + state.rows.length + ' / ' + total + ' 条' + (state.fuzzy ? '（含模糊匹配）' : '');
  }

  var CHIP_DEFS = [
    { key: 'q', label: function () { return '检索：“' + state.q + '”'; } },
    { key: 'side', label: function () { return '侧别：' + state.side; } },
    { key: 'coll', label: function () { return '专题：' + state.coll + ' ' + (COLL_DEFS[state.coll] ? COLL_DEFS[state.coll].name : ''); } },
    { key: 'cat', label: function () { return '分类：' + state.cat; } },
    { key: 'type', label: function () { return '类型：' + state.type; } },
    { key: 'year', label: function () { return '年份：' + state.year; } },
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
        html += '<button type="button" class="filter-chip" data-chip="' + esc(c.key) + '" aria-label="清除筛选：' + esc(label) + '">' +
          '<span class="filter-chip-label">' + esc(label) + '</span></button>';
      }
    });
    elChips.innerHTML = html;
  }

  function sideBadge(side) {
    var cls = side === 'EU' ? 'badge-eu' : side === 'CN' ? 'badge-cn' : 'badge-src';
    return '<span class="badge ' + cls + '">' + esc(side) + '</span>';
  }

  var PAGE_SIZE = 40;
  var renderedCount = 0;
  var loadMoreNode = null;

  function rowHTML(d) {
    var sel = d.id === state.selectedId;
    var inst = d.inst || d.cat || '';
    return '<li><a class="result-row' + (sel ? ' selected' : '') + '" id="opt-' + esc(d.id) + '" data-id="' + esc(d.id) + '" href="?id=' + encodeURIComponent(d.id) + '"' + (sel ? ' aria-current="true"' : '') + '>' +
      '<span class="row-num">' + NUM[d.id] + '</span>' +
      '<span class="row-main">' +
        '<span class="row-meta">' + sideBadge(d.side) +
          '<span class="badge badge-src">' + esc(d.coll) + ' ' + esc(d.collName) + '</span>' +
          '<span class="badge badge-fmt">' + esc(d.fmt.toUpperCase()) + '</span>' +
          '<span class="row-date">' + esc(Site.formatDate(d.date)) + '</span>' +
        '</span>' +
        '<span class="row-title-zh">' + esc(displayTitle(d.title, d)) + '</span>' +
        (inst ? '<span class="row-title-en">' + esc(inst) + (d.type ? ' · ' + esc(d.type) : '') + '</span>' : '') +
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
        '<li class="empty-state"><p>没有符合条件的文献记录。</p>' +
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
    if (renderedCount >= state.rows.length) {
      if (window.LibraryData && !window.LibraryData.isFull()) {
        if (loadMoreNode) {
          var btn = loadMoreNode.querySelector('[data-act="loadmore"]');
          if (btn) { btn.disabled = true; btn.textContent = '正在加载后续分片…'; }
        }
        window.LibraryData.ensureFull().then(function () { loadMore(); });
      }
      return;
    }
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
    elColl.value = state.coll;
    elCat.value = state.cat;
    elType.value = state.type;
    elYear.value = state.year;
    elJurisdiction.value = state.jurisdiction;
    elLegalType.value = state.legalType;
    elChina.value = state.china;
    elSort.value = state.sort;
  }

  /* ---------- 详情 ---------- */
  function findItem(id) {
    for (var i = 0; i < LIB_ALL.length; i++) if (LIB_ALL[i].id === id) return LIB_ALL[i];
    return null;
  }

  function detailHTML(d) {
    var fileUrl = d.external ? (d.hosted ? d.file : (d.url || d.file || d.src)) : Site.fileUrl(d.file);
    var pdfUrl = d.hosted && String(d.fmt).toLowerCase() === 'pdf' && Site.resolvePdfUrl ? Site.resolvePdfUrl(d.file) : fileUrl;
    var directDl = Site.isDownloadOnlyPdf ? Site.isDownloadOnlyPdf(pdfUrl) : false;
    var tags = (d.tags || []).map(function (t) {
      return '<button type="button" class="tag-chip" data-search="' + esc(t) + '">' + esc(t) + '</button>';
    }).join('');

    var openBtn = directDl
      ? '<a class="btn" href="' + esc(pdfUrl) + '" download rel="noopener">' + Site.icon('download') + '<span>下载 PDF</span></a>'
      : '<a class="btn" href="' + esc(fileUrl) + '" target="_blank" rel="noopener">' + Site.icon('external') + '<span>新窗口打开</span></a>';
    var actions =
      '<button type="button" class="btn" data-act="copylink">' + Site.icon('link') + '<span>复制链接</span></button>' +
      '<button type="button" class="btn" data-act="copycite">' + Site.icon('copy') + '<span>复制文献信息</span></button>' +
      '<button type="button" class="btn" data-act="print">' + Site.icon('print') + '<span>打印摘要</span></button>' +
      openBtn;

    return '' +
      '<button type="button" class="icon-btn detail-close" data-act="close" aria-label="关闭详情">' + Site.icon('close') + '</button>' +
      '<div class="detail-top">' + sideBadge(d.side) +
        '<span class="badge badge-src">' + esc(d.coll) + ' · ' + esc(d.collName) + '</span>' +
        '<span class="badge badge-fmt">' + (d.external && !d.hosted ? '在线资源' : esc(d.fmt.toUpperCase()) + ' · ' + esc(fmtSize(d.sizeKB))) + '</span>' +
        '<span class="row-date">' + esc(Site.formatDate(d.date)) + '</span>' +
        '<span class="row-date">№ ' + NUM[d.id] + '</span>' +
      '</div>' +
      '<h2 class="detail-title-zh" id="detail-title">' + esc(displayTitle(d.title, d)) + '</h2>' +
      '<p class="detail-title-en" style="font-style:normal;font-family:var(--mono);font-size:12px">' + esc(d.originalTitle && d.originalTitle !== d.title ? d.originalTitle : '') + '</p>' +
      '<div class="detail-actions">' + actions + '</div>' +
      '<div class="tablist" role="tablist" aria-label="文献内容">' +
        '<button type="button" role="tab" id="tab-summary" aria-controls="panel-summary" aria-selected="true">文献信息</button>' +
        '<button type="button" role="tab" id="tab-original" aria-controls="panel-original" aria-selected="false" tabindex="-1">原始文献</button>' +
      '</div>' +
      '<div role="tabpanel" id="panel-summary" aria-labelledby="tab-summary" tabindex="0">' +
        '<dl class="detail-meta-grid">' +
          '<div class="detail-meta-cell"><dt>专题</dt><dd>' + esc(d.coll) + ' ' + esc(d.collName) + '</dd></div>' +
          '<div class="detail-meta-cell"><dt>侧别</dt><dd>' + esc(d.side) + '</dd></div>' +
          '<div class="detail-meta-cell"><dt>日期</dt><dd>' + esc(Site.formatDate(d.date)) + '</dd></div>' +
          (d.adoptedDate ? '<div class="detail-meta-cell"><dt>制定日期</dt><dd>' + esc(d.adoptedDate) + '</dd></div>' : '') +
          (d.versionYear || d.versionNote ? '<div class="detail-meta-cell"><dt>法律版本</dt><dd>' + esc([d.versionYear, d.versionNote].filter(Boolean).join(' · ')) + '</dd></div>' : '') +
          (d.provenanceType ? '<div class="detail-meta-cell"><dt>官方溯源</dt><dd>' + esc(d.provenanceType) + '</dd></div>' : '') +
          '<div class="detail-meta-cell"><dt>类型</dt><dd>' + esc(d.type || '—') + '</dd></div>' +
          '<div class="detail-meta-cell"><dt>格式 / 大小</dt><dd>' + (d.external && !d.hosted ? '在线资源' : esc(d.fmt.toUpperCase()) + ' · ' + esc(fmtSize(d.sizeKB))) + '</dd></div>' +
          (d.authors ? '<div class="detail-meta-cell"><dt>作者</dt><dd>' + esc(d.authors) + '</dd></div>' : '') +
          (d.inst ? '<div class="detail-meta-cell"><dt>机构 / 来源</dt><dd>' + esc(d.inst) + '</dd></div>' : '') +
          (d.cat ? '<div class="detail-meta-cell"><dt>类目</dt><dd>' + esc(d.cat) + '</dd></div>' : '') +
        '</dl>' +
        '<section class="detail-section detail-summary" id="detail-summary"' + ((d.summaryZh || d.summ) ? '' : ' hidden') + '><h3>' + (d.summaryBasis === 'original' ? '内容摘要' : '编目摘要') + '</h3><p>' + esc(d.summaryZh || d.summ || '') + '</p></section>' +
        (tags ? '<div class="detail-section"><div class="detail-tags-block"><div class="detail-tags-row"><span class="detail-tags-label">标签</span>' + tags + '</div></div></div>' : '') +
        '<section class="detail-section related-section" id="related-docs" aria-label="关联文献" hidden></section>' +
      '</div>' +
      '<div role="tabpanel" id="panel-original" aria-labelledby="tab-original" tabindex="0" hidden>' +
        '<div class="original-frame-wrap" id="original-mount">' +
          '<div class="original-frame-bar"><span title="' + esc(d.file) + '">' + esc(d.file) + '</span>' +
          (directDl
            ? '<a class="btn btn-ghost" href="' + esc(pdfUrl) + '" download rel="noopener">' + Site.icon('download') + '<span>下载 PDF</span></a></div>'
            : '<a class="btn btn-ghost" href="' + esc(fileUrl) + '" target="_blank" rel="noopener">' + Site.icon('external') + '<span>新窗口打开</span></a></div>') +
        '</div>' +
      '</div>';
  }

  var originalLoaded = false;
  var currentItem = null;
  var tabRefs = null;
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
      var meta = data.d[d.id] || {};
      var summaryMount = elDetailInner.querySelector('#detail-summary');
      if (summaryMount && meta.z) {
        summaryMount.innerHTML = '<h3>' + (meta.b === 'original' ? '内容摘要' : '编目摘要') + '</h3><p>' + esc(meta.z) + '</p>';
        summaryMount.hidden = false;
      }
      var ids = (data.r[d.id] || []).filter(function (id) { return data.d[id]; }).slice(0, 6);
      if (!ids.length) return;
      var series = data.s[data.m[d.id]];
      var heading = series ? '同系列 · ' + series.name + ' · ' + series.items.length + ' 份' : '同主题与相关资料';
      var links = ids.map(function (id) {
        var meta = data.d[id];
        return '<a class="related-doc-link" href="library.html?coll=' + encodeURIComponent(meta.c) + '&id=' + encodeURIComponent(id) + '">' +
          '<span class="related-doc-year">' + esc(meta.y || meta.d || '—') + '</span>' +
          '<span class="related-doc-title">' + esc(meta.t) + '</span><span aria-hidden="true">→</span></a>';
      }).join('');
      mount.innerHTML = '<div class="related-docs-head"><h3>关联文献</h3><p>' + esc(heading) + '</p></div><div class="related-docs-list">' + links + '</div>';
      mount.hidden = false;
    }).catch(function () {
      if (request === relatedVersion) mount.hidden = true;
    });
  }

  function initTabs(d) {
    tabRefs = {
      d: d,
      tabSummary: elDetailInner.querySelector('#tab-summary'),
      tabOriginal: elDetailInner.querySelector('#tab-original'),
      panelSummary: elDetailInner.querySelector('#panel-summary'),
      panelOriginal: elDetailInner.querySelector('#panel-original')
    };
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
        if (item.external && !item.hosted) {
          var online = document.createElement('div');
          online.className = 'original-missing';
          var onlineLink = item.url || item.file || item.src;
          online.innerHTML = '<p>该资源由原网站在线提供，本站未托管。</p><a class="btn" href="' + esc(onlineLink) + '" target="_blank" rel="noopener">打开原网站</a>';
          mount.appendChild(online);
        } else if (item.hosted && String(item.fmt).toLowerCase() !== 'pdf') {
          var attachment = document.createElement('div');
          attachment.className = 'original-missing';
          attachment.innerHTML = '<p>已托管附件，需下载后打开。</p><a class="btn" href="' + esc(item.file) + '" target="_blank" rel="noopener">下载附件</a>';
          mount.appendChild(attachment);
        } else if (item.external && String(item.fmt).toLowerCase() === 'pdf') {
          var fallback = document.createElement('div');
          fallback.className = 'original-missing';
          var pdfHref = Site.resolvePdfUrl ? Site.resolvePdfUrl(item.file) : item.file;
          var dlOnly = Site.isDownloadOnlyPdf ? Site.isDownloadOnlyPdf(pdfHref) : false;
          var sz = item.sizeKB ? '（约 ' + (item.sizeKB >= 1024 ? (item.sizeKB / 1024).toFixed(1) + ' MB' : item.sizeKB + ' KB') + '）' : '';
          fallback.innerHTML = dlOnly
            ? '<p>原文 PDF 已托管归档' + esc(sz) + '，点击即可直接下载。</p>' +
              '<div style="display:flex;gap:10px;flex-wrap:wrap;justify-content:center">' +
              '<a class="btn btn-primary" href="' + esc(pdfHref) + '" download rel="noopener">' + Site.icon('download') + '<span>下载 PDF</span></a>' +
              '</div>'
            : '<p>原文 PDF 已托管归档' + esc(sz) + '，可新窗口在线打开或直接下载。</p>' +
              '<div style="display:flex;gap:10px;flex-wrap:wrap;justify-content:center">' +
              '<a class="btn btn-primary" href="' + esc(pdfHref) + '" target="_blank" rel="noopener">新窗口打开 PDF</a>' +
              '<a class="btn" href="' + esc(pdfHref) + '" download rel="noopener">直接下载</a>' +
              '</div>';
          mount.appendChild(fallback);
        } else {
          var f = document.createElement('iframe');
          f.loading = 'lazy';
          var fileUrl = Site.fileUrl(item.file);
          f.src = fileUrl;
          f.title = '原始文献：' + displayTitle(item.title, item);
          mount.appendChild(f);
        }
        originalLoaded = true;
      }
    }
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
    elDetailInner.classList.remove('is-entering');
    elDetailInner.innerHTML = detailHTML(d);
    if (!Site.reduceMotion) { void elDetailInner.offsetWidth; elDetailInner.classList.add('is-entering'); }
    initTabs(d);
    if (userInitiated || new URLSearchParams(location.search).has('id')) loadRelated(d);
    else relatedVersion++;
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
    return '<div class="empty-state" style="padding-top:96px"><p id="detail-title" style="font-family:var(--serif);font-size:19px;font-weight:700;color:var(--muted)">选择左侧文献开始阅读</p>' +
      '<p style="font-size:13px">点击列表中的任意文献，查看专题信息与原始文献。</p>' +
      '<div class="detail-quick-links" aria-label="快捷检索">' +
        '<button type="button" class="tag-chip" data-search="中欧关系">中欧关系</button>' +
        '<button type="button" class="tag-chip" data-search="贸易协定">贸易协定</button>' +
        '<button type="button" class="tag-chip" data-search="航天法">航天法</button>' +
      '</div></div>';
  }

  elDetailInner.addEventListener('click', function (ev) {
    var chip = ev.target.closest('[data-search]');
    if (chip) {
      state.q = chip.dataset.search;
      closeDetail(true);
      applyFilters();
      elQ.focus();
      return;
    }
    if (!currentItem) return;
    var d = currentItem;
    var act = ev.target.closest('[data-act]');
    if (act) {
      var a = act.dataset.act;
      if (a === 'copylink') {
        var link = location.pathname + '?id=' + encodeURIComponent(d.id);
        Site.copyText(location.origin === 'null' ? link : location.origin + link, '记录链接已复制');
      } else if (a === 'copycite') {
        var cite = d.title + '. ' + (d.inst ? d.inst + '. ' : '') + d.collName + '专题, ' + (d.type || '文献') +
          (d.date ? ', ' + d.date : '') + '. ' + d.file;
        Site.copyText(cite, '文献信息已复制');
      } else if (a === 'print') window.print();
      else if (a === 'close') requestCloseDetail();
    }
  });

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
  function renderLoadingSkeleton() {
    elList.innerHTML = Array.from({ length: 8 }).map(function () {
      return '<li class="skeleton-row"><span class="skeleton-line w-35"></span><span class="skeleton-line w-85"></span><span class="skeleton-line w-55"></span></li>';
    }).join('');
  }
  elColl.addEventListener('change', function () {
    state.coll = elColl.value;
    state.cat = 'all';
    if (window.LibraryData && !window.LibraryData.isFull() && state.coll !== 'all' && !LIB_ALL.some(function (d) { return d.coll === state.coll; })) {
      elCount.textContent = '正在极速加载专题 ' + state.coll + '…';
      renderLoadingSkeleton();
      var reqColl = state.coll;
      var fn = window.LibraryData.ensureColl ? window.LibraryData.ensureColl(reqColl) : window.LibraryData.ensureFull();
      fn.then(function (items) {
        if (Array.isArray(items)) { rebuildIndexes(items); HAY = {}; TITLE_NORM = {}; }
        if (state.coll === reqColl) { fillCats(); applyFilters(); }
      });
      return;
    }
    fillCats();
    applyFilters();
  });
  window.addEventListener('libraryfull', function (ev) {
    var merged = ev.detail && ev.detail.items;
    if (!Array.isArray(merged)) return;
    rebuildIndexes(merged);
    HAY = {};
    TITLE_NORM = {};
    TOTAL_EXPECTED = LIB_ALL.length;
    fillSelect(elColl, [{ v: 'all', t: '全部专题' }].concat(
      COLL_ORDER.filter(function (c) { return COLL_DEFS[c]; }).map(function (c) {
        return { v: c, t: c + ' ' + COLL_DEFS[c].name + '（' + COLL_DEFS[c].count + '）' };
      })
    ), state.coll);
    fillSelect(elType, [{ v: 'all', t: '全部类型' }].concat(TYPES.map(function (t) { return { v: t, t: t }; })), state.type);
    fillSelect(elYear, [{ v: 'all', t: '全部年份' }].concat(YEARS.map(function (y) { return { v: y, t: y + ' 年' }; })), state.year);
    fillScopeControls();
    fillCats();
    if (state.coll === 'all' && !state.q && state.side === 'all' && state.cat === 'all' && state.type === 'all' && state.year === 'all' && state.jurisdiction === 'all' && state.legalType === 'all' && state.china === 'all' && state.sort === 'topic') {
      /* 无闪烁平滑追加后续专题记录到 state.rows，不重置当前已浏览位置 */
      state.rows = LIB_ALL.slice();
      renderCount();
      syncLoadMoreBar();
      return;
    }
    renderCount();
    if (state.coll === 'all' || state.q || state.side !== 'all' || state.cat !== 'all' || state.type !== 'all' || state.year !== 'all' || state.jurisdiction !== 'all' || state.legalType !== 'all' || state.china !== 'all' || state.sort !== 'topic') applyFilters();
  });
  elCat.addEventListener('change', function () { state.cat = elCat.value; applyFilters(); });
  elType.addEventListener('change', function () { state.type = elType.value; applyFilters(); });
  elYear.addEventListener('change', function () { state.year = elYear.value; applyFilters(); });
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
    if (k === 'coll') fillCats();
    applyFilters();
  });

  function resetFilters() {
    state.q = ''; state.side = 'all'; state.coll = 'all'; state.cat = 'all'; state.type = 'all'; state.year = 'all'; state.jurisdiction = 'all'; state.legalType = 'all'; state.china = 'all'; state.sort = 'topic';
    fillCats();
    applyFilters();
  }
  btnReset.addEventListener('click', resetFilters);

  /* ---------- CSV 导出（字段用原始标题，不改源数据） ---------- */
  btnCsv.addEventListener('click', function () {
    if (!state.rows.length) { Site.toast('当前没有可导出的记录'); return; }
    var headers = ['ID', '侧别', '日期', '标题（原始）', '专题编号', '专题名称', '区域', '国家与法域', '法律文件类型', '是否涉华', '类目', '类型', '机构', '标签', '格式', '大小KB', '文件路径', '源路径'];
    var rows = state.rows.map(function (d) {
      return [d.id, d.side, d.date, d.title, d.coll, d.collName, d.region || '', d.jurisdiction || '', d.legalType || '', d.chinaRelated ? '是' : '否', d.cat || '', d.type || '', d.inst || '',
        (d.tags || []).join('；'), d.fmt, String(d.sizeKB), d.file, d.src || ''];
    });
    Site.downloadCSV('cea-library-' + Site.todayStamp() + '.csv', headers, rows);
    Site.toast('已导出 ' + rows.length + ' 条记录');
  });

  /* ---------- 列表交互 ---------- */
  /* 悬停预取本地 PDF，点击「原始文献」即可瞬开 */
  var prefetchedPdfs = {};
  elList.addEventListener('pointerenter', function (ev) {
    var row = ev.target && ev.target.closest ? ev.target.closest('a[data-id]') : null;
    if (!row) return;
    var conn = navigator.connection;
    if (conn && (conn.saveData || /2g/.test(conn.effectiveType || ''))) return;
    var item = findItem(row.dataset.id);
    if (!item || !item.file || item.external || String(item.fmt).toLowerCase() !== 'pdf') return;
    var url = Site.fileUrl(item.file);
    if (prefetchedPdfs[url]) return;
    prefetchedPdfs[url] = 1;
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
    state.q = ''; state.side = 'all'; state.coll = 'all'; state.cat = 'all'; state.type = 'all'; state.year = 'all'; state.jurisdiction = 'all'; state.legalType = 'all'; state.china = 'all'; state.sort = 'topic';
    state.selectedId = null; state.rows = [];
    fromURL();
    fillCats();
    syncControls();
    applyFilters();
    if (state.selectedId) selectItem(state.selectedId, false);
  });

  /* ---------- 启动 ---------- */
  Site.initHeader('library');
  Site.initFooter({
    stats: '文献 ' + LIB_ALL.length + ' 条（' +
      COLL_ORDER.filter(function (c) { return COLL_DEFS[c]; }).map(function (c) {
        return COLL_DEFS[c].name + ' ' + COLL_DEFS[c].count;
      }).join(' / ') + '）',
    latestYear: LIB_ALL.reduce(function (a, b) { return String(a.date) > String(b.date) ? a : b; }).date
  });

  fromURL();
  fillCats();
  syncControls();
  elDetailInner.innerHTML = placeholderHTML();
  applyFilters();
  elList.removeAttribute('aria-busy');
  if (state.selectedId && (!currentItem || currentItem.id !== state.selectedId)) selectItem(state.selectedId, false);
  else if (!state.selectedId) syncDetailMode();
})();
