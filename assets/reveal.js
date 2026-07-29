/* ============================================================
   holibob.tech 2.0 — reveal.js
   One IntersectionObserver for every animated component on the
   page. Replaces the four near-identical IIFEs the components
   originally shipped with.

   Markup contract:
     data-hb-reveal            on the component root — adds
                               .hb-in-view when 40% of it is
                               visible, once, then unobserves.
     data-count-to="70"        on any descendant — counts 0 → 70.
     data-count-delay="250"    ms to wait before counting (opt).
     data-count-duration="900" ms the count takes (opt).
     data-count-suffix="%"     appended to the value (opt).

   Respects prefers-reduced-motion: components resolve to their
   final state immediately and counters print their target.
   ============================================================ */
(function () {
  'use strict';

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function countUp(el) {
    var target = parseInt(el.getAttribute('data-count-to'), 10);
    var suffix = el.getAttribute('data-count-suffix');
    if (suffix === null) suffix = '%';

    if (isNaN(target)) return;

    if (reduced) {
      el.textContent = target + suffix;
      return;
    }

    var delay = parseInt(el.getAttribute('data-count-delay'), 10) || 0;
    var duration = parseInt(el.getAttribute('data-count-duration'), 10) || 900;

    setTimeout(function () {
      var start = null;
      function step(ts) {
        if (start === null) start = ts;
        var p = Math.min((ts - start) / duration, 1);
        var eased = 1 - Math.pow(1 - p, 3); // ease-out cubic
        el.textContent = Math.round(eased * target) + suffix;
        if (p < 1) requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    }, delay);
  }

  function activate(root) {
    root.classList.add('hb-in-view');
    Array.prototype.forEach.call(
      root.querySelectorAll('[data-count-to]'),
      countUp
    );
  }

  function init() {
    var roots = document.querySelectorAll('[data-hb-reveal]');
    if (!roots.length) return;

    if (reduced || !('IntersectionObserver' in window)) {
      Array.prototype.forEach.call(roots, activate);
      return;
    }

    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        activate(entry.target);
        io.unobserve(entry.target);
      });
    }, { threshold: 0.4 });

    Array.prototype.forEach.call(roots, function (root) {
      io.observe(root);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
