#!/usr/bin/env python3
"""Builds AlbumVault Pro's guides: tools/guides/src/*.html -> site/albumvault-pro/guides/, and site/sitemap.xml.

    python3 tools/guides/build.py

A source is the text of one page, with a few facts about it (JSON) in a comment at the top. Shorthands:
  <ol class="steps" data-howto="...">  numbered steps; several pictures make a row of cards, one stands beside the text
  <img data-shot="name" alt="...">     site/albumvault-pro/guides/img/name.jpg in a phone, cut to the half that matters,
                                       with an outline around what to tap (TAPS). data-tap picks another one or "none", data-at="42" the cut
  <div class="beside">...</div>        text with one picture next to it
  <!--CTA--> or <!--CTA:text-->        the App Store box
  <details class="faq">                a question and its answer
Names: the app is AlbumVault Pro, the iPhone shows AlbumVault, the paid upgrade is "the Pro upgrade".
Needs nothing but Python's standard library.
"""
import html, json, re, shutil
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent.parent / "site"
OUT = SITE / "albumvault-pro" / "guides"
URL = "https://magsystech.com/albumvault-pro/guides/"
UPDATED = "2026-12-30"
STORE = "https://apps.apple.com/app/id6850434224?ct={}&amp;mt=8"
BADGE = '<a class="badge" href="{}"><img src="/photo-cleaner/app-store-badge.svg" width="132" height="44" alt="Download AlbumVault Pro on the App Store"></a>'
MARK = ('<svg viewBox="0 0 64 52" width="30" height="25" aria-hidden="true"><path class="m1" d="M1 46 17 8Q20 1 25 7L38 26 31 39 22 25 14 44Q12 48 8 48H2Q0 48 1 46Z"/>'
        '<path class="m2" d="M26 31 42 6Q46 0 49 8L63 46Q64 48 62 48H54Q51 48 50 45L44 25 35 40Q32 45 29 40Z"/><path class="m3" d="M26 31 32 22 38 31 35 40Q32 45 29 40Z"/></svg>')
PITCH = "<b>AlbumVault Pro</b> encrypts private photos and videos on your iPhone, behind a pattern only you know. Free to start. No account, no ads, no tracking."
# The order on the overview page. The first group shows the app itself.
APP = ["set-up-albumvault", "move-photos-into-vault", "back-up-vault-icloud-recovery-phrase", "create-multiple-vaults-decoy",
       "change-app-icon-and-name", "find-photos-by-text", "move-photos-back-to-photos", "rename-vault"]
IPHONE = ["how-to-hide-photos-on-iphone", "hide-photos-from-photos-app", "hide-app-iphone-home-screen",
          "encrypted-photo-vault-vs-notes-lock", "secure-photo-vault-app-iphone"]
# What to tap on each picture: left, top, right, bottom in its 520 x 1130 pixels, and "icon" or "field" when it isn't a pill.
TAPS = {
    "01-vault": (36, 1032, 484, 1092), "lock": (20, 79, 76, 135), "welcome": (30, 979, 490, 1037), "have": (158, 1045, 362, 1066),
    "setup-1-new-pattern": (90, 875, 430, 919), "setup-3-recovery-phrase-blur": (21, 999, 499, 1065),
    "setup-4-check-phrase": (21, 133, 499, 268, "field"), "setup-5-vault-ready": (21, 561, 499, 626),
    "setup-6-empty-vault": (26, 752, 494, 819), "import-1-add-menu": (208, 97, 450, 145), "import-2-pick-photos": (441, 115, 499, 172),
    "05-import": (21, 425, 499, 490), "import-4-photos-access": (74, 877, 446, 939), "rename-1-more-menu": (209, 449, 368, 497),
    "rename-2-settings": (26, 227, 494, 290), "rename-3-type-name": (403, 102, 499, 160), "duress-1-screen": (21, 856, 499, 922),
    "icon-1-settings-app-icon": (26, 377, 494, 440), "08-disguise": (163, 358, 246, 443, "icon"),
    "disguise-share": (47, 810, 133, 895, "icon"), "disguise-add": (31, 1021, 489, 1086), "disguise-back": (13, 40, 115, 63),
    "disguise-home": (39, 375, 123, 458, "icon"), "disguise-menu": (190, 429, 390, 475), "disguise-remove": (74, 539, 446, 602),
    "disguise-done": (397, 246, 481, 329, "icon"), "06-backup": (399, 346, 481, 382), "backup-2-check-phrase": (21, 229, 499, 351, "field"),
    "07-search": (6, 235, 126, 355, "field"), "move-1-open-photo": (330, 1027, 390, 1087), "move-2-move-menu": (90, 969, 320, 1017),
    "move-3-choose": (124, 628, 394, 691), "move-4-done": (74, 583, 446, 645)}
