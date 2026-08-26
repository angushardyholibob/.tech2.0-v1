/* ============================================================
   holibob.tech 2.0 — demo-handover.js
   Softens the jump to the demo site.

   Markup contract:
     data-demo-handover   on the link. On a plain left click the
                          page body fades out, the nav stays put
                          with its loading line running, and the
                          navigation fires once the fade has played.

   Why it reads as connected: the browser goes on painting this
   document until the demo site's first response, so whatever is
   left standing here — the header bar, its rule, the lockup — is
   what the visitor looks at while the demo loads, instead of a
   white flash. The CSS lives in the page's own <style> block,
   under "handover to the demo site".

   Modified and non-primary clicks (cmd/ctrl/shift/alt, middle
   button) are left alone so open-in-new-tab still works, and
   under prefers-reduced-motion the link is left to behave
   normally. Without JS it is an ordinary link either way.
   ============================================================ */
(function () {
  'use strict';

  var FADE = 280; // ms — must match the .page transition in the CSS

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function init() {
    var links = document.querySelectorAll('[data-demo-handover]');
    if (!links.length || reduced) return;

    var leaving = false;

    Array.prototype.forEach.call(links, function (link) {
      link.addEventListener('click', function (e) {
        if (e.defaultPrevented) return;
        if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;

        e.preventDefault();
        if (leaving) return;
        leaving = true;

        document.documentElement.classList.add('demo-leaving');
        setTimeout(function () {
          window.location.href = link.href;
        }, FADE);
      });
    });

    // Coming back via the back button can restore the faded-out page from
    // the bfcache, so clear the class whenever this page is shown again.
    window.addEventListener('pageshow', function () {
      leaving = false;
      document.documentElement.classList.remove('demo-leaving');
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
