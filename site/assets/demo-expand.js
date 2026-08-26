/* ============================================================
   holibob.tech 2.0 — demo-expand.js
   Scroll-linked scale for the demo-site screenshot in S4.

   Markup contract:
     data-demo-expand   on the layout box (.demo). Its first
                        element child is the frame that scales.

   The frame rests at REST and grows to GROWN as its centre
   approaches the centre of the viewport — a small move on purpose,
   read as the shot leaning forward rather than as a zoom. The
   growth is still capped at FILL of the window (whichever of
   width/height binds first) so it can never outrun a short or
   narrow one. Only transforms change, so the page never reflows.

   Sizes come from the *box's* bounding rect, never offsetWidth:
   body carries zoom:1.05, so layout px and on-screen px differ,
   and the rect is the one that matches window.innerWidth/Height.
   The box is untransformed, so its rect is the frame's 1.0 size.

   Under prefers-reduced-motion the frame is pinned at its
   expanded size and no listener is attached.
   ============================================================ */
(function () {
  'use strict';

  var REST = 0.96;  // resting scale, before the block is centred
  var GROWN = 1.02; // scale once the block is centred
  var FILL = 0.97;  // ceiling: fraction of the window the frame may cover
  var RANGE = 0.6;  // how far off-centre (in viewport heights) the ramp starts

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function init() {
    var boxes = document.querySelectorAll('[data-demo-expand]');
    if (!boxes.length) return;

    var items = Array.prototype.map.call(boxes, function (box) {
      return { box: box, frame: box.firstElementChild };
    }).filter(function (item) { return item.frame; });

    // p: 0 at rest, 1 fully expanded. rect is the box's own rect.
    function apply(item, rect, p) {
      if (!rect.width || !rect.height) return;

      var max = Math.min(
        GROWN,
        (window.innerWidth * FILL) / rect.width,
        (window.innerHeight * FILL) / rect.height
      );
      // Never shrink below the resting scale, even in a short window.
      if (max < REST) max = REST;

      var scale = REST + (max - REST) * p;
      item.frame.style.setProperty('--demo-scale', scale.toFixed(4));
      // Keep the CTA the same on-screen size at every scale.
      item.frame.style.setProperty('--demo-cta-scale', (1 / scale).toFixed(4));
    }

    if (reduced) {
      items.forEach(function (item) {
        apply(item, item.box.getBoundingClientRect(), 1);
      });
      return;
    }

    function update() {
      var vh = window.innerHeight;
      items.forEach(function (item) {
        var rect = item.box.getBoundingClientRect();
        var offset = Math.abs((rect.top + rect.height / 2) - vh / 2);
        var p = 1 - Math.min(offset / (vh * RANGE), 1);
        apply(item, rect, p * p * (3 - 2 * p)); // smoothstep
      });
    }

    var queued = false;
    function onScroll() {
      if (queued) return;
      queued = true;
      requestAnimationFrame(function () {
        queued = false;
        update();
      });
    }

    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    update();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
