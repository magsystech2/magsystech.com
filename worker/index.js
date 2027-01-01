// The feature request pages: their lists, new requests and votes, and the page where MagSys reads them.
// Everything else on the site is a plain file and never reaches this code.
const APPS = { 'photo-cleaner': 'Photo Cleaner', 'albumvault-pro': 'AlbumVault Pro', trendframe: 'TrendFrame', reachlight: 'Reachlight', aether: 'Aether', thali: 'Thali', linecut: 'LineCut', 'tuck-my-apps': 'Tuck My Apps' };
const MOST_WAITING = 200; // for each app: a flood stops here instead of filling the database

const json = (data, status = 200) => Response.json(data, { status, headers: { 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' } });
const no = (error, status = 400) => json({ error }, status);
// Without control characters and the marks that turn the direction of what follows. Joined emoji stay whole.
const clean = (text, most) => typeof text !== 'string' ? '' : [...text.toWellFormed()
  .replace(/[\u0000-\u0009\u000B-\u001F\u007F-\u009F\u200B\u200E\u200F\u2028\u2029\u202A-\u202E\u2066-\u2069\uFEFF]/g, ' ').trim()].slice(0, most).join('');

async function body(request) {
  if (!(request.headers.get('Content-Type') || '').startsWith('application/json')) return null;
  if (Number(request.headers.get('Content-Length')) > 8000) return null;
  const text = await request.text();
  if (text.length > 8000) return null;
  try { const data = JSON.parse(text); return data && typeof data === 'object' ? data : null; } catch { return null; }
}

// Only with the key, a secret of this Worker. Without the secret nobody gets in. Every wrong key takes the same time,
// so nobody can guess it piece by piece.
const hash = text => crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
async function isOwner(request, env) {
  if (typeof env.REVIEW_KEY !== 'string' || env.REVIEW_KEY.length < 32) return false;
  return crypto.subtle.timingSafeEqual(await hash(request.headers.get('Authorization') || ''), await hash(`Bearer ${env.REVIEW_KEY}`));
}

// What /review shows and does. The unread ones come first, the oldest on top. 'waiting' takes a request off its page again.
async function review(request, env) {
  if (!await isOwner(request, env)) return no('This link doesn’t work anymore. Use the one in the newest email.', 403);
  if (request.method === 'GET') {
    const { results } = await env.DB.prepare(`SELECT id, app, title, detail, status, votes, made FROM ideas ORDER BY status = 'waiting' DESC, CASE status WHEN 'waiting' THEN id END, votes DESC, id DESC LIMIT 2000`).all();
    return json({ ideas: results.map(({ app, ...it }) => ({ ...it, name: APPS[app] || app })) });
  }
  const { id, status, remove } = await body(request) || {};
  if (!Number.isSafeInteger(id) || !(remove === true || ['waiting', 'open', 'planned', 'done'].includes(status))) return no('That could not be read.');
  const done = await env.DB.prepare(remove ? `DELETE FROM ideas WHERE id = ?1 RETURNING id` : `UPDATE ideas SET status = ?2 WHERE id = ?1 RETURNING id`).bind(...(remove ? [id] : [id, status])).first();
  return done ? json({ ok: true }) : no('This request is gone.', 404);
}

// An email to MagSys that a new request is waiting. After 20 in 24 hours they pause; deleted requests don't count. It holds none
// of the visitor's words: a removed request is gone everywhere, and spam can't travel in our own emails. /review has every
// request, whether or not an email came.
const MOST_EMAILS = 20;
async function tell(env, app, id) {
  if (!env.MAIL || !env.MAIL_TO) return console.error('No email was sent: MAIL or MAIL_TO is missing');
  const { today, waiting } = await env.DB.prepare(`SELECT COUNT(*) FILTER (WHERE made > datetime('now', '-1 day')) AS today, COUNT(*) FILTER (WHERE status = 'waiting') AS waiting FROM ideas WHERE id <= ?`).bind(id).first();
  if (today > MOST_EMAILS) return;
  const more = waiting > 1 ? `${waiting} requests are waiting to be read.\n` : '', last = today === MOST_EMAILS ? '\nThis is the last email for now. Newer requests will be on that page.\n' : '';
  await env.MAIL.send({
    from: { email: 'requests@magsystech.com', name: 'MagSys' }, to: env.MAIL_TO, subject: `New feature request for ${APPS[app]}`,
    text: `Someone sent a feature request for ${APPS[app]}.\n${more}\nRead it, then show or delete it:\nhttps://magsystech.com/review#${env.REVIEW_KEY || ''}\n${last}`,
  });
}

async function answer(request, env, ctx) {
  const { pathname, origin } = new URL(request.url);
  if (pathname === '/api/review') return review(request, env);
  const [, , app, what] = pathname.split('/');
  if (pathname !== `/api/${app}/${what}` || !Object.hasOwn(APPS, app) || !['ideas', 'votes'].includes(what)) return no('Not found.', 404);

  if (request.method === 'GET' && what === 'ideas') {
    const { results } = await env.DB.prepare(
      `SELECT id, title, detail, status, votes FROM ideas WHERE app = ? AND status IN ('open', 'planned', 'done')
       ORDER BY status = 'done', votes DESC, id DESC LIMIT 200`).bind(app).all();
    return json({ ideas: results });
  }
  if (request.method !== 'POST') return no('Not allowed.', 405);
  const site = request.headers.get('Origin');
  if (site && site !== origin) return no('Not allowed.', 403);
  // The internet address is only used for this count, by Cloudflare. It is never stored. A newer, longer address counts
  // by its first half, because one connection has the whole other half to itself.
  const from = request.headers.get('CF-Connecting-IP') || '', key = `${what}:${from.includes(':') ? from.split(':', 4).join(':') : from}`;
  const { success } = await (what === 'votes' ? env.VOTES : env.LIMIT).limit({ key });
  if (!success) return no('That was a lot at once. Please wait a minute.', 429);
  const data = await body(request);
  if (!data) return no('That could not be read.');

  if (what === 'ideas') {
    if (data.subject) return json({ ok: true }, 201); // only robots fill this in
    const title = clean(data.title, 100).replace(/\s+/g, ' '), detail = clean(data.detail, 1000);
    if (title.length < 4) return no('Please describe it in a few words.');
    const { waiting, again } = await env.DB.prepare(`SELECT COUNT(*) AS waiting, MAX(title = ?2 COLLATE NOCASE AND detail = ?3) AS again FROM ideas WHERE app = ?1 AND status = 'waiting'`).bind(app, title, detail).first();
    if (again) return json({ ok: true }, 201); // sent twice, for example because the connection broke before our answer arrived
    if (waiting >= MOST_WAITING) return no('We have a lot to read right now. Please try again in a few days.', 503);
    const { id } = await env.DB.prepare(`INSERT INTO ideas (app, title, detail) VALUES (?, ?, ?) RETURNING id`).bind(app, title, detail).first();
    ctx.waitUntil(tell(env, app, id).catch(error => console.error('No email was sent:', error.code || error.name))); // its text can hold the address
    return json({ ok: true }, 201);
  }

  const { idea, voter } = data, off = data.on === false;
  if (!Number.isSafeInteger(idea) || typeof voter !== 'string' || !/^[0-9a-f-]{36}$/.test(voter)) return no('That could not be read.');
  const open = await env.DB.prepare(`SELECT id FROM ideas WHERE id = ? AND app = ? AND status IN ('open', 'planned')`).bind(idea, app).first();
  if (!open) return no('Voting on this one has ended.', 404);
  // One up or down, if this vote changes anything. Counting all votes each time would use up the day's share of database reads.
  const [count] = await env.DB.batch([
    env.DB.prepare(`UPDATE ideas SET votes = votes ${off ? '- (EXISTS' : '+ (NOT EXISTS'} (SELECT 1 FROM votes WHERE idea = ?1 AND voter = ?2)) WHERE id = ?1 RETURNING votes`).bind(idea, voter),
    env.DB.prepare(off ? `DELETE FROM votes WHERE idea = ? AND voter = ?` : `INSERT OR IGNORE INTO votes (idea, voter) VALUES (?, ?)`).bind(idea, voter),
  ]);
  return json({ votes: count.results[0].votes });
}

export default {
  async fetch(request, env, ctx) {
    try { return await answer(request, env, ctx); }
    catch (error) { console.error(error); return no('Something went wrong. Please try again.', 500); }
  },
};