# Cuts (in % of the card's width) for pictures whose point is in the middle of the screen.
CUTS = {"draw-pattern": 25}
DARK = """--bg:#07131d;--soft:#0e2030;--card:#0e2030;--ink:#e9eff4;--muted:#9fb1bf;--line:#1c3142;--accent:#39dbc1;--accent-ink:#04110f;--warn:#3a1b14;
  --sky:radial-gradient(60% 100% at 78% 0,rgb(19 169 149/.26),transparent 72%);
  --nav-bg:rgb(4 16 26/.78);--nav-solid:#04101a;--nav-line:rgb(255 255 255/.08);--nav-ink:#f3faff;--nav-link:#cfdbe5;
  --m1:#f3faff;--m2:#39dbc1;--m3:#13a995;--foot:#04101a;--lift:0 0 0 1px rgb(255 255 255/.08)"""
CSS = (HERE / "page.css").read_text().replace("@@DARK@@", "@media screen{:root[data-theme=dark]{color-scheme:dark;\n  " + DARK
       + "}}\n@media screen and (prefers-color-scheme:dark){:root:not([data-theme]){color-scheme:dark;\n  " + DARK + "}}")
PHONE, TALL = .80, .80 * (.066 + .934 * 1130 / 520)  # width and height of the phone, in card widths
used = set()


def smart(text):
    """Typographic quotes in the text, not in the tags."""
    def one(part):
        if part.startswith("<"):
            return part
        part = re.sub(r'(^|[\s(\[])"', r"\1“", part)
        return part.replace('"', "”").replace("'", "’")
    return "".join(one(p) for p in re.split(r"(<[^>]*>)", text))


def keep(text):
    """Names and version numbers that shouldn't break across lines."""
    def one(part):
        return part if part.startswith("<") else re.sub(r"\biOS (\d)", "iOS\u00a0\\1", part.replace("AlbumVault Pro", "AlbumVault\u00a0Pro"))
    return "".join(one(p) for p in re.split(r"(<[^>]*>)", text))


