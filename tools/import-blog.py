#!/usr/bin/env python3
"""
Import the holibob.tech blog into flat article pages under site/blog/.

The news page used to link every card out to www.holibob.tech/blog/<slug>.
This pulls each of those posts once — body copy, headings, in-body images,
author byline — and writes a static site/blog/<slug>.html that wears the
same shell as careers.html and privacy.html, then repoints the news cards
at the local page.

The pages it writes are ordinary hand-editable HTML and are committed to
the repo; this script is the importer that produced them, not a build step
the site depends on. Re-run it when the blog gains a post.

    python3 tools/import-blog.py            # uses the cache if present
    python3 tools/import-blog.py --refetch  # re-download every post
"""

import html as htmllib
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
NEWS = os.path.join(SITE, "news.html")
OUT = os.path.join(SITE, "blog")
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".blog-cache")
IMG_DIR = os.path.join(SITE, "assets", "photos", "blog")
AUTHOR_DIR = os.path.join(SITE, "assets", "photos", "authors")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124 Safari/537.36"
LIVE = "https://www.holibob.tech/blog/"

REFETCH = "--refetch" in sys.argv


# ---------------------------------------------------------------- fetching

def fetch(url, path, binary=False):
    """Download url to path once; the cache makes re-runs offline and quick."""
    if os.path.exists(path) and os.path.getsize(path) > 0 and not (REFETCH and not binary):
        return open(path, "rb").read() if binary else open(path, encoding="utf-8", errors="replace").read()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    with open(path, "wb") as f:
        f.write(data)
    print("  fetched", url.split("/")[-1][:60])
    return data if binary else data.decode("utf-8", "replace")


# ---------------------------------------------------------------- parsing

def div_block(doc, start_pattern):
    """The inner HTML of the first <div> matching start_pattern, balanced."""
    m = re.search(start_pattern, doc)
    if not m:
        return None
    i = doc.index(">", m.start()) + 1
    depth = 1
    for t in re.finditer(r"<(/?)div\b", doc[i:]):
        depth += -1 if t.group(1) else 1
        if depth == 0:
            return doc[i:i + t.start()]
    return doc[i:]


def read_news_cards():
    """Every card on the news page, in the order the page lists them."""
    doc = open(NEWS, encoding="utf-8").read()
    cards = []
    pattern = re.compile(
        r'<article class="card" data-cat="(?P<cat>[^"]+)">\s*'
        r'<a class="card-link" href="(?P<href>[^"]+)">\s*'
        r'<div class="card-art"><img src="(?P<img>[^"]+)" '
        r'width="(?P<w>\d+)" height="(?P<h>\d+)"[^>]*>\s*</div>\s*'
        r'<div class="card-body">\s*'
        r'<div class="card-meta"><span class="tag">(?P<tag>[^<]+)</span>'
        r'<time datetime="(?P<iso>[^"]+)">(?P<date>[^<]+)</time></div>\s*'
        r"<h3>(?P<title>.*?)</h3>\s*"
        r"(?:<p>(?P<desc>.*?)</p>\s*)?"
        r'<span class="more">',
        re.S,
    )
    for m in pattern.finditer(doc):
        d = m.groupdict()
        href = d["href"]
        # A card points either at the old live blog (the first time this
        # runs) or at the page a previous run wrote. Both give the slug,
        # so the importer stays re-runnable.
        if href.startswith(LIVE):
            d["slug"] = href[len(LIVE):].strip("/")
        elif href.startswith("blog/") and href.endswith(".html"):
            d["slug"] = href[len("blog/"):-len(".html")]
        else:
            continue
        d["desc"] = d["desc"] or ""
        cards.append(d)
    return cards


def text_of(fragment):
    return htmllib.unescape(re.sub(r"<[^>]+>", "", fragment or "")).strip()


def blank(fragment):
    """True for Webflow's spacer nodes — ZWJ, BOM or nbsp and nothing else."""
    t = text_of(fragment).replace("‍", "").replace("﻿", "").replace("\xa0", " ")
    return not t.strip()


# ------------------------------------------------------------- body rewrite

KEEP_BARE = {"p", "h2", "strong", "em", "b", "i", "ul", "ol", "li", "blockquote", "br", "figure", "figcaption"}


def local_image(url, directory, prefix=""):
    """Download a CDN image beside the site and return its file name.

    An image already on disk is never re-downloaded, even under
    --refetch: the byline photographs came off the old blog at up to
    1200px for a 44px avatar and were resized in place to 176px after
    the first import (`sips -Z 176`), which a re-download would undo.
    """
    name = urllib.parse.unquote(url.split("/")[-1].split("?")[0])
    name = re.sub(r"^[0-9a-f]{16,}_", "", name)          # drop Webflow's asset hash
    name = re.sub(r"-p-\d+(?=\.\w+$)", "", name)          # drop its responsive suffix
    name = re.sub(r"[^A-Za-z0-9.]+", "-", name).strip("-").lower()
    name = prefix + name
    fetch(url, os.path.join(directory, name), binary=True)
    return name


