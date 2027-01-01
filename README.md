# magsystech.com

The MagSys product site: Photo Cleaner, AlbumVault Pro, Aether, Reachlight, Thali, LineCut, TrendFrame and Project Ledger.

Live at https://magsystech.com, served as static assets by the Cloudflare Worker `magsys`
(Cloudflare's current Pages platform). No build step. The only server code is the feature request pages' (`worker/`).

## Rules

- No GitHub links on the site: no repository or profile links, in the pages or in the structured data
  (owner, 2026-12-22: "do not add git repos in magsystech.com").
- Downloads are served from the site itself (`site/downloads/`), not from GitHub releases.

## Layout

- `site/index.html` — the whole page (inline CSS and JS). "Learn more" opens a product sheet; `/#aether` etc. deep-link to one.
  The menu names every app, in one row from 961px on and behind a button below that. Another entry needs a larger number: look for
  `961px` and the `960px` below "Nine entries". The line of news below it is `<p class="news">`: change it when there is something new.
- `site/img/` — app icons, real app screenshots, and the picture a shared link shows, `og-5.jpg`. Browsers and
  other apps keep these pictures for weeks, so a changed one needs a new file name. The old `og.jpg`, `og-2.jpg`,
  `og-3.jpg` and `og-4.jpg` stay: links shared before 2027 may still use them.
- `site/_headers` — security and cache headers.
- `site/_redirects` — addresses of older Reachlight downloads, which lead to the newest one. With a new version, add a line
  and change the others.
- `site/404.html` — not-found page.
- `site/downloads/` — files people download from the site: `Aether-0.1.dmg`, Aether's notarized test build 0.1
  (the same file as its v0.1 GitHub release, sha256 103f2e1f…cfc7), at `/downloads/Aether-0.1.dmg`.
  And `Reachlight-1.4.dmg`, Reachlight 1.4 for Mac, free (sha256 206b8ef3…e187), at `/downloads/Reachlight-1.4.dmg`.
- `site/photo-cleaner/` and `site/aether/` — each app's privacy policy and support page (`/photo-cleaner/privacy`,
  `/photo-cleaner/support`, `/aether/privacy`, `/aether/support`). Their `index.html` forwards to the app's sheet.
  App Store Connect and the apps link here. Photo Cleaner's pages are made in its own repository
  (`AppStore/site/`, copied here by its `tools/publish_site.sh`), Aether's in Aether's `AppStore/site/`.
- `site/albumvault-pro/guides/` — 13 guides for AlbumVault Pro and their overview, made by `tools/guides/build.py` from the
  texts in `tools/guides/src/` and the look in `tools/guides/page.css`. Change those, never the finished pages. The app is
  called AlbumVault Pro, AlbumVault under its icon, and never by its old name. The screens in `img/` are the ones from the
  app's own Help (`App/Resources/Tutorials/` in its repository), with sample photos. The overview plays the eight guides for
  the app on a phone: `play.py` has their steps, screens and taps, `player.js` and `player.css` the player, `overview.js`
  and `overview.css` the page around it. It works without JavaScript too, as a list. "Feedback and feature requests" at the
  end links to the feature request page. For feedback or a problem it writes an email in the visitor's own email app, without a
  server (`MAIL` and `WRITE` in `build.py`). Every guide links to it. `site/albumvault-pro/` forwards to the app's section on
  the home page. Keep the `no-transform` lines for them too: the app's privacy policy says its website has no cookies, no analytics and no third-party scripts.
- `site/sitemap.xml` — written by `tools/guides/build.py`. `site/robots.txt` points to it.
- `site/<app>/ideas.html` — the feature request page of each app (`/photo-cleaner/ideas`, `/thali/ideas` and so on), made by
  `tools/requests/build.py` from `page.html`, `page.css`, its table of apps and what an app has of its own in `apps/`. Change
  those, never the finished pages. They share `site/ideas.js`. "What we keep" on them is their privacy text, and every app's
  policy points to it, so change it with the code. They have no visitor counter: keep the `/:app/ideas` lines in
  `site/_headers`. Tuck My Apps' page has `noindex` and no link on the home page until that page names the app (`hidden`).
- `site/review.html` — `/review`, where MagSys reads the requests. It shows nothing without its key.
- `site/linecut/` — LineCut's privacy policy and support page (`/linecut/privacy`, `/linecut/support`). The app and App Store
  Connect link here. Its `index.html` forwards to the app's card on the home page. Both pages name the free plan (three videos
  a day, 1080p, a small mark) and LineCut Pro: change them with the app.
