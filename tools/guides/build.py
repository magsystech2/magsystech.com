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
The overview plays the guides for the app: play.py has the steps and taps, player.js the player, overview.* the page around it.
Names: the app is AlbumVault Pro, the iPhone shows AlbumVault, the paid upgrade is "the Pro upgrade".
Needs nothing but Python's standard library.
"""
import html, json, re, shutil
from datetime import date
from pathlib import Path
from urllib.parse import quote

from play import pictures, reading, scenes

HERE = Path(__file__).resolve().parent
SITE = HERE.parent.parent / "site"
OUT = SITE / "albumvault-pro" / "guides"
URL = "https://magsystech.com/albumvault-pro/guides/"
UPDATED = "2026-12-30"  # the guides
OVERVIEW = "2026-12-31"  # the overview
STORE = "https://apps.apple.com/app/id6850434224?ct={}&amp;mt=8"
BADGE = '<a class="badge" href="{}"><img src="/photo-cleaner/app-store-badge.svg" width="132" height="44" alt="Download AlbumVault Pro on the App Store"></a>'
MARK = ('<svg viewBox="0 0 64 52" width="30" height="25" aria-hidden="true"><path class="m1" d="M1 46 17 8Q20 1 25 7L38 26 31 39 22 25 14 44Q12 48 8 48H2Q0 48 1 46Z"/>'
        '<path class="m2" d="M26 31 42 6Q46 0 49 8L63 46Q64 48 62 48H54Q51 48 50 45L44 25 35 40Q32 45 29 40Z"/><path class="m3" d="M26 31 32 22 38 31 35 40Q32 45 29 40Z"/></svg>')
PITCH = "<b>AlbumVault Pro</b> encrypts private photos and videos on your iPhone, behind a pattern only you know. Free to start. No account, no ads, no tracking."
# The order on the overview page. The first group shows the app itself.
APP = ["set-up-albumvault", "move-photos-into-vault", "back-up-vault-icloud-recovery-phrase", "create-multiple-vaults-decoy",
       "change-app-icon-and-name", "find-photos-by-text", "move-photos-back-to-photos", "rename-vault"]
# The overview: when people need each guide, its name (without the [words] on phones), and its pattern, with a dot for each step
WHEN = [("On the first day", 3), ("When others are around", 2), ("Now and then", 3)]
NAMES = ["Set up your [first ]vault", "Move photos in", "Back up[ and restore]", "More vaults[ and a decoy]", "Change the [app's ]icon[ and name]",
         "Find a photo[ by its text]", "Move photos [back ]out", "Rename a vault"]
PATTERNS = ["50,50 250,50 250,250 50,250 50,450 250,450", "50,50 50,450 450,450 250,250", "50,250 250,50 450,250 250,250 250,450", "50,50 250,50 450,50 450,250 450,450",
            "50,450 50,250 50,50 250,250 450,50 450,250 450,450", "50,250 250,450 450,50", "450,450 450,50 50,50 250,250", "50,450 50,50 450,450 450,50"]
# Questions that can't wait. Each is one step of a guide
URGENT = [("forgot", "Forgot [your ]pattern?", "If the app opens as a calculator, first press and hold the big number above the keys. The 9 words you wrote down are your spare key.", "back-up-vault-icloud-recovery-phrase", 3),
          ("restore", "New iPhone?", "Moved everything over from the old iPhone? Then the lock screen asks for the 9 words. Otherwise, they bring your vault back from its iCloud backup.", "back-up-vault-icloud-recovery-phrase", 4)]
# Writing to us: the subject of the email, the link to it, its short name in the form, the question above the field, and a hint
MAIL = "support@magsystech.com"
WRITE = [("Feature request", "Request a feature", "Feature request", "What would you like AlbumVault to do?", ""),
         ("Feedback", "Send feedback", "Feedback", "What do you like, and what would you change?", ""),
         ("Problem report", "Report a problem", "Problem", "What happened, and what did you expect?",
          "Your iPhone model and the app's version help. The version is in AlbumVault, under Settings\u00a0›\u00a0About.")]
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
    "move-3-choose": (124, 700, 394, 763), "move-4-done": (74, 583, 446, 645)}
# Cuts (in % of the card's width) for pictures whose point is in the middle of the screen.
CUTS = {"draw-pattern": 25}
DARK = """--bg:#07131d;--soft:#0e2030;--card:#0e2030;--ink:#e9eff4;--muted:#9fb1bf;--line:#1c3142;--accent:#39dbc1;--accent-ink:#04110f;--warn:#3a1b14;
  --sky:radial-gradient(60% 100% at 78% 0,rgb(19 169 149/.26),transparent 72%);
  --nav-bg:rgb(4 16 26/.78);--nav-solid:#04101a;--nav-line:rgb(255 255 255/.08);--nav-ink:#f3faff;--nav-link:#cfdbe5;
  --m1:#f3faff;--m2:#39dbc1;--m3:#13a995;--foot:#04101a;--lift:0 0 0 1px rgb(255 255 255/.08)"""
