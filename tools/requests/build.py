#!/usr/bin/env python3
"""Writes site/<app>/ideas.html, the feature request page of each app, from page.html, page.css, the table below and what
an app has of its own in apps/ (<app>.css and, for a picture beside the question, <app>.html)."""
import pathlib
import re
HERE = pathlib.Path(__file__).resolve().parent
SITE = HERE.parents[1] / "site"
MAIL = '<a href="mailto:support@magsystech.com">support@magsystech.com</a>'
KEEP = f"""<p>We keep your request, which app it's for and when you sent it. If you vote, we keep the vote with a random number your browser made up, so we can't tell whose it is. As long as your browser remembers both and the request isn't marked "Done", you can take the vote back.</p>
<p>We don't ask for your name or email. To stop floods, we count how many requests and votes come from your internet address in a minute, but we don't save the address. Cloudflare hosts this website and stores requests and votes for us. Like any host it sees your internet address, and it may keep it for a while to run and protect its service. This page has no ads, no visitor counter and nothing from other companies.</p>
<p>We don't show repeats, insults, ads, private details or anything that isn't about the app, and we delete what we don't show. The rest stays as long as this page does. "Planned" means we want to build it, but plans can change.</p>
<p>To have a request removed, or to report one, write to us, MagSys, at {MAIL} and tell us what it says. A backup can hold it for up to 30 more days.</p>
<p>Some laws ask for a reason to keep this. Ours is a legitimate interest: finding out what people want from our apps. You can object, ask what we have, or complain, to us or to the data protection authority where you live.</p>"""
LEAVE = "Please leave out names, emails and anything private."
# question: the headline, and the label of the field below it. cheer: the confetti after a request was sent. soon: the app isn't out yet. hidden: the home page doesn't name it yet, so search engines shouldn't either.
# paper, card, ink, muted, line, accent, text on the accent: in light, then in dark. top: the color at the top, if it isn't the paper
APPS = [
    dict(slug="photo-cleaner", question="Teach the cleanup crew a new trick", cheer="#ff5b60 #ffc93c #00a08f #ff8f4a", name="Photo Cleaner", home="/#photo-cleaner", icon="/img/pc-icon.png", links=[("Support", "/photo-cleaner/support"), ("Privacy", "/photo-cleaner/privacy")],
         light="#f5f5f7 #ffffff #1d1d1f #6e6e73 #e3e3e8 #00786d #ffffff", dark="#000000 #1c1c1e #f5f5f7 #a1a1a6 #2c2c2e #4db6ac #000000"),
    dict(slug="albumvault-pro", question="Teach the vault a new trick", cheer="#39dbc1 #f6b545 #3f8cff #ffffff", name="AlbumVault Pro", home="/#albumvault-pro", icon="/albumvault-pro/guides/img/app-icon.jpg", links=[("Guides", "/albumvault-pro/guides/")],
         leave="Leave out names and emails, and never write your pattern or your 9 words.",
         top="#0e2030", light="#ffffff #ffffff #0b1a26 #51616e #dde3e8 #00665f #ffffff", dark="#07131d #0e2030 #e9eff4 #9fb1bf #1c3142 #39dbc1 #04110f"),
    dict(slug="trendframe", question="Teach TrendFrame a new trick", cheer="#ff4f8b #8a5cf6 #ffb03b #c8aa7a", name="TrendFrame", home="/#trendframe", icon="/img/tf-icon.png", links=[("Support", "/trendframe/support"), ("Privacy", "/trendframe/privacy")],
         light="#f8f5ed #fcfaf5 #1c1915 #6b6560 #e2d8c4 #7a5f38 #ffffff", dark="#121212 #1e1e1e #f5f5f5 #a0a0a0 #333333 #c8aa7a #1a1a1a"),
    dict(slug="reachlight", question="Teach Reachlight a new trick", cheer="#ff2f78 #ff8a3d #8e4a93 #ffc93c", name="Reachlight", home="/reachlight/", icon="/img/rl-icon-3.webp", links=[("Support", "/reachlight/support"), ("Privacy", "/reachlight/privacy")],
         light="#ffffff #f4f3f5 #1a1a1c #57575b #e2e2e2 #603063 #ffffff", dark="#1e1e1e #282828 #f2f2f2 #b4b4b8 #3a3a3c #d9aedf #26112a"),
    dict(slug="aether", question="Teach Aether a new trick", cheer="#3fd2b0 #2f6fed #0c7f6a #8fe3ff", name="Aether", home="/#aether", icon="/img/aether-icon.png", links=[("Support", "/aether/support"), ("Privacy", "/aether/privacy")],
         light="#ffffff #ffffff #1d1d1f #5f6368 #e3e3e6 #0c7f6a #ffffff", dark="#1e1e1e #272928 #f2f2f4 #a8a8ad #3a3a3e #3fd2b0 #04110f"),
    dict(slug="thali", question="Teach Thali a new trick", cheer="#f2b233 #6f9f49 #cf4f2c #e9c98f", name="Thali", home="/#thali", icon="/img/thali-icon.svg", links=[("Support", "mailto:support@magsystech.com")], soon="Still cooking. The app isn't out yet.", ask="How should it work?",
         leave="Please leave out names, emails and anything about your health.",
         light="#fff8ee #ffffff #0b1a26 #51616e #f3dfb6 #c03e28 #ffffff", dark="#22180d #352310 #f4f6f8 #c3c9d0 #594227 #ffb340 #22180d"),
    dict(slug="linecut", question="Teach the beaver a new trick", cheer="#d8a93f #8f6b2c #e9cd8b #d9573f", name="LineCut", home="/#linecut", icon="/img/lc-icon.png", links=[("Support", "mailto:support@magsystech.com")], soon="Still chewing on it. The app isn't out yet.", ask="How should it work?",
         light="#f7f1e3 #fffdf7 #1c1915 #675d4c #e2d6b9 #1c1915 #f7f1e3", dark="#211c13 #2d2619 #f5ecd8 #bdb198 #463b26 #e2b95c #211c13"),
    dict(slug="tuck-my-apps", question="Teach the otter a new trick", cheer="#f5c451 #f3ae88 #cf7d83 #a99fcb", name="Tuck My Apps", home="/tuck-my-apps/support", icon="/tuck-my-apps/img/icon-180.png", soon="Still in its pajamas. The app isn't out yet.", hidden=True, links=[("Help", "/tuck-my-apps/support"), ("Privacy", "/tuck-my-apps/privacy")],
         top="#1b1740", light="#efecf4 #ffffff #1b1823 #544e61 #e0dbe9 #1b1740 #ffffff", dark="#1c1923 #2a2633 #f7f3fc #bdb7ca #3d3749 #f5c451 #1b1823"),
]
NAMES = "paper card ink muted line accent on".split()
def colors(text):
    c = dict(zip(NAMES, text.split()))
    rgb = lambda name: bytes.fromhex(c[name][1:])
    c["edge"] = "#" + bytes(round(.52 * i + .48 * k) for i, k in zip(rgb("ink"), rgb("card"))).hex() # around fields and buttons, at least 3:1
    c["down"] = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 6'%3E%3Cpath d='m1 1 4 4 4-4' fill='none' stroke='%23"
                 + c["muted"][1:] + "' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E\")")
    return ";".join(f"--{k}:{v}" for k, v in c.items())
