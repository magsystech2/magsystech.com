// The list, the votes and the form of an app's ideas page. The app is the first part of the page's address.
const app = location.pathname.split('/')[1], $ = id => document.getElementById(id), names = { planned: 'Planned', done: 'Done' };
let posts = [], me, mine;
try { me = localStorage.getItem('ideas.voter'); mine = new Set(JSON.parse(localStorage.getItem('ideas.votes') || '[]')); } catch { mine = new Set(); }
if (!me) { me = crypto.randomUUID(); try { localStorage.setItem('ideas.voter', me); } catch {} }
const keep = () => { try { localStorage.setItem('ideas.votes', JSON.stringify([...mine])); } catch {} };
async function call(path, body) {
  const answer = await fetch(path, body && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const data = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new Error(data.error || 'That didn\'t work. Please try again.');
  return data;
}
function show() {
  const by = $('sort').value;
  $('list').replaceChildren(...[...posts].sort((a, b) => by === 'new' ? b.id - a.id : b.votes - a.votes || b.id - a.id).map(post => {
    const row = document.createElement('li'), vote = document.createElement('button'), words = document.createElement('div'), title = document.createElement('h3');
    vote.type = 'button'; vote.textContent = '▲ ' + post.votes; vote.setAttribute('aria-pressed', mine.has(post.id));
    vote.setAttribute('aria-label', `Vote for ${post.title}, ${post.votes} ${post.votes === 1 ? 'vote' : 'votes'}`);
    vote.onclick = () => cast(post, vote);
    title.textContent = post.title; words.append(title);
    if (post.detail) { const more = document.createElement('p'); more.textContent = post.detail; words.append(more); }
    if (names[post.status]) { const tag = document.createElement('span'); tag.className = 'tag'; tag.textContent = names[post.status]; words.append(tag); }
    row.append(vote, words); return row;
  }));
  $('empty').hidden = posts.length > 0; $('empty').textContent = 'No ideas yet. Yours could be the first.';
}
async function cast(post, button) {
  button.disabled = true;
  try {
    const on = !mine.has(post.id), now = await call(`/api/${app}/votes`, { post: post.id, voter: me, on });
    post.votes = now.votes; on ? mine.add(post.id) : mine.delete(post.id); keep(); show();
  } catch (error) { $('said').textContent = error.message; button.disabled = false; }
}
$('sort').onchange = show;
$('form').onsubmit = async event => {
  event.preventDefault();
  const form = event.target, button = form.querySelector('button');
  button.disabled = true; $('said').textContent = 'Sending…';
  try { await call(`/api/${app}/ideas`, Object.fromEntries(new FormData(form))); form.reset(); $('said').textContent = 'Thank you. It will appear here once we\'ve read it.'; }
  catch (error) { $('said').textContent = error.message; }
  button.disabled = false;
};
call(`/api/${app}/ideas`).then(data => { posts = data.posts; show(); }).catch(() => { $('empty').hidden = false; $('empty').textContent = 'The list couldn\'t be loaded. Please try again later.'; });
