// Where MagSys reads the feature requests. The key is the part of the link after the #, which browsers never send with the address.
const $ = id => document.getElementById(id), key = location.hash.slice(1);
const make = (tag, text, className) => { const it = document.createElement(tag); if (className) it.className = className; if (text) it.textContent = text; return it; };
const day = new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric' });
let ideas = [];

async function call(body) {
  const answer = await fetch('/api/review', { method: body ? 'POST' : 'GET', headers: { Authorization: `Bearer ${key}`, ...(body && { 'Content-Type': 'application/json' }) }, body: body && JSON.stringify(body) })
    .catch(() => { throw new Error('There is no connection. Please try again.'); });
  const data = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new Error(data.error || 'That didn’t work. Please try again.');
  return data;
}

function row(idea) {
  const item = make('li'), set = make('div', '', 'set'), about = [idea.name, day.format(new Date(idea.made.replace(' ', 'T') + (idea.made[10] ? 'Z' : '')))];
  if (idea.votes) about.push(`${idea.votes} ${idea.votes === 1 ? 'vote' : 'votes'}`);
  const title = make('h3', idea.title), detail = make('p', idea.detail), wrong = make('p');
  title.dir = detail.dir = 'auto'; wrong.setAttribute('role', 'status');
  // A row stays where it is until the next visit, so a quick second tap never hits another request
  const paint = () => { for (const it of set.children) if (it.dataset.status) it.setAttribute('aria-pressed', it.dataset.status === idea.status); };
  const act = async (change, done) => {
    set.inert = true; wrong.textContent = '';
    try { await call({ id: idea.id, ...change }); done(); paint(); }
    catch (error) { wrong.textContent = error.message; } // here and not at the top: nothing may move under a second tap
    setTimeout(() => { set.inert = false; }, 300); // the second tap of a double tap must not take it back
  };
  for (const [status, text] of [['open', 'Show'], ['planned', 'Planned'], ['done', 'Done']]) {
    const button = make('button', text);
    button.dataset.status = status;
    button.onclick = () => { const next = idea.status === status ? 'waiting' : status; act({ status: next }, () => { idea.status = next; }); }; // tapped again: off the page
    set.append(button);
  }
  paint();
  const gone = make('button', 'Delete', 'gone'), sure = make('button', 'Delete for good', 'sure'), stay = make('button', 'Keep it');
  set.append(gone);
  const all = [...set.children]; // the first tap only asks
  // Buttons that change places take no tap for half a second, and a deleted row stays: the second tap of a double tap must not hit another button
  const swap = (...them) => { item.style.minHeight = `${item.offsetHeight}px`; set.replaceChildren(...them); set.inert = true; setTimeout(() => { set.inert = false; them.at(-1).focus({ preventScroll: true }); }, 500); };
  gone.onclick = () => swap(sure, stay);
  stay.onclick = () => swap(...all);
  sure.onclick = () => act({ remove: true }, () => set.replaceChildren(make('p', 'Deleted', 'soft')));
  item.append(make('p', about.join(', '), 'soft'), title, ...(idea.detail ? [detail] : []), set, wrong);
  return item;
}

function show() {
  const groups = { new: it => it.status === 'waiting', shown: it => it.status !== 'waiting' };
  for (const [id, fits] of Object.entries(groups)) {
    const some = ideas.filter(fits);
    $(id).hidden = !some.length; $(id).querySelector('ul').replaceChildren(...some.map(row));
  }
  for (const it of document.querySelectorAll('li p')) if (it.scrollHeight > it.clientHeight + 2) it.after(make('p', 'There is more. Scroll inside the text to read all of it.', 'soft'));
  if ($('new').hidden) $('said').textContent = ideas.length ? 'Nothing new. You’ve read them all.' : 'No requests yet.';
}

if (key) call().then(data => { ideas = data.ideas; $('said').textContent = ''; show(); }).catch(error => { $('said').textContent = error.message; });
else $('said').textContent = 'Open this page with the link in an email about a new request.';
onhashchange = () => location.reload(); // another link, opened in the same tab
