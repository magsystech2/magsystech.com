# magsystech.com

The MagSys product site: Photo Cleaner, Aether, TrendFrame and Project Ledger.

Live at https://magsystech.com, served as static assets by the Cloudflare Worker `magsys`
(Cloudflare's current Pages platform). No build step. The only server code is LineCut's ideas board (`worker/`).

## Rules

- No GitHub links on the site: no repository or profile links, in the pages or in the structured data
  (owner, 2026-12-22: "do not add git repos in magsystech.com").
- Downloads are served from the site itself (`site/downloads/`), not from GitHub releases.

## Layout

- `site/index.html` — the whole page (inline CSS and JS). "Learn more" opens a product sheet; `/#aether` etc. deep-link to one.
- `site/img/` — app icons, real app screenshots, and the share image `og.jpg`.
- `site/_headers` — security and cache headers.
- `site/404.html` — not-found page.
- `site/downloads/` — files people download from the site: `Aether-0.1.dmg`, Aether's notarized test build 0.1
  (the same file as its v0.1 GitHub release, sha256 103f2e1f…cfc7), at `/downloads/Aether-0.1.dmg`.
- `site/photo-cleaner/` and `site/aether/` — each app's privacy policy and support page (`/photo-cleaner/privacy`,
  `/photo-cleaner/support`, `/aether/privacy`, `/aether/support`). Their `index.html` forwards to the app's sheet.
  App Store Connect and the apps link here. Photo Cleaner's pages are made in its own repository
  (`AppStore/site/`, copied here by its `tools/publish_site.sh`), Aether's in Aether's `AppStore/site/`.
- `site/linecut/` — LineCut's privacy policy, support page and ideas board (`/linecut/feedback`).
- `worker/` — the ideas board: `GET` and `POST /api/linecut/ideas`, `POST /api/linecut/votes`, kept in a D1 database.
- `wrangler.jsonc` — Worker name, assets folder, and the custom domains `magsystech.com` and `www.magsystech.com`.
- `tools/og.html` — source for `site/img/og.jpg` (render at 1200×630).

## Preview locally

```bash
python3 -m http.server 8765 --directory site
```

That server needs the `.html` endings. `npx wrangler dev` serves the pages as the live site does, so
`/photo-cleaner/privacy` works without `.html`.

## Deploy

```bash
npx wrangler login
npx wrangler deploy
```

### LineCut's ideas board, first time only

```bash
npx wrangler d1 create linecut-ideas
```

Put the id it prints in `wrangler.jsonc` (`database_id`), then make the tables and deploy:

```bash
npx wrangler d1 migrations apply linecut-ideas --remote
```

### Reading new ideas

New ideas are hidden (`waiting`) until you change their status to `open`, `planned`, `done` or `hidden`:

```bash
npx wrangler d1 execute linecut-ideas --remote --command "SELECT id, title, detail FROM ideas WHERE status = 'waiting'"
```

```bash
npx wrangler d1 execute linecut-ideas --remote --command "UPDATE ideas SET status = 'open' WHERE id = 1"
```