def plain(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", text))).strip()


def shot(name, alt="", tap=None, at=None, high=1.12, ring=True, lazy=True):
    if not (OUT / "img" / f"{name}.jpg").exists():
        raise SystemExit(f"No picture called {name}")
    used.add(name)
    tap = None if tap == "none" else TAPS[tap or name] if (tap or name) in TAPS else None
    at = CUTS.get(name) if at is None else at
    if at is None:  # the top half, or the bottom half when that's where to tap
        at = 100 * (TALL - high + .07) if tap and tap[1] + tap[3] > 1300 else 0
    mark = ""
    if tap and ring:
        x0, y0, x1, y1 = tap[0] - 5, tap[1] - 5, tap[2] + 5, tap[3] + 5
        wide, high_ = x1 - x0, y1 - y0
        r = {"icon": .27 * wide, "field": 30}.get(tap[4] if len(tap) > 4 else "", high_ / 2)
        unit = .934 / 520  # one pixel of the picture, in phone widths
        tall = .066 + 1130 * unit
        mark = (f'<i style="left:{100 * (.033 + x0 * unit):.2f}%;top:{100 * (.033 + y0 * unit) / tall:.2f}%;width:{100 * wide * unit:.2f}%;height:{100 * high_ * unit / tall:.2f}%;'
                f'border-radius:{100 * r / wide:.1f}%/{100 * r / high_:.1f}%"></i>')
    move = f' style="margin-top:-{at:.1f}%"' if at else ""
    return (f'<figure class="shot{" cut" if at else ""}{" low" if at > 60 else ""}"><span class="phone"{move}>'
            f'<img src="/albumvault-pro/guides/img/{name}.jpg" width="520" height="1130" alt="{html.escape(smart(alt))}"{" loading=lazy" if lazy else ""} decoding="async">{mark}</span></figure>')


def shot_from(tag, lazy=True):
    a = dict(re.findall(r'([a-z-]+)="([^"]*)"', tag))
    return shot(a["data-shot"], a["alt"], a.get("data-tap"), float(a["data-at"]) if "data-at" in a else None, lazy=lazy)


IMG = re.compile(r"\s*<img data-shot[^>]*>")


def body(text, slug):
    """The shorthands of a source, turned into the page's markup. Returns it with the steps and questions found."""
    howtos, first = [], [True]

    def steps(m):
        items = re.findall(r"<li>(.*?)</li>", m[2], re.S)
        howtos.append((m[1], [plain(IMG.sub("", i)) for i in items]))
        words = [IMG.sub("", i).strip() for i in items]
        pics = [IMG.search(i) for i in items]
        count = sum(map(bool, pics))
        lazy, first[0] = not first[0], False
        if count > 1:
            if count < len(items):
                raise SystemExit(f"{slug}: give every step of “{m[1]}” a picture, or only one")
            cols = {2: " c2", 3: " c3", 6: " c6"}.get(count, "")
            rows = "".join(f"\n  <li><p>{w}</p>{shot_from(p[0], lazy or n > 0)}</li>" for n, (w, p) in enumerate(zip(words, pics)))
            return f'<ol class="steps shots{cols}" role="list">{rows}\n</ol>'
        rows = "".join(f"\n  <li><p>{w}</p></li>" for w in words)
        out = f'<ol class="steps plain" role="list">{rows}\n</ol>'
        if not count:
            return out
        n, pic = next((n, p) for n, p in enumerate(pics, 1) if p)
        return f'<div class="beside">{out}<figure class="pic"><figcaption>Picture for step {n}</figcaption>{shot_from(pic[0], lazy)}</figure></div>'

    def cta(m):
        words = m[1][1:] if m[1] else PITCH
        return ('<div class="cta"><img src="/img/pv-icon-2.png" width="60" height="60" alt="" loading="lazy">'
                f'<p>{words}</p>{BADGE.format(STORE.format(f"guide-{slug}"[:40]))}</div>')

    text = re.sub(r'<ol class="steps" data-howto="([^"]*)">(.*?)</ol>', steps, text, flags=re.S)
    text = re.sub(r"<img data-shot[^>]*>", lambda m: shot_from(m[0]), text)
    text = re.sub(r'<div class="beside">\s*(<p>.*?)\s*(<figure class="shot.*?</figure>)\s*</div>', r'<div class="beside"><div>\1</div>\2</div>', text, flags=re.S)
    text = re.sub(r"<!--CTA(:.*?)?-->", cta, text, flags=re.S)
    text = re.sub(r"<table>.*?</table>", table, text, flags=re.S)
    text = text.replace('<div class="table-wrap">', '<div class="table-wrap" tabindex="0" role="region" aria-label="Comparison">')
    faq = [(plain(smart(q)), plain(smart(a))) for q, a in re.findall(r"<summary>(.*?)</summary>\s*<div class=\"answer\">(.*?)</div>", text, re.S)]
    return smart(text), [(smart(n), [smart(s) for s in l]) for n, l in howtos], faq


def table(m):
    """The first cell of a row names it. On phones, where rows are stacked, cells also say their column if there are several."""
    rows = re.findall(r"<tr>(.*?)</tr>", m[0], re.S)
    cells = [re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S) for r in rows]
    head = cells[0]
    out = "<thead><tr>" + "".join(f'<th scope="col">{c}</th>' if c.strip() else "<td></td>" for c in head) + "</tr></thead>\n<tbody>"
    for r in cells[1:]:
        if len(r) != len(head):
            raise SystemExit(f"A table row has {len(r)} cells instead of {len(head)}: {r[0]}")
        out += f'\n<tr><th scope="row">{r[0]}</th>' + "".join(f'<td data-label="{html.escape(plain(h))}">{c}</td>' if len(head) > 2 else f"<td>{c}</td>" for h, c in zip(head[1:], r[1:])) + "</tr>"
    return f"<table>{out}\n</tbody></table>"