def rewrite_body(raw):
    """Webflow rich text -> the small, clean subset the article page styles."""
    b = raw

    # Pictures. Webflow wraps most of them in its own <figure> and leaves
    # others loose in a paragraph; both become one figure of ours. They
    # are parked as placeholders first so that the attribute-stripping
    # pass below cannot touch them and so a Webflow figure cannot end up
    # nested inside the figure built for the image it contains.
    figures = []

    def park(src_url, caption_html=""):
        name = local_image(htmllib.unescape(src_url), IMG_DIR)
        caption = ""
        if caption_html and not blank(caption_html):
            caption = f"<figcaption>{caption_html.strip()}</figcaption>"
        figures.append(
            f'<figure><img src="../assets/photos/blog/{name}" alt="" '
            f'loading="lazy" decoding="async">{caption}</figure>'
        )
        return f"@@FIGURE{len(figures) - 1}@@"

    def figure(m):
        inner = m.group(1)
        src = re.search(r'<img[^>]+src="([^"]+)"', inner)
        if not src:
            return ""
        cap = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", inner, re.S)
        return park(src.group(1), cap.group(1) if cap else "")

    b = re.sub(r"<figure\b[^>]*>(.*?)</figure>", figure, b, flags=re.S)

    def loose_img(m):
        src = re.search(r'src="([^"]+)"', m.group(0))
        return park(src.group(1)) if src else ""

    b = re.sub(r"<img\b[^>]*>", loose_img, b)

    # Webflow's rich text uses h3/h4/h5 interchangeably for one level of
    # section heading, and the post title is the page's h1, so they all
    # land on h2.
    b = re.sub(r"<(/?)h[3-6]\b[^>]*>", lambda m: f"<{m.group(1)}h2>", b)

    # Links: keep the href, send off-site ones to a new tab.
    def anchor(m):
        href = htmllib.unescape(m.group(1))
        if href.startswith("http") and "holibob.tech" not in href:
            return f'<a href="{htmllib.escape(href, quote=True)}" target="_blank" rel="noopener">'
        return f'<a href="{htmllib.escape(href, quote=True)}">'

    b = re.sub(r'<a\b[^>]*?href="([^"]*)"[^>]*>', anchor, b)

    # Everything else loses its attributes; unknown wrappers lose the tag
    # and keep their children.
    def tag(m):
        close, name, rest = m.group(1), m.group(2).lower(), m.group(3)
        if name in ("a", "img", "figure", "figcaption"):
            return m.group(0)
        if name == "br":
            return "<br>"
        if name in KEEP_BARE:
            return f"<{close}{name}>"
        return ""

    b = re.sub(r"<(/?)(\w+)((?:\s[^>]*)?)/?>", tag, b)

    # A heading that is bold from end to end is bold because it is a
    # heading, so the <strong> inside it is noise.
    b = re.sub(r"<h2>\s*<strong>(.*?)</strong>\s*</h2>", r"<h2>\1</h2>", b, flags=re.S)

    # The older posts were written before the blog template had a heading
    # style, so their sections open on a short bold paragraph instead.
    # Those become real headings — a short line, wholly bold, that is not
    # a sentence and is not introducing a quotation ("X comments:").
    def promote(m):
        t = text_of(m.group(1))
        if len(t) <= 100 and t and t[-1] not in ".:;,":
            return f"<h2>{m.group(1).strip()}</h2>"
        return m.group(0)

    b = re.sub(r"<p>\s*<strong>(.*?)</strong>\s*</p>", promote, b, flags=re.S)

    # Drop the spacer paragraphs and headings Webflow leaves behind.
    b = re.sub(r"<(p|h2)>(.*?)</\1>", lambda m: "" if blank(m.group(2)) else m.group(0), b, flags=re.S)

    # A picture that sat alone in a paragraph becomes a block in its own
    # right — a <figure> cannot live inside a <p>.
    b = re.sub(r"<p>((?:\s*@@FIGURE\d+@@)+)\s*</p>", r"\1", b)
    b = re.sub(r"@@FIGURE(\d+)@@", lambda m: figures[int(m.group(1))], b)
    b = re.sub(r"(?:<br>\s*)+</(p|h2|li)>", r"</\1>", b)
    b = b.replace("‍", "").replace("﻿", "")
    b = re.sub(r"\s*\n\s*", "\n", b).strip()

    # One block per line, so the committed pages stay readable and diffable.
    b = re.sub(r"(</(?:p|h2|ul|ol|blockquote|figure)>)\s*", r"\1\n", b)
    return "\n".join("        " + line for line in b.splitlines() if line.strip())