CSS = (HERE / "page.css").read_text().replace("@@DARK@@", "@media screen{:root[data-theme=dark]{color-scheme:dark;\n  " + DARK
       + "}}\n@media screen and (prefers-color-scheme:dark){:root:not([data-theme]){color-scheme:dark;\n  " + DARK + "}}")
PHONE, TALL = .80, .80 * (.066 + .934 * 1130 / 520)  # width and height of the phone, in card widths
used = {"app-icon"}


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


def shot(name, alt="", tap=None, at=None, lazy=True):
    if not (OUT / "img" / f"{name}.jpg").exists():
        raise SystemExit(f"No picture called {name}")
    used.add(name)
    tap = None if tap == "none" else TAPS[tap or name] if (tap or name) in TAPS else None
    at = CUTS.get(name) if at is None else at
    if at is None:  # the top half, or the bottom half when that's where to tap
        at = 100 * (TALL - 1.05) if tap and tap[1] + tap[3] > 1300 else 0
    mark = ""
    if tap:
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
        return ('<div class="cta"><img src="/albumvault-pro/guides/img/app-icon.jpg" width="60" height="60" alt="" loading="lazy">'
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


def row(g):
    return f'<li><a href="{URL_PATH}{g["slug"]}/"><b>{smart(g["h1"])}</b><small>{smart(g["summary"])}</small></a></li>'


URL_PATH = "/albumvault-pro/guides/"


def page(title, description, url, ct, main, data, kind, current=False, css="", js=""):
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
{CSS}{css}</style>
<script>
{"document.documentElement.classList.add('js');" + chr(10) if js else ""}/* The look chosen on the home page (Light, Dark or System) */
try{{var t=localStorage.getItem('magsys-theme');if(t==='light'||t==='dark'){{document.documentElement.dataset.theme=t;document.querySelectorAll('meta[name=theme-color]').forEach(function(m){{m.content=t==='dark'?'#04101a':'#f9fcff'}})}}}}catch(e){{}}
/* Answers are closed on the screen, but belong on paper */
addEventListener('beforeprint',function(){{document.querySelectorAll('details').forEach(function(d){{d.open=true}})}})
</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav"><div class="in">
  <a class="brand" href="/" aria-label="MagSys home">{MARK}<span>MagSys</span></a>
  <nav aria-label="AlbumVault Pro"><a class="opt" href="/#albumvault-pro">AlbumVault Pro</a><a{' class="opt" aria-current="page"' if current else ''} href="{URL_PATH}">Guides</a><a{'' if current else ' class="opt"'} href="{URL_PATH}#feedback">Feedback</a></nav>
  <a class="get" href="{STORE.format(ct)}">Get the app</a>
</div></header>
<main id="main">
{keep(main)}
</main>
<footer class="foot"><div class="wrap">
  <a class="brand" href="/" aria-label="MagSys home">{MARK}<span>MagSys</span></a>
  <a href="{URL_PATH}">All guides</a><a href="/#albumvault-pro">AlbumVault Pro</a><a href="{URL_PATH}#feedback">Feedback and feature requests</a><a href="mailto:{MAIL}">{MAIL}</a>
  <small>Copyright © 2026 MagSys. Apple, iPhone, iCloud and Face ID are trademarks of Apple Inc.</small>
</div></footer>{js}
</body>
</html>
"""


def card(ct):
    return ('<aside class="app" aria-label="Get AlbumVault Pro"><img src="/albumvault-pro/guides/img/app-icon.jpg" width="60" height="60" alt="">'
            f'<p><b>AlbumVault Pro</b>Free to start. No ads.</p>{BADGE.format(STORE.format(ct))}</aside>')


def crumbs(*names):
    items = [("MagSys", "https://magsystech.com/"), ("AlbumVault Pro guides", URL), *names]
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement":
            [{"@type": "ListItem", "position": i, "name": smart(n), "item": u} for i, (n, u) in enumerate(items, 1)]}


def overview(guides, maker):
    """All guides on one page. The ones for the app play on a phone; without JavaScript they're a list with all their steps."""
    plays = scenes(TAPS)
    if list(plays) != APP:
        raise SystemExit("The guides in play.py don't match the list APP")
    for steps in plays.values():
        for name in pictures(steps):
            if not (OUT / "img" / f"{name}.jpg").exists():
                raise SystemExit(f"No picture called {name}")
            used.add(name)
    whole = lambda name: name.replace("[", "").replace("]", "")
    label = lambda name: f'<span>{smart(name).replace("[", "<i>").replace("]", "</i>")}</span>'
    grid = "".join(f"M{x} {y}h0" for y in range(50, 451, 100) for x in range(50, 451, 100))

    def choice(slug, name, points, spot=None):
        mark = f'<path class="spot" d="M{points.split()[spot].replace(",", " ")}h0"/>' if spot is not None else '<polyline class="done"/>'
        return (f'<li><a href="#{slug}"{" aria-current=true" if slug == APP[0] else ""}><svg class="pat" viewBox="0 0 500 500" aria-hidden="true"><use href="#grid"/>'
                f'<polyline class="way" points="{points}"/>{mark}</svg>{label(name)}</a></li>')

    def section(slug, title, summary, steps, link, more=""):
        words = [f"<p>{smart(summary)}</p>", '<ol role="list">\n' + "\n".join(f"<li>{smart(t)}</li>" for t in steps) + "\n</ol>"]
        return (f'''<section{' class="on"' if slug == APP[0] else ""} id="{slug}"{more}>\n<h2>{smart(title)}</h2>\n''' + "\n".join(words[::-1] if more else words)
                + f'''\n<div class="go"><a href="{URL_PATH}{link}">Open the full guide</a><a class="tell-us" href="#feedback">{smart("Didn't work? Tell us")}</a></div>\n</section>''')

    groups, left = [], list(zip(APP, NAMES, PATTERNS))
    for title, n in WHEN:
        groups.append((title, [choice(*x) for x in left[:n]]))
        left = left[n:]
    groups.append(("When you can't get in", [choice(h, q, PATTERNS[APP.index(s)], n) for h, q, _, s, n in URGENT]))
    ask = "\n".join(f'<div><h2>{smart(t)}</h2>\n<ul role="list">\n' + "\n".join(items) + "\n</ul></div>" for t, items in groups)
    tell = [section(s, guides[s]["card"], guides[s]["summary"], [t for t, _ in steps], f"{s}/") for s, steps in plays.items()]
    for s, name, points in zip(APP, NAMES, PATTERNS):
        if whole(name) != guides[s]["card"] or len(points.split()) != len(plays[s]):
            raise SystemExit(f"{s}: its name or the number of steps doesn't match its pattern")
    for h, q, summary, s, n in URGENT:                              # "New iPhone? Install the app" is its own answer without the question
        text = plays[s][n][0].split("? ", 1)[1]
        tell.append(section(h, whole(q), summary, [text], f"{s}/#{h}", f' data-from="{s}" data-step="{n}"'))
    articles = "\n".join(f'<li><a href="{URL_PATH}{s}/"><h3>{smart(guides[s]["card"])}</h3><p>{smart(guides[s]["summary"])}</p></a></li>' for s in IPHONE)
    first = plays[APP[0]][0][1][0]["img"]
    ways = "\n".join(f'<li><a href="mailto:{MAIL}?subject={quote("AlbumVault Pro: " + subject, safe="")}" data-name="{name}" data-ask="{html.escape(smart(ask))}" data-tip="{html.escape(smart(tip))}">{link}</a></li>'
                     for subject, link, name, ask, tip in WRITE)
    about = "Watch how AlbumVault Pro works, step by step on its real screens, and get honest answers about hiding photos and apps on iPhone."
    out = f"""<svg width="0" height="0" style="position:absolute" aria-hidden="true"><path id="grid" d="{grid}"/></svg>
<div class="stage"><div class="in">
<div class="open"><h1>AlbumVault Pro guides</h1><p>Pick one and watch it on this phone. Then do the same on yours.</p></div>
<nav class="ask" aria-label="Guides for the app">
{ask}
</nav>
<div class="vp" aria-hidden="true"><span class="vp-screen"><img data-name="{first}" src="{URL_PATH}img/{first}.jpg" width="520" height="1130" alt="" style="visibility:visible"></span></div>
<div class="ctl"><b></b></div>
<div class="tell">
{chr(10).join(tell)}
</div>
<p class="sr told" role="status"></p>
</div></div>
<section class="read"><div class="wrap">
<h2>Photo privacy on iPhone, with or without the app</h2>
<p>The Hidden album opens for anyone who knows your passcode. {smart("Here's")} what does more, and when you need it.</p>
<ul role="list">
{articles}
</ul></div></section>
<div class="close"><div class="wrap">
<section class="say" id="feedback">
<h2>Feedback and feature requests</h2>
<p>{smart("Tell us what's missing, what doesn't work or what you like. We read every message.")}</p>
<ul role="list">
{ways}
</ul>
<p class="safe">{smart("Your message opens in your own email app, addressed to")} <a href="mailto:{MAIL}">{MAIL}</a>, {smart("so you see exactly what's sent. Never send us your pattern or your 9 words. We'll never ask for them.")}</p>
</section>
<div class="get-it"><img src="/albumvault-pro/guides/img/app-icon.jpg" width="72" height="72" alt="" loading="lazy">
<p>AlbumVault Pro encrypts private photos and videos on your iPhone, behind a pattern only you know.</p>
<p>Free to start. No account, no ads, no tracking.</p>
{BADGE.format(STORE.format("guides"))}</div>
</div></div>"""
    data = [crumbs(), {"@context": "https://schema.org", "@type": "CollectionPage", "name": "AlbumVault Pro guides", "description": about, "url": URL, "publisher": maker}]
    steps = {s: [{"read": reading(t), "screens": x} for t, x in l] for s, l in plays.items()}
    read = lambda f: (HERE / f).read_text()
    js = f"\n<script>\n{read('player.js')}const PLAYS = {json.dumps(steps, separators=(',', ':'))};\n{read('overview.js')}</script>"
    (OUT / "index.html").write_text(page("AlbumVault Pro Guides: Encrypt, Lock and Hide iPhone Photos", about, URL, "guides", out, data, "website", True,
                                         read("player.css") + read("overview.css"), js))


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
    for slug, g in guides.items():
        day = date.fromisoformat(g.get("updated", UPDATED))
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
    overview(guides, maker)
    # Sitemap of the whole site: the pages people should find through a search
    pages = [("https://magsystech.com/", None), ("https://magsystech.com/reachlight/", None), (URL, OVERVIEW)]
    pages += [(f"{URL}{s}/", guides[s].get("updated", UPDATED)) for s in APP + IPHONE]
    (SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(
        f"  <url><loc>{u}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>" for u, d in pages) + "\n</urlset>\n")
    spare = {p.stem for p in (OUT / "img").glob("*.jpg")} - used - {"share", "share-2", "share-3"}
    print(f"{len(guides)} guides and the overview built. Pictures used: {len(used)}." + (f" Not used: {', '.join(sorted(spare))}" if spare else ""))


if __name__ == "__main__":
    main()
