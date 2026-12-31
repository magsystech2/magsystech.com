// The ideas page: its list, new ideas and votes. Everything else on the site is a plain file and never reaches this code.
const APPS = ['trendframe'];
const MOST_WAITING = 500; // a flood stops here instead of filling the database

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

async function answer(request, env) {
  const { pathname, origin } = new URL(request.url);
  const [, , app, what] = pathname.split('/');
  if (pathname !== `/api/${app}/${what}` || !APPS.includes(app) || !['ideas', 'votes'].includes(what)) return no('Not found.', 404);

  if (request.method === 'GET' && what === 'ideas') {
    const { results } = await env.DB.prepare(
      `SELECT id, title, detail, status, votes FROM ideas WHERE app = ? AND status IN ('open', 'planned', 'done')
       ORDER BY status = 'done', votes DESC, id DESC LIMIT 200`).bind(app).all();
    return json({ ideas: results });
  }
  if (request.method !== 'POST') return no('Not allowed.', 405);
  const from = request.headers.get('Origin');
  if (from && from !== origin) return no('Not allowed.', 403);
  // The internet address is only used for this count, by Cloudflare. It is never stored.
  const { success } = await env.LIMIT.limit({ key: `${what}:${request.headers.get('CF-Connecting-IP') || ''}` });
  if (!success) return no('That was a lot at once. Please wait a minute.', 429);
  const data = await body(request);
  if (!data) return no('That could not be read.');

  if (what === 'ideas') {
    if (data.website) return json({ ok: true }, 201); // only robots fill this in
    const title = clean(data.title, 100).replace(/\s+/g, ' '), detail = clean(data.detail, 1000);
    if (title.length < 4) return no('Please describe your idea in a few words.');
    const { waiting } = await env.DB.prepare(`SELECT COUNT(*) AS waiting FROM ideas WHERE app = ? AND status = 'waiting'`).bind(app).first();
    if (waiting >= MOST_WAITING) return no('We have a lot to read right now. Please try again in a few days.', 503);
    await env.DB.prepare(`INSERT INTO ideas (app, title, detail) VALUES (?, ?, ?)`).bind(app, title, detail).run();
    return json({ ok: true }, 201);
  }

  const { idea, voter } = data;
  if (!Number.isSafeInteger(idea) || typeof voter !== 'string' || !/^[0-9a-f-]{36}$/.test(voter)) return no('That could not be read.');
  const open = await env.DB.prepare(`SELECT id FROM ideas WHERE id = ? AND app = ? AND status IN ('open', 'planned')`).bind(idea, app).first();
  if (!open) return no('This idea can no longer be voted on.', 404);
  const [, count] = await env.DB.batch([
    env.DB.prepare(data.on === false ? `DELETE FROM votes WHERE idea = ? AND voter = ?` : `INSERT OR IGNORE INTO votes (idea, voter) VALUES (?, ?)`).bind(idea, voter),
    env.DB.prepare(`UPDATE ideas SET votes = (SELECT COUNT(*) FROM votes WHERE idea = ?1) WHERE id = ?1 RETURNING votes`).bind(idea),
  ]);
  return json({ votes: count.results[0].votes });
}

export default {
  async fetch(request, env) {
    try { return await answer(request, env); }
    catch (error) { console.error(error); return no('Something went wrong. Please try again.', 500); }
  },
};
