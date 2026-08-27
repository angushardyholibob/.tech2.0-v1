# holibob.tech 2.0

Static rebuild of the holibob.tech homepage. Designs live in the Paper file
**holibob.tech 2.0**.

```
site/                     the web page — open site/index.html in a browser
  index.html                Version A  ("Increase revenue and customer retention")
                              Photographic: the animated illustrations were
                              replaced by brand photography, so this page loads
                              neither animations.css nor reveal.js
  version-b.html            Version B  ("Earn incremental revenue…")
  version-c.html            Version C  — the full "Q1 - 26 .tech" content spec
                              on Version A's skeleton, with a blue header: the
                              nav is a solid 7708 C bar and the hero band runs
                              out of it. Carries every component in the spec —
                              stat cards, the booking timeline, four customer
                              profiles, the client-type picker, audience tabs,
                              how-it-works, the personalisation tree, the
                              comparison table, supply, platform architecture,
                              testimonials and the demo punch-out
  version-e.html            Version E · imagery — a build of the "Version E —
                              imagery" artboard in the Paper file. A shorter
                              re-cut of C: keeps the blue header, drops the
                              audience tabs, how-it-works, personalisation
                              engine, supply and platform sections, moves the
                              customer profiles below the comparison table, and
                              pulls the flow band in from index.html. Carries
                              the photography — a full-bleed photographic CTA,
                              two mirrored S3 blocks each beside a photo panel,
                              a photograph in place of S4's booking timeline, a
                              photo column beside the comparison table, and the
                              third testimonial as a photo tile
  version-c-brandpack.html  earlier Version C — Version A's content restyled to
                              "The Holibob Brand V11": Pantone grounds, the
                              dots as the supporting graphic, and the pack's
                              own written elements (brand line, proposition,
                              descriptor, "Discover more" CTA)
  assets/
    tokens.css              every colour, type and geometry value — single source of truth
    animations.css          styles for the animated components
    reveal.js               one IntersectionObserver driving all of them
    dots-arc.svg            ┐ generated dot fields for version-c-brandpack —
    dots-distributed.svg    ┘ the concentric rings, and the graduated run
    photos/                 brand photography for Versions A and C, from the Image
                              Library. Every shot is pre-cut to 4:3 at 1272x954
                              (2x the largest slot), so any photo drops into any
                              slot — hero 581, quadrant 636, picker 520 — with
                              nothing to re-measure

server.js                 static file server for site/ — no dependencies
package.json              engines + start script, so Heroku's Node buildpack detects the app
Procfile                  web: node server.js

animations/
  incoming/               ← drop newly built files here, exactly as exported
    hero-static_2.html        raw export behind components/hero-visual.html
    hero-animated_2.html      same design with motion — built, not used
  components/               cleaned, markup-only partials inlined into the pages
    hero-visual.html          S1 product mockup — search, results, revenue, toast, NPS
    spend-per-trip.html       ┐
    excursions-storefront.html│ the S2 quadrant
    booking-window.html       │
    right-product.html        ┘
```

No build step. Open `site/index.html` directly.

## Running and deploying

Locally, either open `site/index.html` in a browser or run the server:

```sh
npm start          # http://localhost:3000
```

The server exists only so the site can deploy to Heroku, whose `heroku/nodejs`
buildpack needs a `package.json` at the repo root to recognise the app at all —
that missing file is the whole reason a plain static tree fails to build there.
It serves `site/` as the web root, which is what keeps the pages' relative
`assets/...` references working unchanged. There are no dependencies; `npm
start` runs `node server.js` and nothing is installed.

`/version-b` resolves to `version-b.html` (and `/version-c` likewise), so every
page has a clean URL.

Heroku deploy, once the app is created and the git remote added:

```sh
git push heroku main
```

A static host — GitHub Pages, Netlify, Cloudflare Pages — would serve this repo
without the server at all. On Pages, set the source to the `site/` directory.

## Adding a new animation

1. Drop the exported file into `animations/incoming/` exactly as it came out.
2. Split it three ways:
   - colours → `site/assets/tokens.css` (reuse an existing token wherever one fits)
   - component CSS → `site/assets/animations.css`
   - markup → `animations/components/<name>.html`, with no `<html>`, `<style>` or
     `<script>` wrapper
3. Put `data-hb-reveal` on the component root. `reveal.js` finds it automatically —
   it adds `.hb-in-view` when 40% of the component is on screen. No new JS.
4. Inline the partial into `site/version-b.html` / `site/version-c-brandpack.html`.
   Versions A and C no longer use the animated components — they run on
   photography, and neither loads `animations.css` or `reveal.js`.

### reveal.js markup contract

| Attribute | Purpose |
|---|---|
| `data-hb-reveal` | on the root — triggers `.hb-in-view` when scrolled into view |
| `data-count-to="70"` | on a descendant — counts up from 0 to 70 |
| `data-count-delay="250"` | ms before the count starts (optional) |
| `data-count-duration="900"` | ms the count runs for (optional) |
| `data-count-suffix="%"` | appended to the value, `%` by default (optional) |

Not every component in `components/` animates — the hero is static and carries
no hooks at all, so `reveal.js` never sees it. It lives alongside the animated
partials because it is assembled the same way, not because it moves.

## House rules

- **Never hardcode a colour.** Everything resolves through `tokens.css`. The
  components originally shipped with their own palette that drifted from brand
  (mint `#dff3ec` against `--color-teal-wash #E6F7F4`, coral `#f4485e` against
  `--color-pink #F4546F`) and disagreed with each other. That is what the token
  file exists to prevent.
- **Match the geometry already on the page.** The quadrant wells are 298px, the
  cards inside them 254px, radii 14px and 10px, no shadows. The hero panel is
  620px, its cards 258px, thumbnails 132px.
- **Watch text contrast on brand colour.** Brand teal on white is ~1.9:1 —
  unreadable at 13px. Figures and small emphasis use `--color-ocean`; pink text
  uses `--color-pink-text`; chips on `--color-cyan` take `--color-ink`, not
  white. The tokens exist because the raw exports get this wrong.
- **One exception to "no shadows":** the hero's booking toast and NPS card
  float over the panel and the white page at once, so they carry elevation.
  Both shadows are `color-mix`ed from `--color-ink` — still no new hex.
- **Always honour `prefers-reduced-motion`.** Components resolve to their final
  state; counters print their target.

## Verifying

Headless screenshot:

```sh
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless --disable-gpu --hide-scrollbars \
  --window-size=1440,4200 --virtual-time-budget=6000 \
  --screenshot=out.png site/index.html
```

Keep `--window-size` at 1440 wide. The page is a fixed 1440px canvas, so at the
headless default of 800px the hero visual sits entirely outside the viewport —
its `IntersectionObserver` never fires and anything it drives looks broken when
it is not.

Note: count-up numbers stay at `0%` in headless screenshots, and any transition
delayed more than ~0.5s will not have started. `setTimeout` fast-forwards under
Chrome's virtual clock but `requestAnimationFrame` and CSS transition progress
are tied to real frame time, so an animated component screenshots half-built —
the animation is fine, the harness just cannot run it. To see the composition,
or to check the counters, either open the page in a real browser or force the
reduced-motion path, which resolves everything synchronously:

```sh
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless --disable-gpu --force-prefers-reduced-motion \
  --virtual-time-budget=4000 --dump-dom site/index.html | grep -o 'data-count-to[^<]*'
```