def own(app, kind):
    file = HERE / "apps" / f"{app}.{kind}"
    return file.read_text().strip() if file.exists() else ""
def smart(text):
    """Curly quotes in the words, never inside tags"""
    parts = re.split(r"(<[^>]+>)", text)
    return "".join(p if p.startswith("<") else re.sub(r'"([^"]*)"', "\u201c\\1\u201d", p.replace("'", "\u2019")) for p in parts)
page, css = (HERE / "page.html").read_text(), (HERE / "page.css").read_text().strip()
worker = (SITE.parent / "worker" / "index.js").read_text()
link = lambda text, to: f'<a href="{to}">{text}</a>'
for a in APPS:
    if not re.search(f"""{a["slug"]}'?: '{a["name"]}'""", worker):
        raise SystemExit(f'{a["slug"]}: its name is missing in APPS in worker/index.js')
    look = f'{css}\n:root{{{colors(a["light"])};--cheer:{a["cheer"]}}}\n@media (prefers-color-scheme:dark){{:root{{{colors(a["dark"])}}}}}\n{own(a["slug"], "css")}'.strip()
    name = a["name"].replace(" ", chr(160))
    fill = dict(slug=a["slug"], name=a["name"], home=a["home"], icon=a["icon"], css=look, keep=KEEP, art=own(a["slug"], "html"), help=a["links"][0][1], leave=a.get("leave", LEAVE), ask=a.get("ask", "When would you use it?"),
                trouble="Have a question?" if a.get("soon") else "Something not working?",
                question=a["question"],
                state=f'<p class="state">{a["soon"]}</p>\n' if a.get("soon") else "",
                top="".join(f'<meta name="theme-color" content="{a.get("top", a[s].split()[0])}" media="(prefers-color-scheme:{s})">\n' for s in ("light", "dark")),
                robots='<meta name="robots" content="noindex">\n' if a.get("hidden") else "",
                links="".join(link(*x) for x in a["links"]), foot=" · ".join(link(*x) for x in [*a["links"], ("MagSys", "/")]))
    out = page
    for k, v in fill.items():
        out = out.replace("{{" + k + "}}", v)
    head, body = out.split("</style>", 1)
    out = head + "</style>" + smart(body)
    if "{{" in out:
        raise SystemExit(f'{a["slug"]}: something is missing in page.html')
    (SITE / a["slug"]).mkdir(parents=True, exist_ok=True)
    (SITE / a["slug"] / "ideas.html").write_text(out)
    print(f'{a["slug"]}/ideas.html', len(out))
