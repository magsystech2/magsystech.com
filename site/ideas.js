// An app's ideas page: the list, the votes and the form. The app is the first part of the page's address.
const app = location.pathname.split('/')[1], $ = id => document.getElementById(id);
const short = new Intl.NumberFormat('en', { notation: 'compact' }), tags = { planned: 'Planned', done: 'Done' };
let ideas = [], mine = new Set(), voter;
try { voter = localStorage.getItem('ideas.voter'); mine = new Set(JSON.parse(localStorage.getItem('ideas.votes') || '[]')); } catch {}
const keep = () => { try { localStorage.setItem('ideas.voter', voter); localStorage.setItem('ideas.votes', JSON.stringify([...mine])); } catch {} };
const make = (tag, className, text) => { const it = document.createElement(tag); if (className) it.className = className; if (text) { it.textContent = text; it.dir = 'auto'; } return it; };

async function call(what, body) {
  const answer = await fetch(`/api/${app}/${what}`, body && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
    .catch(() => { throw new Error('There is no connection. Please try again.'); });
  const data = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new Error(data.error || 'That didn\'t work. Please try again.');
  return data;
}

function row(idea) {
  const item = make('li'), vote = make('button', 'vote'), count = make('b'), words = make('div'), note = make('p', 'note');
  const paint = () => {
    count.textContent = short.format(idea.votes);
    vote.setAttribute('aria-pressed', mine.has(idea.id));
    vote.setAttribute('aria-label', `Vote for ${idea.title}. ${idea.votes} ${idea.votes === 1 ? 'vote' : 'votes'}`);
  };
  const set = (on, votes) => { on ? mine.add(idea.id) : mine.delete(idea.id); idea.votes = votes; keep(); paint(); };
  let busy = false;
  vote.type = 'button'; vote.disabled = idea.status === 'done'; note.setAttribute('role', 'status');
  vote.onclick = async () => {
    if (busy) return;
    busy = true; note.textContent = ''; voter ||= crypto.randomUUID();
    const on = !mine.has(idea.id), before = idea.votes;
    set(on, before + (on ? 1 : -1));
    try { set(on, (await call('votes', { idea: idea.id, voter, on })).votes); }
    catch (error) { set(!on, before); note.textContent = error.message; }
    busy = false;
  };
  vote.append(count); words.append(make('h3', '', idea.title));
  if (idea.detail) words.append(make('p', '', idea.detail));
  if (tags[idea.status]) words.append(make('span', 'tag', tags[idea.status]));
  words.append(note); item.append(vote, words); paint();
  return item;
}

function show() {
  const newest = $('sort').value === 'new';
  $('list').replaceChildren(...[...ideas].sort((a, b) => (a.status === 'done') - (b.status === 'done') || (newest ? 0 : b.votes - a.votes) || b.id - a.id).map(row));
  $('bar').hidden = ideas.length < 3;
  $('empty').hidden = ideas.length > 0; $('empty').textContent = 'No ideas yet. Yours could be the first.';
}

$('sort').onchange = show;
$('add').onclick = () => { $('form').scrollIntoView(); $('title').focus({ preventScroll: true }); };
let sending = false;
$('form').onsubmit = async event => {
  event.preventDefault();
  if (sending) return;
  sending = true; $('said').textContent = 'Sending…';
  try { await call('ideas', Object.fromEntries(new FormData(event.target))); event.target.reset(); $('said').textContent = 'Thank you! Once we\'ve read it, it appears here and others can vote for it.'; }
  catch (error) { $('said').textContent = error.message; }
  sending = false;
};
call('ideas').then(data => { ideas = data.ideas; show(); }).catch(() => { $('empty').textContent = 'The ideas couldn\'t be loaded. Please try again later.'; });