# ------------------------------------------------------------------ page

WORDMARK_SYMBOL = None  # lifted from careers.html so the two never drift


def load_wordmark():
    global WORDMARK_SYMBOL
    doc = open(os.path.join(SITE, "careers.html"), encoding="utf-8").read()
    m = re.search(r'<svg width="0" height="0".*?</svg>', doc, re.S)
    WORDMARK_SYMBOL = m.group(0)
    return WORDMARK_SYMBOL


def load_footer():
    """The footer, verbatim from careers.html, with links moved up a level."""
    doc = open(os.path.join(SITE, "careers.html"), encoding="utf-8").read()
    m = re.search(r'  <!-- ===== FOOTER ===== -->\n(  <footer class="footer">.*?</footer>)', doc, re.S)
    f = m.group(1)
    for page in ("careers.html", "news.html", "privacy.html", "version-e.html"):
        f = f.replace(f'href="{page}"', f'href="../{page}"')
    return f


def byline(doc):
    name = re.search(r'class="hb-b-name">([^<]*)<', doc)
    role = re.search(r'class="hb-b-position">([^<]*)<', doc)
    photo = re.search(r'class="hb-b-author-photo"[^>]*>\s*<img[^>]+src="([^"]+)"', doc)
    if not name or not text_of(name.group(1)):
        return ""
    # A couple of posts carry the "By " in the name field itself.
    who = re.sub(r"^By\s+", "", htmllib.unescape(name.group(1))).strip()
    what = htmllib.unescape(role.group(1)).strip() if role else ""
    pic = ""
    if photo:
        f = local_image(htmllib.unescape(photo.group(1)), AUTHOR_DIR)
        pic = f'<img class="by-photo" src="../assets/photos/authors/{f}" width="96" height="96" alt="" loading="lazy" decoding="async">'
    return (
        '\n      <div class="byline">' + pic +
        '<div class="by-who"><b>' + htmllib.escape(who) + "</b>" +
        (f"<span>{htmllib.escape(what)}</span>" if what else "") +
        "</div></div>"
    )


ARROW = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
         'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
         '<path d="M5 12h13"/><path d="M12 5l7 7-7 7"/></svg>')


def related_cards(cards, i):
    """The three posts that follow this one on the news page, wrapping round."""
    out = []
    for k in range(1, 4):
        c = cards[(i + k) % len(cards)]
        out.append(
            f'        <article class="card" data-cat="{c["cat"]}" data-hb-r>\n'
            f'          <a class="card-link" href="{c["slug"]}.html">\n'
            f'            <div class="card-art"><img src="../{c["img"]}" width="{c["w"]}" height="{c["h"]}" alt="" loading="lazy" decoding="async"></div>\n'
            f'            <div class="card-body">\n'
            f'              <div class="card-meta"><span class="tag">{c["tag"]}</span><time datetime="{c["iso"]}">{c["date"]}</time></div>\n'
            f'              <h3>{c["title"]}</h3>\n'
            f'              <span class="more">Read more{ARROW}</span>\n'
            f"            </div>\n"
            f"          </a>\n"
            f"        </article>"
        )
    return "\n".join(out)


