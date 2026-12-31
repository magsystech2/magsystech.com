// An app's feature request page: the list, the votes and the form. The app is the first part of the page's address.
const app = location.pathname.split('/')[1], $ = id => document.getElementById(id);
const short = new Intl.NumberFormat('en', { notation: 'compact' }), tags = { planned: 'Planned', done: 'Done' };
let ideas = [], busy = false, told = false;
// What this browser remembers, from the first vote to the last one taken back: a random number and which requests it voted for.
// Each app has its own, so nobody can tell that votes for two apps came from the same browser.
const keep = `ideas.${app}`;
let voter, mine = new Set();
const recall = () => { try { const it = JSON.parse(localStorage.getItem(keep)) || {}; voter = it.voter || voter; mine = new Set(it.votes); } catch {} };
const remember = () => { try { mine.size ? localStorage.setItem(keep, JSON.stringify({ voter, votes: [...mine] })) : localStorage.removeItem(keep); } catch {} };
// 36 random characters. crypto.randomUUID is shorter, but it's missing when a page is opened without https.
const number = () => Array.from(crypto.getRandomValues(new Uint8Array(18)), byte => byte.toString(16).padStart(2, '0')).join('');
const make = (tag, className, text) => { const it = document.createElement(tag); if (className) it.className = className; if (text) { it.textContent = text; it.dir = 'auto'; } return it; };

async function call(what, body) {
  const answer = await fetch(`/api/${app}/${what}`, body && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal: AbortSignal.timeout?.(20000) })
    .catch(() => { throw new Error('There is no connection. Please try again.'); });
  const data = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new Error(data.error || 'That didn’t work. Please try again.');
  return data;
}

function row(idea) {
  const item = make('li'), vote = make('button', 'vote'), count = make('b'), total = make('span'), words = make('div'), note = make('p', 'note');
  words.append(make('h3', '', idea.title));
  if (idea.detail) words.append(make('p', '', idea.detail));
  const paint = () => {
    count.textContent = idea.votes ? short.format(idea.votes) : vote.disabled ? '' : 'Vote';
    total.textContent = `${idea.votes} ${idea.votes === 1 ? 'vote' : 'votes'}`;
    vote.setAttribute('aria-pressed', mine.has(idea.id));
  };
  const set = (on, votes) => { on ? mine.add(idea.id) : mine.delete(idea.id); idea.votes = votes; remember(); paint(); };
  let busy = false;
  vote.type = 'button'; vote.disabled = idea.status === 'done'; note.setAttribute('role', 'status');
  vote.onclick = async () => {
    if (busy) return;
    busy = true; note.textContent = '';
    const on = vote.getAttribute('aria-pressed') !== 'true', before = idea.votes; // what the button shows: another tab may have voted
    recall(); voter ||= number();
    set(on, before + (on ? 1 : -1));
    try { set(on, (await call('votes', { idea: idea.id, voter, on })).votes); if (on && !told) { told = true; note.textContent = 'Your vote is in! This browser remembers it. Tap again to undo.'; } }
    catch (error) { set(!on, before); note.textContent = error.message; }
    setTimeout(() => { busy = false; }, 300); // the second tap of a double tap must not take the vote back
  };
  item.id = `r${idea.id}`; total.id = `v${idea.id}`; total.hidden = true; vote.append(count, total);
  vote.setAttribute('aria-label', `Vote for ${idea.title}`); vote.setAttribute('aria-describedby', total.id);
  if (tags[idea.status]) words.append(make('span', 'tag', tags[idea.status]));
  words.append(note); item.append(vote, words); paint();
  return item;
}

function show() {
  const newest = $('sort').value === 'new', own = $('list').querySelectorAll('.own'); // just sent from this page
  $('list').replaceChildren(...own, ...[...ideas].sort((a, b) => (a.status === 'done') - (b.status === 'done') || (newest ? 0 : b.votes - a.votes) || b.id - a.id).map(row));
  $('bar').hidden = ideas.length < 10;
  $('how').hidden = !ideas.some(idea => idea.status !== 'done');
  $('empty').hidden = ideas.length + own.length > 0; $('empty').textContent = 'Nothing here yet. We read new ideas first.';
}

