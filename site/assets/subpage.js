/* ============================================================
   holibob.tech 2.0 — subpage.js
   The scroll-reveal half of the sub-page shell (styles: the "motion"
   block at the foot of subpage.css).

   Markup contract:
     data-hb-r   on anything that should rise into place as it is
                 reached. Siblings that carry it stagger against each
                 other, 90ms apart, three steps at most.

   One IntersectionObserver, no state. Under prefers-reduced-motion the
   CSS never hides anything, so this is left doing nothing visible, and
   without JS the pages are simply the pages.
   ============================================================ */
(function () {
  'use strict';

  var STEP = 90, MAX_STEPS = 3;
  var seen = new Map();
  var roots = document.querySelectorAll('[data-hb-r]');

  Array.prototype.forEach.call(roots, function (el) {
    var i = seen.get(el.parentNode) || 0;
    seen.set(el.parentNode, i + 1);
    if (i) el.style.setProperty('--hb-d', Math.min(i, MAX_STEPS) * STEP + 'ms');
  });

  if (!('IntersectionObserver' in window)) {
    Array.prototype.forEach.call(roots, function (el) { el.classList.add('is-in'); });
    return;
  }

  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      entry.target.classList.add('is-in');
      io.unobserve(entry.target);
    });
  }, { rootMargin: '0px 0px -12% 0px', threshold: 0.12 });

  Array.prototype.forEach.call(roots, function (el) { io.observe(el); });
})();