PAGE = """<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=1512">
<title>{title_text} — holibob.tech</title>
<meta name="description" content="{meta_desc}">
<link rel="canonical" href="https://holibob.tech/blog/{slug}.html">
<meta property="og:type" content="article">
<meta property="og:title" content="{title_text}">
<meta property="og:description" content="{meta_desc}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../assets/tokens.css">
<link rel="stylesheet" href="../assets/subpage.css">
<link rel="stylesheet" href="../assets/cards.css">
<link rel="stylesheet" href="../assets/article.css">
<!-- Gate for the motion layer in subpage.css: nothing is hidden unless
     there is script running to bring it back. -->
<script>document.documentElement.classList.add('hb-anim');</script>
</head>
<body>
{wordmark}

<!-- ===== NAV ===== -->
<header class="nav">
  <div class="nav-inner">
    <a class="wordmark" href="../version-e.html" aria-label="holibob.tech — home">
      <svg class="wordmark-mark" viewBox="0 0 1280 300.82" role="img" aria-label="holibob.tech"><use href="#hb-wordmark"/></svg>
    </a>
    <nav class="navlinks">
      <a href="../version-e.html">Home</a>
      <a href="../news.html" aria-current="page">News</a>
      <a href="../careers.html">Careers</a>
      <a class="btn-sm" href="mailto:info@holibob.tech">info@holibob.tech</a>
    </nav>
  </div>
  <!-- Loading line for the demo-site handover; invisible until
       assets/demo-handover.js puts .demo-leaving on <html>. -->
  <span class="nav-load" aria-hidden="true"></span>
</header>

<div class="page">

  <!-- ===== HERO ===== -->
  <section class="sub-hero article-hero">
    <div class="hero-copy">
      <a class="crumb" href="../news.html">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H6"/><path d="M12 5l-7 7 7 7"/></svg>
        Newsroom
      </a>
      <div class="art-meta"><span class="tag">{tag}</span><time datetime="{iso}">{date}</time></div>
      <h1>{title}</h1>{standfirst}{byline}
    </div>
    <div class="hero-media">
      <img src="../{img}" width="{img_w}" height="{img_h}" alt="" fetchpriority="high" decoding="async">
    </div>
  </section>

  <!-- ===== THE ARTICLE =====
       The post as it was published, in a single reading column. -->
  <div class="artwrap">
    <article class="prose" data-hb-r>
{body}
    </article>
  </div>

  <!-- ===== ON FROM HERE ===== -->
  <section class="section more-news">
    <div class="shead" data-hb-r>
      <div class="label">Newsroom</div>
      <h2>More from the newsroom.</h2>
    </div>
    <div class="grid">
{related}
    </div>
    <a class="btn-lg" href="../news.html">
      All stories
      {arrow_lg}
    </a>
  </section>

  <!-- ===== FOOTER ===== -->
{footer}
</div>

<!-- Veil for the demo-site handover; invisible until
     assets/demo-handover.js puts .demo-leaving on <html>. -->
<div class="demo-veil" aria-hidden="true"></div>
<script src="../assets/subpage.js"></script>
<script src="../assets/demo-handover.js"></script>
</body>
</html>
"""

ARROW_LG = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M5 12h13"/><path d="M12 5l7 7-7 7"/></svg>')


def main():
    cards = read_news_cards()
    print(f"{len(cards)} posts on the news page")
    os.makedirs(OUT, exist_ok=True)
    load_wordmark()
    footer = load_footer()

    for i, c in enumerate(cards):
        slug = c["slug"]
        doc = fetch(LIVE + slug, os.path.join(CACHE, slug + ".html"))
        raw = div_block(doc, r'<div class="rich-text-block-4 w-richtext"')
        if raw is None:
            print("  !! no body found for", slug)
            continue
        body = rewrite_body(raw)

        # The news card's own summary is the standfirst where there is one;
        # otherwise fall back to the post's meta description.
        desc = c["desc"].strip()
        if not desc:
            m = re.search(r'<meta content="([^"]*)" name="description"', doc)
            desc = htmllib.escape(htmllib.unescape(m.group(1))) if m else ""
        title_text = text_of(c["title"])

        # Several posts open on a bold restatement of their own summary,
        # which the hero is already carrying as the standfirst. Drop the
        # duplicate rather than print the same line twice.
        first = re.match(r"\s*(<(?:p|h2)>.*?</(?:p|h2)>)", body, re.S)
        if first and text_of(first.group(1)).lower() == text_of(desc).lower():
            body = body[first.end():].lstrip("\n")

        page = PAGE.format(
            slug=slug,
            title=c["title"],
            title_text=htmllib.escape(title_text),
            meta_desc=htmllib.escape(text_of(desc)[:300]),
            standfirst=f'\n      <p class="sub">{desc}</p>' if desc else "",
            byline=byline(doc),
            tag=c["tag"],
            iso=c["iso"],
            date=c["date"],
            img=c["img"],
            img_w=c["w"],
            img_h=c["h"],
            body=body,
            related=related_cards(cards, i),
            footer=footer,
            wordmark=WORDMARK_SYMBOL,
            arrow_lg=ARROW_LG,
        )
        with open(os.path.join(OUT, slug + ".html"), "w", encoding="utf-8") as f:
            f.write(page)
        print(f"  wrote blog/{slug}.html  ({len(body.splitlines())} blocks)")

    # Point the news cards at the pages we just wrote.
    news = open(NEWS, encoding="utf-8").read()
    for c in cards:
        news = news.replace(f'href="{LIVE}{c["slug"]}"', f'href="blog/{c["slug"]}.html"')
    with open(NEWS, "w", encoding="utf-8") as f:
        f.write(news)
    left = news.count(LIVE)
    print(f"news.html repointed; {left} live-blog links left")


if __name__ == "__main__":
    main()
