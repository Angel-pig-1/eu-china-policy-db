(function () {
  'use strict';

  var RAW_CONCEPTS = [
    { keys: ['多元化', '贸易多元化', '供应多元化', 'diversifyeu', 'diversification', 'clean trade', 'ctip', 'ctips', '去风险', 'de-risking', 'derisking'], terms: ['多元化', '供应多元化', '贸易多元化', 'diversifyeu', 'diversification', 'diversify', 'clean trade', 'ctip', 'ctips', 'readyeu', 'resourceeu', '去风险', 'de-risking', '高风险依赖', '供应韧性'] },
    { keys: ['关键原材料', '关键矿产', '矿产', '矿业', '稀土', 'critical raw material', 'critical mineral', 'mineral', 'mining', 'rare earth'], terms: ['矿产', '矿业', '关键矿产', '关键原材料', '稀土', '锂', '钴', '镍', '石墨', 'mineral', 'mining', 'critical raw material', 'critical mineral', 'rare earth', 'lithium', 'cobalt', 'nickel', 'graphite', 'raw materials'] },
    { keys: ['人工智能', '机器学习', '算法', 'artificial intelligence', 'machine learning', 'algorithm', 'ai act'], terms: ['人工智能', '机器学习', '算法', 'artificial intelligence', 'machine learning', 'algorithm', 'ai act', 'general-purpose ai', 'ai governance'] },
    { keys: ['人权', '基本权利', '强迫劳动', '现代奴役', 'human rights', 'fundamental rights', 'forced labour', 'forced labor', 'modern slavery'], terms: ['人权', '基本权利', '强迫劳动', '现代奴役', '尽职调查', 'human rights', 'fundamental rights', 'forced labour', 'forced labor', 'modern slavery', 'due diligence'] },
    { keys: ['劳动法', '劳工', '劳动', '就业', '平台劳动', 'labour law', 'labor law', 'labour', 'labor', 'working conditions', 'platform work', 'employment'], terms: ['劳动法', '劳工', '劳动', '就业', '平台劳动', 'labour', 'labor', 'working conditions', 'platform work', 'employment', 'worker'] },
    { keys: ['商标', 'trade mark', 'trademark'], terms: ['商标', 'trade mark', 'trademark', 'trade marks', 'eutm'] },
    { keys: ['专利', 'patent', 'unitary patent', 'european patent'], terms: ['专利', 'patent', 'patents', 'unitary patent', 'european patent', 'patent convention'] },
    { keys: ['数据保护', '个人数据', '隐私', 'data protection', 'personal data', 'privacy', 'gdpr'], terms: ['数据保护', '个人数据', '隐私', 'data protection', 'personal data', 'privacy', 'gdpr', 'data act', 'data governance'] },
    { keys: ['环境', '气候', '碳排放', '碳边境', 'environment', 'climate', 'carbon', 'cbam'], terms: ['环境', '气候', '碳排放', '碳边境', '废物', '生物多样性', 'environment', 'climate', 'carbon', 'cbam', 'waste', 'biodiversity', 'water'] },
    { keys: ['贸易', '关税', '倾销', '出口', '进口', 'trade', 'tariff', 'dumping', 'export', 'import'], terms: ['贸易', '关税', '倾销', '反补贴', '出口', '进口', '供应链', 'trade', 'tariff', 'dumping', 'countervailing', 'export', 'import', 'supply chain'] },
    { keys: ['知识产权', '版权', '商业秘密', '外观设计', 'intellectual property', 'copyright', 'trade secret', 'design'], terms: ['知识产权', '版权', '商业秘密', '外观设计', 'intellectual property', 'copyright', 'trade secret', 'design protection', 'designs'] },
    { keys: ['国家安全', '投资审查', '外商投资', 'national security', 'investment screening', 'foreign investment'], terms: ['国家安全', '投资审查', '外商投资', 'national security', 'investment screening', 'foreign investment', 'foreign direct investment'] },
    { keys: ['数字平台', '数字服务', '数字市场', '平台监管', 'online platform', 'digital service', 'digital market', 'digital platform'], terms: ['数字平台', '数字服务', '数字市场', '平台监管', 'online platform', 'digital service', 'digital market', 'digital platform', 'gatekeeper', 'platform governance'] },
    { keys: ['供应链尽责', '可持续发展尽职', '尽职调查', '尽责', 'csddd', 'csrd', 'corporate sustainability', 'due diligence'], terms: ['供应链', '价值链', '尽职调查', '尽责', '可持续发展', 'csddd', 'csrd', 'corporate sustainability', 'due diligence', 'supply chain', 'value chain'] },
    { keys: ['国家援助', '竞争法', '反垄断', 'state aid', 'competition law', 'antitrust'], terms: ['国家援助', '竞争法', '反垄断', '竞争', 'state aid', 'competition', 'antitrust', 'digital markets'] },
    { keys: ['欧美', '美欧', '跨大西洋', 'transatlantic', 'eu-us', 'us-eu'], terms: ['欧美', '美欧', '跨大西洋', 'transatlantic', 'eu-us', 'us-eu', 'u.s.-eu'] },
    { keys: ['安全防务', '防务', '北约', '国防', 'defense', 'defence', 'nato'], terms: ['安全防务', '防务', '北约', '国防', 'defense', 'defence', 'nato', 'deterrence'] },
    { keys: ['安全', 'security'], terms: ['安全', 'security', 'defense', 'defence', 'deterrence'] },
    { keys: ['电动汽车', '新能源汽车', '电动车', 'electric vehicle', 'electric vehicles', 'bev', 'ev'], terms: ['电动汽车', '新能源汽车', '电动车', '纯电动', 'electric vehicle', 'electric vehicles', 'bev', 'battery electric'] },
    { keys: ['反补贴', '反倾销', '贸易救济', 'anti-subsidy', 'countervailing', 'anti-dumping', 'trade defense'], terms: ['反补贴', '反倾销', '贸易救济', '贸易防御', 'anti-subsidy', 'countervailing', 'anti-dumping', 'trade defense', 'duties'] },
    { keys: ['半导体', '芯片', '出口管制', '两用物项', 'semiconductor', 'chips act', 'export control', 'dual-use'], terms: ['半导体', '芯片', '出口管制', '两用物项', 'semiconductor', 'chips', 'export control', 'dual-use'] },
    { keys: ['中欧投资协定', '投资协定', 'cai'], terms: ['中欧投资协定', '全面投资协定', '投资协定', 'cai', 'comprehensive agreement on investment'] },
    { keys: ['乳制品', '农产品', '猪肉', '烈酒', '白兰地', 'dairy', 'agri-food', 'pork', 'brandy'], terms: ['乳制品', '农产品', '猪肉', '烈酒', '白兰地', 'dairy', 'agri-food', 'pork', 'brandy'] },
    { keys: ['世贸组织', 'wto', '争端解决'], terms: ['wto', '世贸组织', '世界贸易组织', '争端', 'dispute'] },
    { keys: ['经济安全', '去风险', '战略自主', 'economic security', 'strategic autonomy'], terms: ['经济安全', '去风险', '战略自主', '供应链', 'economic security', 'de-risking', 'strategic autonomy'] },
    { keys: ['中国', '中方', '对华', '涉华', 'china', 'chinese', 'prc'], terms: ['中国', '中方', '对华', '涉华', 'china', 'chinese', 'prc', 'people’s republic of china', "people's republic of china"] },
    { keys: ['欧盟委员会', '欧洲议会', '欧盟理事会', '欧洲联盟', '欧洲', '欧盟', 'european commission', 'european parliament', 'european union', 'council of the eu'], terms: ['欧洲', '欧盟', '欧洲联盟', '欧盟委员会', '欧洲议会', '欧盟理事会', 'eu', 'european commission', 'european parliament', 'european union', 'council of the eu', 'european'], broad: true }
  ];

  var STOP = /关于|有关|相关|文件|文献|资料|政策|法规|法律|法案|查找|搜索|我想找|我想|我要|需要|帮我|一下|全部|所有|有哪些|哪些|的|和|与|及|或|是|找|要|能|可以|怎么|如何|怎样|怎么样|监管|规制|介绍|了解|学习|有没有|是什么|哪一些|告诉我|给我|看看|看一下|请问|下载|获取|整理/g;
  var TOKEN_SPLIT = /[^\p{L}\p{N}]+/u;
  var ASCII_WORD = /^[a-z0-9]{4,}$/;
  var ASCII_WORDS_RE = /[a-z0-9]{3,}/g;
  var HAS_CJK = /[\u4e00-\u9fff]/;

  function norm(value) {
    return String(value == null ? '' : value).normalize('NFKC').toLowerCase();
  }

  /* 启动时一次性预归一化、预排序所有概念词与同义词，避免每次查询/每条记录重复计算 */
  var CONCEPTS = RAW_CONCEPTS.map(function (c) {
    var keys = c.keys.map(norm).sort(function (a, b) { return b.length - a.length; });
    var terms = c.terms.map(function (t) {
      var n = norm(t);
      return { t: n, base: 10 + Math.min(4, n.length / 4) };
    }).filter(function (x) { return x.t.length > 0; });
    return { keys: keys, terms: terms, broad: c.broad === true };
  });

  /* 一次查询只编译一次（O(|query|)），所有记录共用编译结果 */
  function compile(query) {
    var q = norm(query).trim();
    if (!q) return null;
    var remaining = q;
    var groups = [];

    for (var i = 0; i < CONCEPTS.length; i++) {
      var concept = CONCEPTS[i];
      var found = false;
      var keys = concept.keys;
      for (var j = 0; j < keys.length; j++) {
        var key = keys[j];
        var idx = remaining.indexOf(key);
        while (idx !== -1) {
          remaining = remaining.slice(0, idx) + ' ' + remaining.slice(idx + key.length);
          found = true;
          idx = remaining.indexOf(key);
        }
      }
      if (found) {
        groups.push({ terms: concept.terms, broad: concept.broad, isConcept: true });
      }
    }

    remaining = remaining.replace(STOP, ' ');
    var rawTokens = remaining.split(TOKEN_SPLIT);
    var tokens = [];
    for (var k = 0; k < rawTokens.length; k++) {
      var tok = rawTokens[k];
      if (!tok) continue;
      tokens.push(tok);
      // 对较长的连续中文自然语言词组（>=4字），自动补充2字切分候选以提升自然语言召回
      if (HAS_CJK.test(tok) && tok.length >= 4 && !/^[a-z0-9]+$/i.test(tok)) {
        var subTerms = [{ t: tok, base: 14 }];
        for (var bi = 0; bi < tok.length - 1; bi++) {
          var bg = tok.slice(bi, bi + 2);
          if (HAS_CJK.test(bg)) subTerms.push({ t: bg, base: 8 });
        }
        groups.push({ terms: subTerms, broad: false, isConcept: false, raw: tok });
      } else {
        groups.push({
          terms: [{ t: tok, base: 10 + Math.min(4, tok.length / 4) }],
          broad: false,
          isConcept: false,
          raw: tok
        });
      }
    }
    if (!groups.length) {
      groups.push({
        terms: [{ t: q, base: 10 + Math.min(4, q.length / 4) }],
        broad: false,
        isConcept: false,
        raw: q
      });
    }

    // 拼写容错只使用原始查询词，避免自动切分出的常见二字词制造伪相关。
    var fuzzyTokens = [];
    var seen = {};
    var addFuzzy = function (w) {
      if (!w || w.length < 2 || seen[w]) return;
      seen[w] = 1;
      fuzzyTokens.push(w);
    };
    for (var fi = 0; fi < tokens.length; fi++) addFuzzy(tokens[fi]);
    if (!tokens.length) addFuzzy(q.replace(/\s+/g, ''));

    return { q: q, groups: groups, fuzzyTokens: fuzzyTokens };
  }

  /* 有界 Damerau-Levenshtein 距离（支持插入、删除、替换、相邻换位），超过 maxDist 立即剪枝 */
  function editDistance(a, b, maxDist) {
    var la = a.length, lb = b.length;
    if (Math.abs(la - lb) > maxDist) return maxDist + 1;
    var prev2 = null;
    var prev = new Array(lb + 1);
    var curr = new Array(lb + 1);
    for (var j = 0; j <= lb; j++) prev[j] = j;
    for (var i = 1; i <= la; i++) {
      curr[0] = i;
      var rowMin = curr[0];
      var ai = a.charCodeAt(i - 1);
      for (var j2 = 1; j2 <= lb; j2++) {
        var cost = ai === b.charCodeAt(j2 - 1) ? 0 : 1;
        var val = prev[j2] + 1;
        var ins = curr[j2 - 1] + 1;
        var sub = prev[j2 - 1] + cost;
        if (ins < val) val = ins;
        if (sub < val) val = sub;
        if (prev2 && i > 1 && j2 > 1 &&
            ai === b.charCodeAt(j2 - 2) &&
            a.charCodeAt(i - 2) === b.charCodeAt(j2 - 1)) {
          var trans = prev2[j2 - 2] + 1;
          if (trans < val) val = trans;
        }
        curr[j2] = val;
        if (val < rowMin) rowMin = val;
      }
      if (rowMin > maxDist) return maxDist + 1;
      var tmp = prev2;
      prev2 = prev;
      prev = curr;
      curr = tmp || new Array(lb + 1);
    }
    return prev[lb];
  }

  /* 中文短语容错：按顺序子序列匹配（允许跳字/漏字，如「智能法案」命中「人工智能法案」、「欧联盟」命中「欧盟」） */
  function cjkSubsequenceScore(token, text) {
    var len = token.length;
    if (len < 2 || !text) return -1;
    var minHits = len <= 2 ? 2 : (len <= 4 ? len - 1 : Math.ceil(len * 0.67));
    var maxSpan = len <= 3 ? len + 2 : len * 2 + 2;
    if (len >= 4) {
      var anchored = false;
      for (var a = 0; a < len - 1; a++) {
        if (text.indexOf(token.slice(a, a + 2)) !== -1) { anchored = true; break; }
      }
      if (!anchored) return -1;
    }
    // 1) 正向严格有序子序列（允许跳过中间字）
    var pos = 0;
    var hits = 0;
    var first = -1, last = -1;
    for (var i = 0; i < len; i++) {
      var ch = token.charAt(i);
      var idx = text.indexOf(ch, pos);
      if (idx !== -1 && (first === -1 || idx - first <= maxSpan)) {
        if (first === -1) first = idx;
        last = idx;
        hits++;
        pos = idx + 1;
      }
    }
    if (hits >= minHits && last - first <= maxSpan) {
      var spanBonus = Math.max(0, 1 - (last - first - len + 1) / (maxSpan + 1));
      return 3.5 + (hits / len) * 2.5 + spanBonus;
    }
    // 2) 允许错/多字（len >= 4 时至少命中一半连续 2 字片段）
    if (len >= 4) {
      var biHits = 0;
      for (var b = 0; b < len - 1; b++) {
        if (text.indexOf(token.slice(b, b + 2)) !== -1) biHits++;
      }
      if (biHits >= 2 && biHits >= Math.ceil((len - 1) * 0.5)) {
        return 2.5 + (biHits / (len - 1)) * 2.5;
      }
    }
    return -1;
  }

  /* 精确 / 同义词 / OR 回退评分（热路径零正则、零数组拷贝） */
  function scoreCompiled(hayNorm, titleNorm, compiled, allowAny) {
    if (!compiled) return 0;
    if (compiled.q === 'diversifyeu') {
      var diversifyScore = 0;
      if (hayNorm.indexOf('diversifyeu') !== -1) diversifyScore = 140;
      else if (hayNorm.indexOf('多元化') !== -1) diversifyScore = 75;
      else if (hayNorm.indexOf('diversification') !== -1) diversifyScore = 65;
      if (!diversifyScore) return -1;
      if (titleNorm && titleNorm.indexOf('diversifyeu') !== -1) diversifyScore += 50;
      return diversifyScore;
    }
    var groups = compiled.groups;
    var gLen = groups.length;
    var total = 0;
    var matched = 0;
    var eligible = 0;

    for (var i = 0; i < gLen; i++) {
      var g = groups[i];
      if (allowAny && gLen > 1 && g.broad) continue;
      eligible++;
      var best = -1;
      var terms = g.terms;
      for (var j = 0; j < terms.length; j++) {
        var entry = terms[j];
        var t = entry.t;
        if (hayNorm.indexOf(t) !== -1) {
          var val = entry.base;
          if (titleNorm && titleNorm.indexOf(t) !== -1) val += 8;
          if (val > best) best = val;
        }
      }
      if (best < 0 && !allowAny) return -1;
      if (best >= 0) {
        total += best;
        matched++;
      }
    }

    if (!matched) return -1;
    if (allowAny && eligible > 1 && matched < 2) return -1;
    if (titleNorm && titleNorm.indexOf(compiled.q) !== -1) {
      total += 100;
      if (titleNorm.indexOf(compiled.q) === 0) total += 50;
    }
    return total;
  }

  /* 模糊容错评分（仅在精确 + OR 零命中时调用，分值始终低于精确命中） */
  function scoreFuzzy(hayNorm, titleNorm, compiled) {
    if (!compiled || !compiled.fuzzyTokens.length) return -1;
    var fTokens = compiled.fuzzyTokens;
    var asciiWords = null;
    var best = -1;

    for (var i = 0; i < fTokens.length; i++) {
      var tok = fTokens[i];
      if (HAS_CJK.test(tok)) {
        var csTitle = titleNorm ? cjkSubsequenceScore(tok, titleNorm) : -1;
        var csHay = csTitle >= 0 ? csTitle + 2 : cjkSubsequenceScore(tok, hayNorm);
        if (csHay > best) best = csHay;
      } else if (ASCII_WORD.test(tok)) {
        var maxDist = tok.length >= 8 ? 2 : 1;
        if (asciiWords === null) {
          asciiWords = hayNorm.match(ASCII_WORDS_RE) || [];
        }
        var minDist = maxDist + 1;
        for (var w = 0; w < asciiWords.length; w++) {
          var word = asciiWords[w];
          if (Math.abs(word.length - tok.length) > maxDist) continue;
          // 首字符剪枝（长词允许首字符不同以支持换位/错打）
          if (maxDist === 1 && word.charCodeAt(0) !== tok.charCodeAt(0) && word.charCodeAt(1) !== tok.charCodeAt(0)) continue;
          var d = editDistance(tok, word, maxDist);
          if (d < minDist) {
            minDist = d;
            if (d === 0) break;
          }
        }
        if (minDist <= maxDist) {
          var scoreVal = minDist === 0 ? 7 : (minDist === 1 ? 5.5 : 4);
          if (titleNorm && titleNorm.indexOf(tok.slice(0, Math.max(3, tok.length - maxDist))) !== -1) scoreVal += 1.5;
          if (scoreVal > best) best = scoreVal;
        }
      }
    }
    return best;
  }

  /* 兼容旧接口 SemanticSearch.score(haystack, title, query, allowAny) */
  function score(haystack, title, query, allowAny) {
    var compiled = compile(query);
    if (!compiled) return 0;
    return scoreCompiled(norm(haystack), norm(title), compiled, allowAny);
  }

  window.SemanticSearch = {
    norm: norm,
    compile: compile,
    scoreCompiled: scoreCompiled,
    scoreFuzzy: scoreFuzzy,
    score: score
  };
})();
