# magsystech.com

The MagSys product site: Photo Cleaner, Aether, TrendFrame and Project Ledger.

Live at https://magsystech.com, served as static assets by the Cloudflare Worker `magsys`
(Cloudflare's current Pages platform). No build step and no server code.

## Layout

- `site/index.html` — the whole page (inline CSS and JS). "Learn more" opens a product sheet; `/#aether` etc. deep-link to one.
- `site/img/` — app icons, real app screenshots, and the share image `og.jpg`.
- `site/_headers` — security and cache headers.
- `site/404.html` — not-found page.
- `wrangler.jsonc` — Worker name, assets folder, and the custom domains `magsystech.com` and `www.magsystech.com`.
- `tools/og.html` — source for `site/img/og.jpg` (render at 1200×630).

## Preview locally

```bash
python3 -m http.server 8765 --directory site
```

## Deploy

```bash
npx wrangler login
npx wrangler deploy
```