- `site/trendframe/` — TrendFrame's privacy policy and support page. The app and App Store Connect link here.
  The home page shows TrendFrame in its list, its own section and the footer. Its pictures there, `site/img/tf-*.jpg`, are
  version 1.3's App Store pictures. The numbers of templates, photo sets and tunes are 1.3's too: change them with the app.
- `worker/` — what the request pages send and show: `GET` and `POST /api/<app>/ideas` and `POST /api/<app>/votes`, kept in the
  D1 database `app-ideas`, and `/api/review` for `/review`. New requests stay hidden until someone has read them (see below).
  A new app needs its name in `APPS` in `worker/index.js` and a row in `tools/requests/build.py`. Link its page from the app's
  section and the footer on the home page and from its support page, and add the paragraph with `ideas#keep` to its privacy policy.
- `site/tuck-my-apps/` — Tuck My Apps' support page and privacy policy (`/tuck-my-apps/support`, `/tuck-my-apps/privacy`),
  made in the app's own repository (`website/`) and copied here. Its `index.html` forwards to the support page. The app and
  App Store Connect link here. The privacy policy says these pages have no trackers and load nothing from other companies,
  so keep the `no-transform` line for them in `site/_headers`: it stops Cloudflare from adding its visitor counter to them.
- `site/reachlight/` — Reachlight's download page, support page and privacy policy (`/reachlight/`, `/reachlight/support`,
  `/reachlight/privacy`), made in the app's own repository (`website/`) and copied here. The app reads `version.json` once a
  day and sends people to the page when it names a newer version, so never put a new one online before its disk image.
  Keep the `no-transform` line for these pages too: their privacy policy says they have no visitor counter.
  The home page shows Reachlight in its list, its own section and the footer. It names no version and links to
  `/reachlight/`, so a new release needs no change there. Its pictures are `site/img/rl-*.webp`, with sample data.
- `wrangler.jsonc` — Worker name, assets folder, and the custom domains `magsystech.com` and `www.magsystech.com`.
- `tools/og.html` and `tools/og-lake.svg` — source for `site/img/og-5.jpg` (render at 1200×630).
- `tools/guides/share.html` — the same for the guides: `site/albumvault-pro/guides/img/share-3.jpg` (and `share.jpg` and `share-2.jpg` for links shared earlier).

## Preview locally

```bash
python3 -m http.server 8765 --directory site
```

That server needs the `.html` endings. `npx wrangler dev` serves the pages as the live site does, so
`/photo-cleaner/privacy` works without `.html`.

The request pages also need their tables and the two secrets on this Mac, once, before `npx wrangler dev` starts (`.dev.vars` is
never committed):

```bash
npx wrangler d1 migrations apply app-ideas --local
printf 'MAIL_TO=test@example.com\nREVIEW_KEY=%s\n' $(openssl rand -hex 32) > .dev.vars
```

`/review#` followed by the key from `.dev.vars` opens the reading page. No email goes out: wrangler writes it to a file and
prints where.

## Change a guide

```bash
python3 tools/guides/build.py
```

## Deploy

```bash
npx wrangler login
npx wrangler deploy
```

One deploy replaces the whole site and the request pages' code, so wrangler first runs `tools/check.sh`, which lets only the
newest `main` through. It also stops when an app's policy or support page, often a copy from the app's own repository, no longer
links to the feature request page. If the sign-in was made with chosen scopes, it needs `d1:write` too.

A change of the database's tables goes in a new file in `worker/migrations/`, before the deploy:

```bash
npx wrangler d1 migrations apply app-ideas --remote
```

## Change a feature request page

```bash
python3 tools/requests/build.py
```

## Read new requests

An email comes for each new request, without the visitor's words (after 20 in a day they pause; deleting requests makes room
for more). Its link opens `/review` with the key: show a request, mark it planned or done, or delete it. Tap the same button
again to take it off its page. Delete what you don't show, because the pages say so. The same from here:

```bash
zsh tools/ideas.sh
```

```bash
zsh tools/ideas.sh open 1
```

After a flood of nonsense, look at the list and delete the unread ones from one number to another:

```bash
zsh tools/ideas.sh clear 120-480
```

Two secrets belong to this, never in this repository. `MAIL_TO` is the address the emails go to, which has to be verified under
Email Routing in Cloudflare (`npx wrangler secret put MAIL_TO`). `REVIEW_KEY` is the key in the link. If a link got into the wrong
hands, set a new key, and the old links stop working:

```bash
KEY=$(openssl rand -hex 32); printf %s "$KEY" | npx wrangler secret put REVIEW_KEY && printf %s "https://magsystech.com/review#$KEY" | pbcopy
```

The new link is now on the clipboard. Open it and bookmark it: the emails you already have hold the old one.
