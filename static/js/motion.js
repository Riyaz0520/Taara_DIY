/* TAARAA OS Motion System
 * - Two-way scroll reveals: components fade in on enter, fade out on leave
 * - Smooth inertial wheel scrolling and smooth anchor jumps
 * - Page enter/leave fades (native View Transitions when available, JS fallback otherwise)
 * - Enter/exit animations for the modal root and the daily audit drawer
 * - Image fade-in on load
 * - Scroll progress bar
 */
(function (global) {
  if (typeof document === 'undefined') return;

  var REVEAL_SELECTOR = [
    '.page-heading',
    '.home-search',
    '.store-banner',
    '.dashboard-welcome-banner',
    '.panel',
    '.workspace',
    '.feature-card',
    '.ecom-card',
    '.listing-card',
    '.campaign-row',
    '.desktop-action-card',
    '.desktop-job-card',
    '.desktop-form-card',
    '.ongoing-agency-item-card',
    '.ongoing-individual-item-card',
    '.ongoing-job-card-wrapper',
    '.wallet-withdraw-card',
    '.wallet-mint-balance-card',
    '.proof-accepted-success-card',
    '.auth-card',
    '.dual-proof-card',
    '.board-option-card',
    '.summary-grid > div',
    '.preview-status > div',
    '.ecom-toolbar',
    '.toolbar',
  ].join(', ');

  var OVERLAY_ROOTS = ['taaraa-modal-root', 'taaraa-daily-drawer'];

  var EXCLUDED_ANCESTOR =
    '#taaraa-modal-root, #taaraa-daily-drawer, #taaraa-day-hover-popup, .taaraa-overlay-ghost, .screens-menu, .nav-panel, .profile-menu';

  var STAGGER_STEP_MS = 60;
  var STAGGER_SCROLL_MS = 45;
  var SMOOTH_EASE = 0.12; // per-frame glide factor at 60fps (lower = floatier)
  var SMOOTH_WHEEL_MULTIPLIER = 1;
  var STAGGER_MAX_STEPS = 6;
  var REVEAL_DURATION_MS = 620;
  var LEAVE_DELAY_MS = 150;
  var OVERLAY_EXIT_MS = 170;
  var OVERLAY_ENTER_MS = 420;

  var prefersReduced = false;
  try {
    prefersReduced = Boolean(
      global.matchMedia && global.matchMedia('(prefers-reduced-motion: reduce)').matches
    );
  } catch (e) {}

  // Cross-document View Transitions handle page fades natively when supported.
  var hasNativePageTransitions = 'onpagereveal' in global;

  var raf =
    typeof global.requestAnimationFrame === 'function'
      ? function (fn) { return global.requestAnimationFrame(fn); }
      : function (fn) { return setTimeout(fn, 16); };

  var progressEl = null;
  var scrollRaf = 0;
  var scanRaf = 0;
  var observer = null;

  // -------------------------------------------------------------------------
  // Scroll progress bar
  // -------------------------------------------------------------------------
  function ensureProgressBar() {
    if (progressEl && progressEl.parentNode) return progressEl;
    progressEl = document.getElementById('taaraa-scroll-bar');
    if (!progressEl) {
      progressEl = document.createElement('div');
      progressEl.id = 'taaraa-scroll-bar';
      progressEl.setAttribute('aria-hidden', 'true');
      progressEl.style.opacity = '0';
      progressEl.style.transform = 'scaleX(0)';
      var host = document.body || document.documentElement;
      if (host) host.appendChild(progressEl);
    }
    return progressEl;
  }

  function updateProgressBar() {
    scrollRaf = 0;
    var bar = ensureProgressBar();
    if (!bar) return;
    var doc = document.documentElement;
    var body = document.body;
    var scrollTop = global.pageYOffset || (doc && doc.scrollTop) || (body && body.scrollTop) || 0;
    var scrollHeight = Math.max((doc && doc.scrollHeight) || 0, (body && body.scrollHeight) || 0);
    var clientHeight = global.innerHeight || (doc && doc.clientHeight) || 800;
    var maxScroll = Math.max(0, scrollHeight - clientHeight);
    if (maxScroll <= 12 || scrollTop <= 2) {
      bar.style.opacity = '0';
      bar.style.transform = 'scaleX(0)';
      return;
    }
    var ratio = Math.min(1, Math.max(0.02, scrollTop / maxScroll));
    bar.style.opacity = '1';
    bar.style.transform = 'scaleX(' + ratio.toFixed(4) + ')';
  }

  function onScrollOrResize() {
    if (scrollRaf) return;
    scrollRaf = raf(updateProgressBar);
  }

  // -------------------------------------------------------------------------
  // Reveals: fade in when entering the viewport, fade out when leaving it
  // -------------------------------------------------------------------------
  function clearSettleTimer(el) {
    if (el._taaraaSettle) {
      clearTimeout(el._taaraaSettle);
      el._taaraaSettle = 0;
    }
  }

  function showEl(el, delayMs) {
    if (!el || !el.classList.contains('taaraa-reveal') || el.classList.contains('is-visible')) return;
    clearSettleTimer(el);
    el.style.setProperty('--reveal-delay', (delayMs || 0) + 'ms');
    el.classList.remove('is-above');
    el.classList.add('is-visible');
    // After the fade-in, switch to snappy transitions so hover effects feel instant.
    el._taaraaSettle = setTimeout(function () {
      el._taaraaSettle = 0;
      if (el.classList.contains('is-visible')) el.classList.add('is-settled');
    }, REVEAL_DURATION_MS + (delayMs || 0) + 60);
  }

  function hideEl(el, exitedAbove) {
    if (!el || !el.classList.contains('is-visible')) return;
    clearSettleTimer(el);
    el.classList.toggle('is-above', Boolean(exitedAbove));
    el.classList.remove('is-visible', 'is-settled');
  }

  // Kept for the public API (TaaraaMotion.reveal).
  function markVisible(el) {
    showEl(el, 0);
  }

  function getObserver() {
    if (observer || prefersReduced || typeof global.IntersectionObserver !== 'function') {
      return observer;
    }
    observer = new global.IntersectionObserver(
      function (entries) {
        var showIdx = 0;
        for (var i = 0; i < entries.length; i++) {
          var entry = entries[i];
          var el = entry.target;
          if (entry.isIntersecting) {
            var delay;
            if (el._taaraaFirstDelay != null) {
              // First appearance on page load: grid-aware cascade computed at scan time.
              delay = el._taaraaFirstDelay;
              el._taaraaFirstDelay = null;
            } else {
              delay = Math.min(showIdx, STAGGER_MAX_STEPS) * STAGGER_SCROLL_MS;
              showIdx += 1;
            }
            showEl(el, delay);
          } else {
            el._taaraaFirstDelay = null;
            var rootTop = entry.rootBounds ? entry.rootBounds.top : 0;
            hideEl(el, entry.boundingClientRect.bottom <= rootTop + 1);
          }
        }
      },
      // Components fade out as they slide past the top/bottom edge band.
      { threshold: 0, rootMargin: '-5% 0px -5% 0px' }
    );
    return observer;
  }

  // Index among revealable siblings so grids cascade card by card.
  function siblingIndex(el) {
    var parent = el.parentElement;
    if (!parent) return 0;
    var idx = 0;
    var child = parent.firstElementChild;
    while (child && child !== el) {
      if (child.getAttribute('data-taaraa-motion') === '1') idx += 1;
      child = child.nextElementSibling;
    }
    return idx;
  }

  function scanAndObserve() {
    scanRaf = 0;
    ensureProgressBar();

    var headings = document.querySelectorAll('.page-heading h1');
    for (var h = 0; h < headings.length; h++) {
      headings[h].classList.add('typewriter-heading');
    }

    var nodes = document.querySelectorAll(REVEAL_SELECTOR);
    var io = getObserver();
    var vh = global.innerHeight || (document.documentElement && document.documentElement.clientHeight) || 900;
    var initialIdx = 0;

    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i];
      if (el.getAttribute('data-taaraa-motion') === '1') continue;
      if (typeof el.closest === 'function' && el.closest(EXCLUDED_ANCESTOR)) continue;

      el.setAttribute('data-taaraa-motion', '1');

      if (prefersReduced || !io) continue;

      el.classList.add('taaraa-reveal');

      var inInitialView = false;
      try {
        var rect = el.getBoundingClientRect();
        inInitialView = rect.top < vh * 0.95 && rect.bottom > 0;
      } catch (e) {}

      if (inInitialView) {
        // Cascade above-the-fold content: by sibling position, plus a page-level offset.
        var steps = Math.min(siblingIndex(el) + Math.min(initialIdx, 3), STAGGER_MAX_STEPS);
        initialIdx += 1;
        el._taaraaFirstDelay = steps * STAGGER_STEP_MS;
      }
      io.observe(el);

      // Safety net: anything on screen is shown even if the observer is late.
      (function (targetEl) {
        setTimeout(function () {
          if (targetEl.isConnected === false || targetEl.classList.contains('is-visible')) return;
          try {
            var r = targetEl.getBoundingClientRect();
            var h = global.innerHeight || vh;
            if (r.top < h && r.bottom > 0) showEl(targetEl, 0);
          } catch (e) {
            showEl(targetEl, 0);
          }
        }, 1400);
      })(el);
    }

    scanImages();
  }

  function scheduleScan() {
    if (scanRaf) return;
    scanRaf = raf(scanAndObserve);
  }

  // -------------------------------------------------------------------------
  // Image fade-in
  // -------------------------------------------------------------------------
  function onImgDone(e) {
    var img = e.target;
    img.removeEventListener('load', onImgDone);
    img.removeEventListener('error', onImgDone);
    img.classList.remove('taaraa-img-pending');
    img.classList.add('taaraa-img-loaded');
  }

  function scanImages() {
    if (prefersReduced) return;
    var imgs = document.querySelectorAll('img:not([data-taaraa-img])');
    for (var i = 0; i < imgs.length; i++) {
      var img = imgs[i];
      img.setAttribute('data-taaraa-img', '1');
      // Already-loaded images (cache hits, data URIs) show immediately.
      if (img.complete) continue;
      img.classList.add('taaraa-img-pending');
      img.addEventListener('load', onImgDone);
      img.addEventListener('error', onImgDone);
    }
  }

  // -------------------------------------------------------------------------
  // Overlay enter/exit (modal root, daily drawer)
  // -------------------------------------------------------------------------
  function playOverlayEnter(root) {
    root.classList.remove('taaraa-overlay-enter');
    // Force reflow so the animation restarts if reopened quickly.
    void root.offsetWidth;
    root.classList.add('taaraa-overlay-enter');
    clearTimeout(root._taaraaEnterTimer);
    root._taaraaEnterTimer = setTimeout(function () {
      root.classList.remove('taaraa-overlay-enter');
    }, OVERLAY_ENTER_MS);
  }

  function playOverlayExit(removedNodes) {
    var ghost = document.createElement('div');
    ghost.className = 'taaraa-overlay-ghost';
    ghost.setAttribute('aria-hidden', 'true');
    ghost.setAttribute('inert', '');
    for (var i = 0; i < removedNodes.length; i++) {
      if (removedNodes[i].nodeType === 1) ghost.appendChild(removedNodes[i]);
    }
    if (!ghost.firstChild) return;
    document.body.appendChild(ghost);
    setTimeout(function () {
      if (ghost.parentNode) ghost.parentNode.removeChild(ghost);
    }, OVERLAY_EXIT_MS + 30);
  }

  function watchOverlayRoot(root) {
    if (!root || root._taaraaWatched || typeof global.MutationObserver !== 'function') return;
    root._taaraaWatched = true;
    var wasOpen = root.childElementCount > 0;
    // Root created lazily and filled in the same task (daily drawer): animate its first open.
    if (wasOpen && !prefersReduced) playOverlayEnter(root);

    new global.MutationObserver(function (records) {
      var isOpen = root.childElementCount > 0;
      if (prefersReduced) {
        wasOpen = isOpen;
        return;
      }
      if (isOpen && !wasOpen) {
        playOverlayEnter(root);
      } else if (!isOpen && wasOpen) {
        var removed = [];
        for (var i = 0; i < records.length; i++) {
          var r = records[i].removedNodes;
          for (var j = 0; j < r.length; j++) removed.push(r[j]);
        }
        playOverlayExit(removed);
      }
      // Re-renders while open (drawer redraws) intentionally do not re-animate.
      wasOpen = isOpen;
    }).observe(root, { childList: true });
  }

  function watchOverlayRoots() {
    for (var i = 0; i < OVERLAY_ROOTS.length; i++) {
      watchOverlayRoot(document.getElementById(OVERLAY_ROOTS[i]));
    }
  }

  // -------------------------------------------------------------------------
  // Smooth scrolling: inertial mouse-wheel scrolling + smooth anchor jumps
  // -------------------------------------------------------------------------
  var smooth = { current: 0, target: 0, lastSet: 0, animating: false, lastTime: 0 };

  function scrollEl() {
    return document.scrollingElement || document.documentElement;
  }

  function maxScroll() {
    var se = scrollEl();
    return Math.max(0, se.scrollHeight - (global.innerHeight || se.clientHeight));
  }

  function overlayOpen() {
    for (var i = 0; i < OVERLAY_ROOTS.length; i++) {
      var r = document.getElementById(OVERLAY_ROOTS[i]);
      if (r && r.childElementCount > 0) return true;
    }
    return false;
  }

  // True when the wheel should scroll an inner container (table, panel, menu) instead of the page.
  function innerCanScroll(node, dy) {
    while (node && node.nodeType === 1 && node !== document.body && node !== document.documentElement) {
      if (node.scrollHeight > node.clientHeight + 1) {
        var oy = global.getComputedStyle(node).overflowY;
        if (oy === 'auto' || oy === 'scroll' || oy === 'overlay') {
          if (dy > 0 && node.scrollTop + node.clientHeight < node.scrollHeight - 1) return true;
          if (dy < 0 && node.scrollTop > 0) return true;
        }
      }
      node = node.parentNode;
    }
    return false;
  }

  function setPageScroll(y) {
    var se = scrollEl();
    se.scrollTop = y;
    smooth.lastSet = se.scrollTop;
  }

  function stopSmooth() {
    smooth.animating = false;
    document.documentElement.style.scrollBehavior = '';
  }

  function smoothStep(now) {
    if (!smooth.animating) return;
    // Someone else moved the page (scrollbar drag, keyboard, app code): yield to them.
    if (Math.abs(scrollEl().scrollTop - smooth.lastSet) > 3) {
      stopSmooth();
      return;
    }
    var dt = Math.min(64, Math.max(1, now - (smooth.lastTime || now - 16.67)));
    smooth.lastTime = now;
    var k = 1 - Math.pow(1 - SMOOTH_EASE, dt / 16.67);
    smooth.current += (smooth.target - smooth.current) * k;
    if (Math.abs(smooth.target - smooth.current) < 0.5) {
      smooth.current = smooth.target;
      setPageScroll(smooth.current);
      stopSmooth();
      return;
    }
    setPageScroll(smooth.current);
    raf(smoothStep);
  }

  function smoothScrollTo(y) {
    var dest = Math.max(0, Math.min(maxScroll(), y));
    if (prefersReduced) {
      setPageScroll(dest);
      return;
    }
    if (!smooth.animating) {
      smooth.current = scrollEl().scrollTop;
      smooth.lastSet = smooth.current;
      smooth.lastTime = 0;
      smooth.animating = true;
      // Native smooth behavior would fight our per-frame updates.
      document.documentElement.style.scrollBehavior = 'auto';
      raf(smoothStep);
    }
    smooth.target = dest;
  }

  function onWheel(e) {
    if (e.defaultPrevented || e.ctrlKey || e.metaKey) return;
    if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
    if (overlayOpen()) return;
    var dy = e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? global.innerHeight || 800 : 1);
    if (!dy || innerCanScroll(e.target, dy)) return;
    if (maxScroll() <= 0) return;
    e.preventDefault();
    var base = smooth.animating ? smooth.target : scrollEl().scrollTop;
    smoothScrollTo(base + dy * SMOOTH_WHEEL_MULTIPLIER);
  }

  function headerOffset() {
    var header = document.querySelector('.desktop-app-header');
    if (!header) return 12;
    var pos = global.getComputedStyle(header).position;
    return pos === 'sticky' || pos === 'fixed' ? header.offsetHeight + 12 : 12;
  }

  function scrollToTarget(target) {
    if (typeof target === 'number') {
      smoothScrollTo(target);
      return;
    }
    var el = typeof target === 'string' ? document.querySelector(target) : target;
    if (!el || typeof el.getBoundingClientRect !== 'function') return;
    smoothScrollTo(el.getBoundingClientRect().top + scrollEl().scrollTop - headerOffset());
  }

  function bindSmoothScroll() {
    if (prefersReduced) return;
    global.addEventListener('wheel', onWheel, { passive: false });
    // Any direct user input that scrolls natively cancels the glide.
    global.addEventListener('keydown', stopSmooth, true);
    global.addEventListener('touchstart', stopSmooth, { passive: true });

    // Same-page anchor links glide to their target.
    document.addEventListener('click', function (e) {
      if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey) return;
      var a = e.target && typeof e.target.closest === 'function' ? e.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var id = a.getAttribute('href').slice(1);
      if (!id) return;
      var dest = document.getElementById(decodeURIComponent(id));
      if (!dest) return;
      e.preventDefault();
      scrollToTarget(dest);
      try {
        history.pushState(null, '', '#' + id);
      } catch (err) {}
    });
  }

  // -------------------------------------------------------------------------
  // Page leave (fallback for browsers without native View Transitions)
  // -------------------------------------------------------------------------
  function isInternalNavigation(anchor, e) {
    if (e.defaultPrevented || e.button !== 0) return false;
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return false;
    if (anchor.hasAttribute('download')) return false;
    var target = anchor.getAttribute('target');
    if (target && target !== '_self') return false;
    var href = anchor.getAttribute('href') || '';
    if (!href || href.charAt(0) === '#' || /^(mailto|tel|javascript):/i.test(href)) return false;
    try {
      var url = new URL(anchor.href, global.location.href);
      if (url.origin !== global.location.origin) return false;
      // Same page, different hash: no navigation.
      if (url.pathname === global.location.pathname && url.search === global.location.search && url.hash) {
        return false;
      }
    } catch (err) {
      return false;
    }
    return true;
  }

  function bindNavigation() {
    // Bubble phase, so app handlers that call preventDefault win.
    document.addEventListener('click', function (e) {
      var anchor = e.target && typeof e.target.closest === 'function' ? e.target.closest('a[href]') : null;
      if (!anchor || !isInternalNavigation(anchor, e)) return;

      var bar = ensureProgressBar();
      if (bar) {
        bar.style.opacity = '1';
        bar.style.transform = 'scaleX(0.72)';
      }

      if (prefersReduced || hasNativePageTransitions || !document.body) return;

      e.preventDefault();
      document.body.classList.add('taaraa-nav-leaving');
      var dest = anchor.href;
      setTimeout(function () {
        global.location.href = dest;
      }, LEAVE_DELAY_MS);
    });

    // Restored from back/forward cache: undo the leaving state.
    global.addEventListener('pageshow', function (e) {
      if (e.persisted && document.body) {
        document.body.classList.remove('taaraa-nav-leaving');
        updateProgressBar();
      }
    });
  }

  // -------------------------------------------------------------------------
  // Init
  // -------------------------------------------------------------------------
  function initMotion() {
    ensureProgressBar();
    scanAndObserve();
    updateProgressBar();
    bindNavigation();
    bindSmoothScroll();
    watchOverlayRoots();

    global.addEventListener('scroll', onScrollOrResize, { passive: true });
    global.addEventListener('resize', onScrollOrResize, { passive: true });

    if (typeof global.MutationObserver === 'function' && document.body) {
      var mo = new global.MutationObserver(function () {
        scheduleScan();
        watchOverlayRoots();
        onScrollOrResize();
      });
      mo.observe(document.body, { childList: true, subtree: true });
    }
  }

  global.TaaraaMotion = {
    scan: scanAndObserve,
    updateProgress: updateProgressBar,
    reveal: markVisible,
    scrollTo: scrollToTarget,
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initMotion);
  } else {
    initMotion();
  }
})(typeof window !== 'undefined' ? window : globalThis);
