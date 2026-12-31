/* The overview: choose a guide, watch it, jump to a step, write to us. Without this script the page is a list of all guides with their steps. */
(() => {
  const stage = document.querySelector('.stage'), all = (s, r = stage) => [...r.querySelectorAll(s)], one = (s, r = stage) => r.querySelector(s);
  const links = all('.ask a'), parts = all('.tell section'), ctl = one('.ctl'), count = one('.ctl b'), told = one('.told'), base = '/albumvault-pro/guides/img/';
  const mark = (e, v) => v ? e.setAttribute('aria-current', v) : e.removeAttribute('aria-current');
  let link, steps = [], line, dots = [];

  const P = one('.vp').player = new VaultPlayer(one('.vp'), {
    base,
    onstep(n) {
      steps.forEach((li, i) => { li.className = i < n ? 'did' : i === n ? 'now' : ''; li.style.setProperty('--x', i < n ? 1 : 0); mark(li.firstChild, i === n && steps[1] && 'step') });
      count.innerHTML = steps[1] ? `<i>Step </i>${n + 1} of ${steps.length}` : ''; ctl.hidden = P && P.calm && !steps[1];
    },
    onprogress(n, x) {                                              // the line grows towards the next dot, here and in the guide's pattern
      steps[n].style.setProperty('--x', x.toFixed(3)); if (!line) return;
      const a = dots[n], b = dots[n + 1] || a; line.setAttribute('points', dots.slice(0, n + 1).concat([[a[0] + (b[0] - a[0]) * x, a[1] + (b[1] - a[1]) * x]]).join(' '));
    },
    onstate(on) { if (P && P.calm) return; ctl.firstChild.className = on ? '' : 'off'; ctl.firstChild.lastChild.textContent = on ? 'Pause' : 'Play' }
  });

  // Pause. For people who asked for less motion: one step back or forward
  const svg = d => `<svg viewBox="0 0 14 14" aria-hidden="true">${d}</svg>`, arrow = d => svg(`<path d="${d}" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>`);
  if (P.calm) {
    ctl.insertAdjacentHTML('afterbegin', `<button type="button">${arrow('M9 2 4 7l5 5')}<span>Back</span></button>`); ctl.insertAdjacentHTML('beforeend', `<button type="button"><span>Next</span>${arrow('m5 2 5 5-5 5')}</button>`);
    stage.classList.add('calm'); [['firstChild', 'back'], ['lastChild', 'next']].forEach(([b, way]) => { ctl[b].onclick = () => { P[way](); told.textContent = `Step ${P.step + 1} of ${steps.length}: ${steps[P.step].textContent}` } });
  } else {
    ctl.insertAdjacentHTML('afterbegin', `<button type="button" class="off">${svg('<path class="b" d="M2 1h3.4v12H2zM8.6 1H12v12H8.6z"/><path class="a" d="M2.5.8v12.4L13 7z"/>')}<span>Play</span></button>`);
    ctl.firstChild.onclick = one('.vp').onclick = () => P.toggle();
  }

  // Every step is a button that plays it. The ids go, so that the browser doesn't scroll past the phone
  parts.forEach(p => {
    const li = all('li', p); p.dataset.id = p.id; p.removeAttribute('id'); one('ol', p).style.setProperty('--n', li.length);
    li.forEach((l, i) => { l.style.setProperty('--i', i); l.innerHTML = `<button type="button"><span>${l.innerHTML}</span></button>`; l.firstChild.onclick = () => { P.seek(i); show() } });
    if (li[1]) one('.go', p).insertAdjacentHTML('afterbegin', `<button type="button" class="more">Show all ${li.length} steps</button>`);
  });
  // On a phone: all steps to read, or the one that plays
  const more = all('.more'); more.forEach(b => { b.dataset.t = b.textContent; b.onclick = () => flip() });
  function flip() { const o = stage.classList.toggle('one'); more.forEach(m => m.textContent = o ? m.dataset.t : 'Show one step at a time'); (o ? stage : one('.tell .on h2')).scrollIntoView() }
  // What plays must be in view: not under a list of steps, nor above a phone held sideways
  function show() { if (!stage.classList.contains('one')) flip(); else one('.vp').scrollIntoView({ block: 'nearest', behavior: P.calm ? 'auto' : 'smooth' }) }
  // Under the phone there's room for the longest step, at any text size
  if (window.ResizeObserver) { const room = new ResizeObserver(() => steps[0].parentNode.style.setProperty('--tall', Math.max(...steps.map(l => l.firstChild.firstChild.offsetHeight)) + 'px')); all('.tell li span').forEach(s => room.observe(s)) }

  const play = p => { const g = PLAYS[p.dataset.from || p.dataset.id]; return { steps: p.dataset.step ? [{ ...g[p.dataset.step], read: 4700 }] : g } };       // an answer stays on the screen, so it needn't wait to be read
  const part = id => parts.find(p => p.dataset.id === id);
  // Beside the phone the list can be longer than the phone. Then the line turns a corner, up into it
  const aim = () => { const a = link.getBoundingClientRect(), v = P.root.getBoundingClientRect(); link.style.setProperty('--up', Math.max(0, (a.top + a.bottom) / 2 - v.bottom + v.width * .16) + 'px') };
  addEventListener('resize', aim);
  function open(p, asked) {
    const id = p.dataset.id; if (line) line.setAttribute('points', '');
    link = links.find(a => a.hash === '#' + id); links.forEach(a => mark(a, a === link && 'true')); parts.forEach(q => q.classList.toggle('on', q === p));
    steps = all('li', p); line = one('.done', link); dots = line ? one('.way', link).getAttribute('points').split(' ').map(d => d.split(',').map(Number)) : [];
    P.load(play(p), { play: !P.calm }); aim();
    if (asked) { show(); told.textContent = one('h2', p).textContent + (steps[1] ? `, ${steps.length} steps` : ': ' + steps[0].textContent); history.replaceState(null, '', '#' + id) }
  }
  links.forEach(a => {
    const p = part(a.hash.slice(1));
    a.onclick = e => { if (!e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey) { e.preventDefault(); open(p, true) } };
    a.onpointerenter = () => { new Image().src = base + play(p).steps[0].screens[0].img + '.jpg' };
  });
  const named = () => part(location.hash.slice(1));
  addEventListener('hashchange', () => { if (named()) { open(named()); scrollTo(0, 0) } });

  // Feedback and feature requests: three links to an email become a form that writes it. Nothing is sent from here
  const say = document.querySelector('.say'), ways = all('li a', say);
  one('ul', say).outerHTML = `<form><fieldset><legend class="sr">What is it about?</legend>${ways.map((a, i) => `<label><input type="radio" name="way" value="${i}"${i ? '' : ' checked'}><span>${a.dataset.name}</span></label>`).join('')}</fieldset>
<label class="what" for="words"></label><textarea id="words" name="words" rows="6" aria-describedby="hint"></textarea><p class="hint" id="hint"></p><a class="send">Continue in your email app</a><p class="sent" role="status"></p></form>`;
  const form = one('form', say), words = form.words, send = one('.send', form), sent = one('.sent', form), way = () => ways[form.way.value], text = () => words.value.trim();
  const write = () => {
    const hint = one('.hint', form); one('.what', form).textContent = way().dataset.ask; hint.textContent = way().dataset.tip; hint.hidden = !hint.textContent;
    send.href = way().href + (text() ? '&body=' + encodeURIComponent(text().replace(/\r?\n/g, '\r\n')) : '');
    sent.textContent = ''; try { sessionStorage.say = JSON.stringify([form.way.value, words.value]) } catch {}
  };
  // What someone typed is still there after a reload or Back. It stays in this tab, and goes when the tab is closed
  try { [form.way.value, words.value] = JSON.parse(sessionStorage.say) } catch {}
  form.oninput = write; form.onsubmit = () => false; write();
  send.onclick = () => setTimeout(() => {                           // nobody can tell whether an email app opened
    sent.innerHTML = 'Nothing opened? <button type="button">Copy your message</button> and email it to us.';
    sent.lastElementChild.onclick = () => { const all = decodeURIComponent(way().search.slice(9)) + '\n\n' + text(); navigator.clipboard.writeText(all).then(() => { sent.textContent = `Copied. Now paste it into an email to ${way().pathname}.` }, () => words.select()) };
  }, 900);
  all('.tell-us').forEach(a => a.onclick = e => {                   // it knows which guide and which step
    e.preventDefault(); const p = a.closest('section'), about = `Guide: ${one('h2', p).textContent}${steps[1] ? `, step ${P.step + 1}` : ''}`;
    words.value = about + '\n\n' + words.value.replace(/^Guide: .*\n*/, ''); form.way.value = ways.length - 1; write();
    say.scrollIntoView(); (matchMedia('(pointer:fine)').matches ? words : form.way[ways.length - 1]).focus({ preventScroll: true });
  });

  stage.classList.add('one'); open(named() || parts[0]); if (named()) scrollTo(0, 0);
})();
