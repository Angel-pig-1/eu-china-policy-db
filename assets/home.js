/* 首页只消费预计算摘要，避免下载与解析全量档案。 */
(function () {
  'use strict';
  var esc = Site.escapeHTML;
  var summary = typeof ARCHIVE_SUMMARY !== 'undefined' ? ARCHIVE_SUMMARY : null;
  if (!summary) return;
  var policies = summary.policies;
  var library = summary.library;
  var latestDate = summary.latestDate;

  Site.initHeader('home');
  Site.initFooter({
    stats: '政策 ' + policies.total + ' 条（EU ' + policies.EU + ' / CN ' + policies.CN + (policies.INTL ? ' / INTL ' + policies.INTL : '') + '）· 文献 ' + library.total + ' 条',
    latestYear: latestDate
  });
  document.getElementById('hero-search-icon').innerHTML = Site.icon('search');

  var indexStats = [
    { num: policies.total, lbl: '政策索引' },
    { num: library.total, lbl: '文献档案' },
    { num: library.collections.length, lbl: '文献专题' },
    { num: latestDate.slice(5).replace('-', '.'), lbl: '最近收录 ' + latestDate.slice(0, 4) }
  ];
  document.getElementById('index-stats').innerHTML = indexStats.map(function (s) {
    return '<div class="index-stat"><div class="num">' + esc(String(s.num)) + '</div><div class="lbl">' + esc(s.lbl) + '</div></div>';
  }).join('');

  var maxCount = Math.max(1, Math.max.apply(null, policies.years.map(function (d) { return Math.max(d.EU, d.CN); })));
  var yearlyEl = document.getElementById('yearly-chart');
  if (yearlyEl) {
    yearlyEl.innerHTML = policies.years.map(function (d) {
      return '<div class="yearly-row">' +
        '<a class="y-label" href="policies.html?year=' + esc(d.year) + '">' + esc(d.year) + '</a>' +
        '<div class="yearly-bars">' +
          '<a class="yearly-bar-link" href="policies.html?year=' + esc(d.year) + '&side=EU" aria-label="' + esc(d.year) + ' 年 EU 政策 ' + d.EU + ' 条">' +
            '<div class="yearly-bar" style="--w:' + (d.EU / maxCount * 100).toFixed(1) + '%"></div></a>' +
          '<a class="yearly-bar-link" href="policies.html?year=' + esc(d.year) + '&side=CN" aria-label="' + esc(d.year) + ' 年 CN 政策 ' + d.CN + ' 条">' +
            '<div class="yearly-bar cn" style="--w:' + (d.CN / maxCount * 100).toFixed(1) + '%"></div></a>' +
        '</div></div>';
    }).join('');
  }

  var dataKpisEl = document.getElementById('data-feature-kpis');
  if (dataKpisEl) {
    dataKpisEl.innerHTML = [
      { num: policies.total, lbl: '政策记录' },
      { num: library.total, lbl: '文献档案' },
      { num: library.collections.length, lbl: '研究专题' }
    ].map(function (k) {
      return '<div class="df-kpi"><span class="df-num">' + esc(String(k.num)) + '</span><span class="df-lbl">' + esc(k.lbl) + '</span></div>';
    }).join('');
  }

  if (!Site.reduceMotion && 'requestAnimationFrame' in window) {
    var numNodes = document.querySelectorAll('.index-stat .num, .df-kpi .df-num');
    Array.prototype.forEach.call(numNodes, function (node) {
      var raw = (node.textContent || '').trim();
      if (!/^\d+$/.test(raw)) return;
      var target = parseInt(raw, 10);
      if (target < 10) return;
      var start = performance.now();
      var dur = 680;
      node.textContent = '0';
      function tick(now) {
        var p = Math.min(1, (now - start) / dur);
        var eased = 1 - Math.pow(1 - p, 3);
        node.textContent = String(Math.round(target * eased));
        if (p < 1) requestAnimationFrame(tick);
        else node.textContent = raw;
      }
      requestAnimationFrame(tick);
    });
  }

  var seenLatest = {};
  var uniqueLatest = summary.latest.filter(function (d) {
    var k = d.date + '|' + d.title;
    if (seenLatest[k]) return false;
    seenLatest[k] = true;
    return true;
  });
  document.getElementById('latest-list').innerHTML = uniqueLatest.map(function (d) {
    var badgeClass = d.side === 'EU' ? 'badge-eu' : d.side === 'CN' ? 'badge-cn' : 'badge-src';
    return '<li><a class="latest-item" href="' + d.page + '.html?id=' + encodeURIComponent(d.id) + '">' +
      '<span class="li-date">' + esc(Site.formatDate(d.date)) + '</span>' +
      '<span class="row-badge-slot"><span class="badge ' + badgeClass + '">' + esc(d.side) + '</span></span>' +
      '<span><span class="li-title">' + esc(d.title) + '</span>' +
      '<span class="li-sub">' + esc(d.subtitle || '') + '</span></span></a></li>';
  }).join('');

  document.getElementById('coll-grid').innerHTML = library.collections.map(function (d) {
    return '<a class="coll-cell" href="library.html?coll=' + esc(d.no) + '">' +
      '<span class="coll-no">专题 ' + esc(d.no) + '</span><h3>' + esc(d.name) + '</h3>' +
      '<span class="coll-count">' + d.count + ' 条文献</span><span class="coll-arrow">进入专题 →</span></a>';
  }).join('');

  /* CIA 风格极简首屏轮播：支持箭头、底栏切换、键盘左右键、触摸/鼠标滑动与按需加载 */
  (function initHeroCarousel() {
    var root = document.getElementById('hero-carousel');
    if (!root) return;
    var slides = Array.prototype.slice.call(root.querySelectorAll('.hc-slide'));
    var dots = Array.prototype.slice.call(root.querySelectorAll('.hc-dot'));
    var prevBtn = document.getElementById('hc-prev');
    var nextBtn = document.getElementById('hc-next');
    if (slides.length < 2) return;

    function bindImgReveal(imgEl) {
      if (!imgEl || imgEl.getAttribute('data-reveal-bound') === '1') return;
      imgEl.setAttribute('data-reveal-bound', '1');
      if (imgEl.complete && imgEl.naturalWidth > 0) {
        imgEl.classList.add('is-loaded');
        return;
      }
      var retried = false;
      imgEl.addEventListener('load', function () {
        imgEl.classList.add('is-loaded');
      });
      imgEl.addEventListener('error', function () {
        if (retried) return;
        var src = imgEl.getAttribute('src');
        if (!src) return;
        retried = true;
        setTimeout(function () {
          var sep = src.indexOf('?') === -1 ? '?' : '&';
          imgEl.setAttribute('src', src + sep + 'r=1');
        }, 700);
      });
    }

    slides.forEach(function (s) {
      var im = s.querySelector('img');
      if (im) bindImgReveal(im);
    });

    function hydrateSlide(slideEl) {
      if (!slideEl || slideEl.getAttribute('data-hydrated') === '1') return;
      var srcEl = slideEl.querySelector('source[data-srcset]');
      if (srcEl) {
        srcEl.setAttribute('srcset', srcEl.getAttribute('data-srcset'));
        srcEl.removeAttribute('data-srcset');
      }
      var imgEl = slideEl.querySelector('img[data-src]');
      if (imgEl) {
        bindImgReveal(imgEl);
        imgEl.decoding = 'async';
        imgEl.setAttribute('src', imgEl.getAttribute('data-src'));
        imgEl.removeAttribute('data-src');
        if (imgEl.decode) imgEl.decode().then(function () { imgEl.classList.add('is-loaded'); }).catch(function () {});
      }
      slideEl.setAttribute('data-hydrated', '1');
    }

    function hydrateAllRemaining() {
      for (var i = 1; i < slides.length; i++) hydrateSlide(slides[i]);
    }

    var cur = 0;
    var timer = null;
    var paused = false;

    function go(nextIdx) {
      var idx = (nextIdx + slides.length) % slides.length;
      if (idx === cur) return;
      hydrateAllRemaining();
      slides[cur].classList.remove('is-active');
      slides[cur].setAttribute('aria-hidden', 'true');
      dots[cur].classList.remove('is-active');
      dots[cur].setAttribute('aria-selected', 'false');

      cur = idx;
      var active = slides[cur];
      hydrateSlide(active);
      active.classList.add('is-active');
      active.setAttribute('aria-hidden', 'false');
      dots[cur].classList.add('is-active');
      dots[cur].setAttribute('aria-selected', 'true');
    }

    function stop() {
      if (timer) { clearInterval(timer); timer = null; }
    }
    function start() {
      stop();
      if (paused || Site.reduceMotion || document.hidden) return;
      timer = setInterval(function () { go(cur + 1); }, 6500);
    }

    if (prevBtn) prevBtn.addEventListener('click', function () { go(cur - 1); start(); });
    if (nextBtn) nextBtn.addEventListener('click', function () { go(cur + 1); start(); });
    dots.forEach(function (dot) {
      dot.addEventListener('click', function () {
        var to = parseInt(dot.getAttribute('data-to'), 10);
        if (!isNaN(to)) { go(to); start(); }
      });
    });

    root.addEventListener('mouseenter', function () { paused = true; stop(); });
    root.addEventListener('mouseleave', function () { paused = false; start(); });
    root.addEventListener('focusin', function () { paused = true; stop(); });
    root.addEventListener('focusout', function () { paused = false; start(); });
    root.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft') { e.preventDefault(); go(cur - 1); start(); }
      else if (e.key === 'ArrowRight') { e.preventDefault(); go(cur + 1); start(); }
    });
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) stop(); else start();
    });

    var startX = null;
    root.addEventListener('touchstart', function (e) {
      startX = e.touches && e.touches[0] ? e.touches[0].clientX : null;
    }, { passive: true });
    root.addEventListener('touchend', function (e) {
      if (startX === null) return;
      var endX = e.changedTouches && e.changedTouches[0] ? e.changedTouches[0].clientX : startX;
      var dx = endX - startX;
      startX = null;
      if (Math.abs(dx) > 48) { go(dx < 0 ? cur + 1 : cur - 1); start(); }
    }, { passive: true });

    // Silently upgrade Slide 1 from instant inline preview to full 1280px HD on desktop/tablet
    var firstImg = slides[0].querySelector('img');
    var hdSrc = firstImg && firstImg.getAttribute('data-hd-src');
    if (hdSrc && window.matchMedia && window.matchMedia('(min-width: 721px)').matches) {
      var hd = new Image();
      hd.decoding = 'async';
      hd.onload = function () {
        if (hd.naturalWidth > 0) firstImg.src = hdSrc;
      };
      hd.src = hdSrc;
    }

    // Parallel-prefetch Slides 2–4 once page finishes painting so switches are fast
    var warmed = false;
    function warmAll() {
      if (warmed) return;
      warmed = true;
      hydrateAllRemaining();
    }
    setTimeout(warmAll, 350);

    start();
  })();

  /* 首页空闲时静默预缓存政策包与高频专题分片，点击进入可接近秒开 */
  function prefetchArchives() {
    var conn = navigator.connection;
    if (!window.fetch || !('caches' in window)) return;
    if (conn && (conn.saveData || /2g/.test(conn.effectiveType || ''))) return;
    var queue = [
      "data/policies.json.gz?v=fa6d94f117",
      "data/lib/01.json.gz?v=233aebec8d",
      "data/lib/02.json.gz?v=14082d12dd",
      "data/lib/03.json.gz?v=2274cb77f6",
      "data/lib/04.json.gz?v=e9dc046ca0",
      "data/lib/05.json.gz?v=72ee579421",
      "data/lib/06.json.gz?v=48a42893c1",
      "data/lib/07.json.gz?v=959c19874f",
      "data/lib/08.json.gz?v=5393793425",
      "data/lib/09.json.gz?v=d0660ea14a"
];
    caches.open('cea-bundle-v8').then(function (cache) {
      return queue.reduce(function (chain, url) {
        return chain.then(function () {
          return cache.match(url).then(function (hit) {
            if (hit && hit.ok) return;
            return fetch(url, { cache: 'force-cache', priority: 'low' }).then(function (res) {
              if (res && res.ok) return cache.put(url, res);
            });
          });
        });
      }, Promise.resolve());
    }).catch(function () { /* silent optional prefetch */ });
  }
  window.addEventListener('load', function () {
    setTimeout(function () {
      if ('requestIdleCallback' in window) requestIdleCallback(prefetchArchives, { timeout: 3000 });
      else prefetchArchives();
    }, 2200);
  }, { once: true });
})();