// While someone writes: requests that share a word with theirs. Small words don't count, and neither does one that many requests have.
const small = new Set('a able about add after all allow also and any app are because been before but can could did does each for from get give had has have her him his how into its just let like make many may more most much need new not now off one only option other our out over please see should some such than that the their them then there these they this those through too use very want was way were what when where which while who why will wish with without would yes yet you your'.split(' '));
const terms = text => [...new Set(text.toLowerCase().match(/[\p{L}\p{N}]{3,}/gu))].filter(word => !small.has(word)), near = (a, b) => a.startsWith(b) || b.startsWith(a);
let shown = '';
function alike() {
  const full = $('title').value.length < 100 ? '' : 'This line is full. The rest fits in the field below.';
  if ($('full').textContent !== full) $('full').textContent = full; // only when it changes, or a screen reader says it at every key
  const known = ideas.map(idea => terms(`${idea.title} ${idea.detail}`)), score = ideas.map(() => 0);
  for (const word of terms($('title').value)) {
    const has = known.map(it => it.some(other => near(word, other))), many = has.filter(Boolean).length;
    if (many && many <= Math.max(2, ideas.length / 4)) has.forEach((yes, i) => { if (yes) score[i] += 1 / many; });
  }
  const best = ideas.map((idea, i) => [score[i], idea]).filter(([n]) => n).sort((a, b) => b[0] - a[0]).slice(0, 3).map(([, idea]) => idea);
  if (shown === (shown = best.map(idea => idea.id).join())) return;
  const link = idea => { const it = make('a', '', idea.title); it.href = `#r${idea.id}`; return it; };
  $('alike').replaceChildren(...best.length ? [make('b', '', 'Hang on, is it one of these?'), ...best.map(link)] : []);
}

// Confetti in the app's colors from where the button was, once for each request that was sent
function cheer({ left, top, width, height }) {
  if (!document.body.animate || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const colors = getComputedStyle(document.documentElement).getPropertyValue('--cheer').trim().split(' '), box = make('div', 'cheer'), any = (a, b) => a + Math.random() * (b - a);
  const bits = Array.from({ length: 56 }, (_, i) => {
    const bit = make('i'), wide = any(7, 13), side = any(-1, 1), out = side * Math.max(150, Math.min(innerWidth, 900) * .5), up = any(.35, 1) * Math.min(top + height, 460), turn = any(-540, 540);
    bit.style.cssText = `left:${left + width / 2 + side * width * .4}px;top:${top + height / 2}px;width:${wide}px;height:${i % 3 ? wide * .55 : wide}px;border-radius:${i % 3 ? 1 : 50}${i % 3 ? 'px' : '%'};background:${colors[i % colors.length]}`;
    box.append(bit);
    return [bit, [{ transform: 'none', easing: 'cubic-bezier(.12,.7,.35,1)' }, { transform: `translate(${out * .75}px,${-up}px) rotate(${turn * .6}deg)`, offset: .38, easing: 'cubic-bezier(.5,0,.8,.5)' }, { opacity: 1, offset: .75 }, { transform: `translate(${out}px,${innerHeight - top + 40}px) rotate(${turn}deg)`, opacity: 0 }], any(1500, 2300)];
  });
  box.ariaHidden = 'true'; document.body.append(box);
  Promise.allSettled(bits.map(([bit, frames, duration]) => bit.animate(frames, { duration, fill: 'forwards' }).finished)).then(() => box.remove());
}

$('sort').onchange = show;
// Browsers without field-sizing don't make a text field taller by themselves
const grow = CSS.supports('field-sizing', 'content') ? () => {} : () => { for (const it of [$('title'), $('detail')]) { it.style.height = 'auto'; it.style.height = `${it.scrollHeight + it.offsetHeight - it.clientHeight}px`; } };
$('form').oninput = () => { alike(); grow(); };
$('title').onkeydown = event => { if (event.key === 'Enter' && !event.isComposing) { event.preventDefault(); $('detail').focus(); } };
$('form').onsubmit = async event => {
  event.preventDefault();
  if (busy) return;
  busy = true; $('said').textContent = 'Sending…';
  const words = Object.fromEntries(new FormData(event.target)); let at;
  try {
    await call('ideas', words);
    event.target.reset(); alike(); grow(); $('said').textContent = '';
    at = event.target.querySelector('.send').getBoundingClientRect();
    event.target.hidden = true; $('sent').hidden = false; $('sent').focus();
    const own = make('li', 'own'), text = make('div'); text.append(make('h3', '', words.title), make('p', '', words.detail), make('p', 'note', 'Others can’t see this yet.'));
    own.append(make('span', '', 'Yours'), text); $('list').prepend(own); $('empty').hidden = true;
  } catch (error) { $('said').textContent = error.message; }
  busy = false;
  if (at) cheer(at); // last, so that nothing depends on it
};
$('again').onclick = () => { $('sent').hidden = true; $('form').hidden = false; $('title').focus(); };
call('ideas').then(data => {
  ideas = data.ideas; recall();
  const all = mine.size;
  for (const id of mine) if (!ideas.some(idea => idea.id === id)) mine.delete(id); // removed requests
  if (mine.size < all) remember();
  show();
}).catch(() => { $('empty').textContent = 'The requests couldn’t be loaded. Please try again later.'; })
  .finally(() => { if (location.hash && document.activeElement === document.body) location.replace(location.hash); }); // the list has moved what a link points to
if (location.hash === '#keep') $('keep').open = true; // the privacy policies link there