def parts(text):
    """Every heading with its text beside it. Rows of cards take the full width below."""
    out = []
    for piece in re.split(r"(?=<h2)", text):
        head = re.match(r"\s*(<h2.*?</h2>)", piece, re.S)
        rest = piece[head.end():] if head else piece
        chunks = re.split(r'(<ol class="steps shots.*?</ol>)', rest, flags=re.S)
        for n, chunk in enumerate(chunks):
            if chunk.startswith('<ol class="steps shots'):
                out.append(chunk)
            elif n == 0 and head:
                out.append(f'<section class="part">{head[1]}' + (f"<div>\n{chunk.strip()}\n</div>" if chunk.strip() else "") + "</section>")
            elif chunk.strip():
                out.append(f'<div class="part {"more" if head or out else "intro"}"><div>\n{chunk.strip()}\n</div></div>')
    return "\n".join(out)


def tile(g):
    return (f'<li><a href="{URL_PATH}{g["slug"]}/"><div><b>{smart(g["card"])}</b><span class="sum">{smart(g["summary"])}</span></div>'
            f'{shot(g["shot"], high=.76, ring=False)}</a></li>')


def row(g):
    return f'<li><a href="{URL_PATH}{g["slug"]}/"><b>{smart(g["h1"])}</b><small>{smart(g["summary"])}</small></a></li>'


URL_PATH = "/albumvault-pro/guides/"


