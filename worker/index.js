// The ideas boards of LineCut and TrendFrame. Everything else on the site is a plain file and never reaches this code.
const APPS = ['linecut', 'trendframe'];
const json = (data, status = 200) => Response.json(data, { status, headers: { 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' } });
const no = (error, status = 400) => json({ error }, status);
const clean = (text, most) => typeof text === 'string' ? text.replace(/[\u0000-\u0009\u000B-\u001F\u007F\u200B-\u200F\u202A-\u202E\u2066-\u2069]/g, ' ').trim().slice(0, most) : '';
const MOST_WAITING = 500; // a flood stops here instead of filling the database

async function body(request) {
  if (!(request.headers.get('Content-Type') || '').startsWith('application/json')) return null;
  const text = await request.text();
  if (text.length > 8000) return null;
  try { const data = JSON.parse(text); return data && typeof data === 'object' ? data : null; } catch { return null; }
}

async function answer(request, env) {
  const { pathname, origin } = new URL(request.url);
  const [, , app, what] = pathname.split('/'), ideas = what === 'ideas';
  if (pathname !== `/api/${app}/${what}` || !APPS.includes(app) || !(ideas || what === 'votes')) return no('Not found.', 404);

  if (request.method === 'GET' && ideas) {
    const { results } = await env.DB.prepare(
      `SELECT id, title, detail, status, (SELECT COUNT(*) FROM votes WHERE post = ideas.id) AS votes
       FROM ideas WHERE app = ? AND status IN ('open', 'planned', 'done') ORDER BY votes DESC, id DESC LIMIT 200`).bind(app).all();
    return json({ posts: results });
  }
  if (request.method !== 'POST') return no('Not allowed.', 405);
  const from = request.headers.get('Origin');
  if (from && from !== origin) return no('Not allowed.', 403);
  // The address is only used for this count, by Cloudflare. It is never stored.
  const { success } = await env.LIMIT.limit({ key: `${ideas ? 'idea' : 'vote'}:${request.headers.get('CF-Connecting-IP') || ''}` });
  if (!success) return no('That was a lot at once. Please wait a minute.', 429);
  const data = await body(request);
  if (!data) return no('That could not be read.');

  if (ideas) {
    if (data.website) return json({ ok: true }); // only robots fill this in
    const title = clean(data.title, 100).replace(/\n+/g, ' '), detail = clean(data.detail, 1000);
    if (title.length < 4) return no('Please describe your idea in a few words.');
    const { waiting } = await env.DB.prepare(`SELECT COUNT(*) AS waiting FROM ideas WHERE status = 'waiting'`).first();
    if (waiting >= MOST_WAITING) return no('We have a lot to read right now. Please try again in a few days.', 503);
    await env.DB.prepare(`INSERT INTO ideas (app, title, detail) VALUES (?, ?, ?)`).bind(app, title, detail).run();
    return json({ ok: true }, 201);
  }

  const post = data.post, voter = data.voter;
  if (!Number.isInteger(post) || typeof voter !== 'string' || !/^[0-9a-f-]{36}$/.test(voter)) return no('That could not be read.');
  const found = await env.DB.prepare(`SELECT id FROM ideas WHERE id = ? AND app = ? AND status IN ('open', 'planned')`).bind(post, app).first();
  if (!found) return no('That idea can no longer be voted on.', 404);
  await env.DB.prepare(data.on === false ? `DELETE FROM votes WHERE post = ? AND voter = ?` : `INSERT OR IGNORE INTO votes (post, voter) VALUES (?, ?)`).bind(post, voter).run();
  return json(await env.DB.prepare(`SELECT COUNT(*) AS votes FROM votes WHERE post = ?`).bind(post).first());
}

export default {
  async fetch(request, env) {
    try { return await answer(request, env); }
    catch (error) { console.error(error); return no('Something went wrong. Please try again.', 500); }
  },
};