def page(title, description, url, ct, main, data, kind, current=False):
    e = lambda s: html.escape(smart(s))
    scripts = "\n".join('<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace("</", "<\\/") + "</script>" for d in data)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{url}">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#f9fcff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#04101a" media="(prefers-color-scheme: dark)">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<meta name="apple-itunes-app" content="app-id=6850434224">
<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="MagSys">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{URL}img/share-3.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="AlbumVault Pro guides: a vault with photos and the pattern that opens it, on two iPhones.">
<meta name="twitter:card" content="summary_large_image">
{scripts}
<style>
{CSS}</style>
<script>
/* The look chosen on the home page (Light, Dark or System) */
try{{var t=localStorage.getItem('magsys-theme');if(t==='light'||t==='dark'){{document.documentElement.dataset.theme=t;document.querySelectorAll('meta[name=theme-color]').forEach(function(m){{m.content=t==='dark'?'#04101a':'#f9fcff'}})}}}}catch(e){{}}
/* Answers are closed on the screen, but belong on paper */
addEventListener('beforeprint',function(){{document.querySelectorAll('details').forEach(function(d){{d.open=true}})}})
</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav"><div class="in">
  <a class="brand" href="/" aria-label="MagSys home">{MARK}<span>MagSys</span></a>
  <nav aria-label="AlbumVault Pro"><a class="opt" href="/#albumvault-pro">AlbumVault Pro</a><a href="{URL_PATH}"{' aria-current="page"' if current else ''}>Guides</a></nav>
  <a class="get" href="{STORE.format(ct)}">Get the app</a>
</div></header>
<main id="main">
{keep(main)}
</main>
<footer class="foot"><div class="wrap">
  <a class="brand" href="/" aria-label="MagSys home">{MARK}<span>MagSys</span></a>
  <a href="{URL_PATH}">All guides</a><a href="/#albumvault-pro">AlbumVault Pro</a><a href="mailto:support@magsystech.com">support@magsystech.com</a>
  <small>Copyright © 2026 MagSys. Apple, iPhone, iCloud and Face ID are trademarks of Apple Inc.</small>
</div></footer>
</body>
</html>
"""


def card(ct):
    return ('<aside class="app" aria-label="Get AlbumVault Pro"><img src="/img/pv-icon-2.png" width="60" height="60" alt="">'
            f'<p><b>AlbumVault Pro</b>Free to start. No ads.</p>{BADGE.format(STORE.format(ct))}</aside>')


def crumbs(*names):
    items = [("MagSys", "https://magsystech.com/"), ("AlbumVault Pro guides", URL), *names]
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement":
            [{"@type": "ListItem", "position": i, "name": smart(n), "item": u} for i, (n, u) in enumerate(items, 1)]}


def main():
    guides = {}
    for f in sorted((HERE / "src").glob("*.html")):
        t = f.read_text()
        m = re.match(r"<!--\s*(\{.*?\})\s*-->\s*", t, re.S)
        g = json.loads(m[1])
        g.update(slug=f.stem, text=t[m.end():])
        guides[f.stem] = g
    if sorted(guides) != sorted(APP + IPHONE):
        raise SystemExit("The lists APP and IPHONE don't match the files in src/")
    for old in OUT.glob("*/index.html"):
        if old.parent.name not in guides:
            shutil.rmtree(old.parent)
    maker = {"@type": "Organization", "name": "MagSys", "url": "https://magsystech.com/"}
    day = date.fromisoformat(UPDATED)
    for slug, g in guides.items():
        url = f"{URL}{slug}/"
        ct = f"guide-{slug}"[:40]
        text, howtos, faq = body(g["text"], slug)
        lead, rest = re.match(r'\s*(<p class="lead">.*?</p>)(.*)', text, re.S).groups()
        note = "On your iPhone, the app is called AlbumVault. " if slug in APP else ""
        data = [{"@context": "https://schema.org", "@type": "Article", "headline": smart(g["h1"]), "description": smart(g["description"]),
                 "datePublished": g["published"], "dateModified": g.get("updated", UPDATED), "mainEntityOfPage": url, "image": f"{URL}img/share-3.jpg",
                 "author": maker, "publisher": maker}, crumbs((g["h1"], url))]
        data += [{"@context": "https://schema.org", "@type": "HowTo", "name": n, "step":
                  [{"@type": "HowToStep", "position": i, "text": s} for i, s in enumerate(l, 1)]} for n, l in howtos]
        if faq:
            data.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity":
                         [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
        more = "\n".join(row(guides[r]) for r in g["related"])
        out = f"""<article class="wrap">
<div class="top"><header class="head">
<p class="crumb"><a href="{URL_PATH}">AlbumVault Pro guides</a></p>
<h1>{smart(g['h1'])}</h1>
{lead}
<p class="meta">{note}Updated {day:%B} {day.day}, {day.year}.</p>
</header>
{card(ct)}</div>
{parts(rest)}
</article>
<section class="wrap end"><div class="part"><h2>Keep reading</h2>
<div><ul class="rows" role="list">
{more}
</ul></div></div></section>"""
        (OUT / slug).mkdir(parents=True, exist_ok=True)
        (OUT / slug / "index.html").write_text(page(g["title"], g["description"], url, ct, out, data, "article"))
    # Overview
    about = "Short steps with real screens for AlbumVault Pro, and honest answers about hiding photos and apps on iPhone."
    tiles = "\n".join(tile(guides[s]) for s in APP)
    rows = "\n".join(row(guides[s]) for s in IPHONE)
    out = f"""<div class="wrap"><div class="top"><header class="head"><h1>AlbumVault Pro guides</h1>
<p class="lead">{about}</p></header>
{card("guides")}</div>
<section class="group" aria-labelledby="using"><h2 id="using">Using the app</h2>
<ul class="tiles" role="list">
{tiles}
</ul></section></div>
<section class="wrap end" aria-labelledby="iphone"><div class="part"><h2 id="iphone">Photo privacy on iPhone</h2>
<div><ul class="rows" role="list">
{rows}
</ul></div></div></section>"""
    data = [crumbs(), {"@context": "https://schema.org", "@type": "CollectionPage", "name": "AlbumVault Pro guides", "description": about, "url": URL, "publisher": maker}]
    (OUT / "index.html").write_text(page("AlbumVault Pro Guides: Encrypt, Lock and Hide iPhone Photos", about, URL, "guides", out, data, "website", True))
    # Sitemap of the whole site: the pages people should find through a search
    pages = [("https://magsystech.com/", None), ("https://magsystech.com/reachlight/", None), (URL, UPDATED)]
    pages += [(f"{URL}{s}/", guides[s].get("updated", UPDATED)) for s in APP + IPHONE]
    (SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(
        f"  <url><loc>{u}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>" for u, d in pages) + "\n</urlset>\n")
    spare = {p.stem for p in (OUT / "img").glob("*.jpg")} - used - {"share", "share-2", "share-3"}
    print(f"{len(guides)} guides and the overview built. Pictures used: {len(used)}." + (f" Not used: {', '.join(sorted(spare))}" if spare else ""))


if __name__ == "__main__":
    main()
