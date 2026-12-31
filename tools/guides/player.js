/* Plays a guide on real AlbumVault screens: a finger taps where you would, and the next screen opens the way iOS opens it.
   The web twin of the players in the Help of AlbumVault and Photo Cleaner. Everything on the phone is a function of time,
   so it can be paused, moved to a step, or shown as one still picture.

   new VaultPlayer(element, { base, onstep(step), onprogress(step, 0…1), onstate(on) })
     .load(guide, { step, play })   .play()  .pause()  .toggle()  .seek(step)  .next()  .back()   .step  .on  .steps
   It only runs while it can be seen. It never starts by itself for people who asked for less motion or less data (.calm). */
(function () {
  'use strict';
  var W = 520, H = 1130, R = 60, B = 75;                            // the pictures, a sheet's corners, and the status bar that stays put
  var GX = [83.6, 171.6, 259.5, 347.4, 435.4], GY = { a: [448.5, 536.5, 624.5, 712.4, 800.2], b: [456.7, 544.7, 632.6, 720.5, 808.2] };
  var IN = { cut: 0, fade: 280, push: 420, menu: 340, alert: 300, sheet: 480, cover: 480, drop: 420, open: 420, home: 420 };
  function clamp(x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
  function smooth(x) { x = clamp(x); return x * x * (3 - 2 * x); }
  function out(x) { x = clamp(x); return 1 - Math.pow(1 - x, 3.4); }  // how iOS moves a screen: fast, then settling
  function ramp(t, a, b) { return smooth((t - a) / (b - a)); }
  function mix(a, b, x) { return a + (b - a) * x; }
  function inset(r, round) {                                        // a rectangle of the picture, as a clip
    return 'inset(' + (100 * r[1] / H).toFixed(3) + '% ' + (100 * (W - r[2]) / W).toFixed(3) + '% ' + (100 * (H - r[3]) / H).toFixed(3) + '% ' + (100 * r[0] / W).toFixed(3) + '% round ' +
      (100 * round / W).toFixed(2) + '%/' + (100 * round / H).toFixed(2) + '%)';
  }
  function centre(r) { return r.length > 2 ? [(r[0] + r[2]) / 2, (r[1] + r[3]) / 2] : r; }

  /* A screen's own timeline: it comes in, there's time to read, then the finger arrives and acts. */
  function plan(s, first, more) {
    var o = { s: s, tin: first ? 0 : IN[s.in || 'fade'], path: [], press: [], ripple: [], hits: [], lit: null };
    var t = o.tin + (s.read == null ? 750 : s.read) + (more || 0), go = 560;
    if (s.draw) {
      var gy = GY[s.grid || 'a'], pts = s.draw.map(function (i) { return [GX[i % 5], gy[i / 5 | 0]]; });
      o.enter = t; t += go; o.path.push([t, pts[0]]); var down = t; o.lit = [t];
      for (var i = 1; i < pts.length; i++) {
        var d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
        o.lit.push(t + 0.62 * d * 1.55); t += d * 1.55; o.path.push([t, pts[i]]);
      }
      o.pts = pts; t += 170; o.press.push([down - 40, t]); o.up = t; t += 260;
    } else if (s.tap || s.hold) {
      var r = s.tap || s.hold; o.enter = t; t += go; o.path.push([t, centre(r)]); t += 90;
      if (s.hold) { o.hold = [t, t + 900]; o.press.push([t, t + 900]); o.hits.push([t, t + 900, r]); t += 960; }
      else { o.press.push([t, t + 130]); o.ripple.push(t); o.hits.push([t, t + 170, r]); t += 350; }
    } else { t = o.tin + (s.ms || 2300) + (more || 0); }
    o.leave = t - 60; o.dur = t + (s.after || 0);
    // The still picture of this screen: the finger on its target, mid-ripple. Without a finger, the screen itself.
    o.key = s.draw ? o.up - 10 : o.hold ? o.hold[0] + 700 : o.ripple.length ? o.ripple[o.ripple.length - 1] + 120 : s.look ? o.tin + 1300 : o.dur - 1;
    return o;
  }

  function el(tag, cls, parent) { var e = document.createElement(tag); if (cls) e.className = cls; parent.appendChild(e); return e; }

  function Player(root, opt) {
    this.opt = opt || {}; this.base = this.opt.base || ''; this.root = root; root.classList.add('vp');
    root.setAttribute('aria-hidden', 'true');                       // the steps beside it say the same
    this.screen = root.querySelector('.vp-screen') || el('span', 'vp-screen', root);
    this.dim = el('i', 'vp-dim', this.screen); this.bar = el('i', 'vp-bar', this.screen); this.hit = el('i', 'vp-hit', this.screen); this.look = el('i', 'vp-look', this.screen);
    var ns = 'http://www.w3.org/2000/svg', svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('class', 'vp-trail'); svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); this.screen.appendChild(svg);
    this.line = svg.appendChild(document.createElementNS(ns, 'polyline')); this.dots = [];
    for (var i = 0; i < 25; i++) ['h', 'd'].forEach(function (c) { var o = svg.appendChild(document.createElementNS(ns, 'circle')); o.setAttribute('class', c); o.setAttribute('r', 0); this.dots.push(o); }, this);
    this.ring = el('i', 'vp-ring', this.screen); this.dot = el('i', 'vp-dot', this.screen);
    this.imgs = {}; this.shots = []; this.t = 0; this.playing = this.on = false; this.at = -1; this.seen = !window.IntersectionObserver;
    var c = navigator.connection; this.calm = matchMedia('(prefers-reduced-motion:reduce)').matches || !!(c && c.saveData);
    var me = this;
    this.tick = function (now) {
      me.raf = 0; if (!me.playing) return;
      var dt = Math.min(50, now - (me.last || now)); me.last = now;
      if (me.loaded()) { me.t += dt; if (me.t >= me.total) { me.t = 0; me.again = true; } }
      me.draw(); if (me.playing && !me.raf) me.raf = requestAnimationFrame(me.tick);
    };
    if (window.IntersectionObserver) new IntersectionObserver(function (e) { me.seen = e[e.length - 1].intersectionRatio >= 0.35; me.run(); }, { threshold: [0, 0.35] }).observe(root);
    if (window.ResizeObserver) new ResizeObserver(function () { me.w = me.screen.clientWidth; me.steady = null; if (me.shots.length) me.draw(); }).observe(this.screen);
  }
  var P = Player.prototype;

  // A picture shows once it's decoded. 'sync': never a black frame, not even when someone comes back to the tab
  P.img = function (name) {
    if (this.imgs[name]) return this.imgs[name];
    var i = this.screen.querySelector('img[data-name="' + name + '"]') || document.createElement('img');
    if (!i.parentNode) { i.alt = ''; i.draggable = false; i.decoding = 'sync'; i.dataset.name = name; i.src = this.base + name + '.jpg'; this.screen.insertBefore(i, this.dim); }
    var me = this, ok = function () { i.ok = 1; if (me.late !== i && me.top !== i) return; me.late = me.steady = null; if (!me.playing) me.draw(); };
    // One that got lost on the way is asked for again, with a new address or Safari doesn't try. Until then the last screen stays
    i.onload = function () { i.decode ? i.decode().then(ok, ok) : ok(); };
    i.onerror = function () { setTimeout(function () { if (i.parentNode) i.src = me.base + name + '.jpg?' + Date.now(); }, 2000); };
    if (i.complete) i.naturalWidth ? i.onload() : i.onerror();
    return this.imgs[name] = i;
  };

  P.load = function (guide, o) {
    o = o || {}; var me = this, t = 0; this.guide = guide; this.shots = []; this.steps = []; this.steady = null; this.at = -1;
    guide.steps.forEach(function (step, n) {
      var from = t, sum = 0, ps = step.screens.map(function (s, k) { var p = plan(s, !n && !k); sum += p.dur; return p; });
      var need = step.read || 0;                                    // time to read the step
      if (sum < need) ps[0] = plan(step.screens[0], !n, need - sum);
      ps.forEach(function (p) { p.step = n; p.t0 = t; t += p.dur; me.shots.push(p); });
      me.steps.push({ from: from, to: t });
    });
    this.total = t; var keep = {};
    this.shots.forEach(function (p) { keep[p.s.img] = 1; if (p.s.under) keep[p.s.under] = 1; });
    [].slice.call(this.screen.querySelectorAll('img')).forEach(function (i) {   // pictures this guide doesn't need go, and stop loading
      var n = i.dataset.name; if (keep[n]) return; delete me.imgs[n];
      if (i !== me.top) { if (!i.ok) i.removeAttribute('src'); i.remove(); }
    });
    this.want = Object.keys(keep); this.warmed = false;
    if (o.play) this.warm();
    this.t = 0; this.w = this.screen.clientWidth;
    if (o.play) { this.seek(o.step || 0, true); this.play(); } else { this.pause(); this.seek(o.step || 0); }
    this.run();
    return this;
  };
  P.warm = function () {                                            // the first picture, then all others
    if (this.warmed) return; this.warmed = true;
    var me = this, g = this.guide, i = this.img(this.shots[0].s.img), rest = function () { if (me.guide === g) me.want.forEach(me.img, me); };
    i.ok || !i.decode ? rest() : i.decode().then(rest, rest);
  };
  P.find = function (t) { for (var i = this.shots.length - 1; i > 0; i--) if (t >= this.shots[i].t0) return i; return 0; };
  P.has = function (p) { return [p.s.img, p.s.under].every(function (n) { return !this.imgs[n] || this.imgs[n].ok; }, this); };
  P.loaded = function () {                                          // wait for the pictures that are needed now, and for the next ones
    var i = this.find(this.t), p = this.shots[i], next = this.shots[i + 1];
    return this.has(p) && (!next || this.has(next) || this.t - p.t0 < p.dur - 60);
  };
  P.want_ = function (on) { var was = this.on; this.on = on; this.run(); if (was !== on && this.opt.onstate) this.opt.onstate(on); };
  P.play = function () { this.warm(); if (this.still) { this.t = this.steps[this.step].from; this.still = false; } this.want_(true); };
  P.pause = function () { this.want_(false); };
  P.toggle = function () { this.on ? this.pause() : this.play(); };
  P.run = function () {
    var go = !!(this.on && this.seen && this.shots.length); if (go === this.playing) return;
    this.playing = go; this.last = 0;
    if (go && !this.raf) this.raf = requestAnimationFrame(this.tick); else if (!go && this.raf) { cancelAnimationFrame(this.raf); this.raf = 0; }
  };
  /* Playing: the step starts over. Paused: the step with its tap showing. */
  P.seek = function (n, start) {
    n = Math.max(0, Math.min(this.steps.length - 1, n)); this.steady = null; this.again = false;
    if (this.on || start) { this.t = this.steps[n].from; this.still = false; }
    else { var all = this.shots.filter(function (p) { return p.step === n; }), last = all.filter(function (p) { return p.s.still; })[0] || all[all.length - 1]; this.t = last.t0 + last.key; this.still = true; }
    this.draw(); return this;
  };
  P.next = function () { this.seek((this.step + 1) % this.steps.length); };
  P.back = function () { this.seek((this.step + this.steps.length - 1) % this.steps.length); };

  function put(e, z, o, tf, clip, from) {
    e.style.cssText = 'visibility:visible;z-index:' + z + (o < 1 ? ';opacity:' + o.toFixed(3) : '') + (tf ? ';transform:' + tf : '') + (clip ? ';-webkit-clip-path:' + clip + ';clip-path:' + clip : '') + (from ? ';transform-origin:' + from : '');
  }

  P.draw = function () {
    var i = this.find(this.t), p = this.shots[i], s = p.s, t = this.t - p.t0;
    if (p.step !== this.at) { this.at = this.step = p.step; if (this.opt.onstep) this.opt.onstep(p.step); }
    var st = this.steps[p.step]; if (this.opt.onprogress) this.opt.onprogress(p.step, clamp((this.t - st.from) / (st.to - st.from)));
    this.layers(i, p, s, t); this.finger(p, this.late || !this.top.ok ? -1 : t);   // no finger before its picture is there
  };

  P.layers = function (i, p, s, t) {
    var end = !i && this.again && t < 320 && this.shots[this.shots.length - 1].s.img, x = p.tin ? clamp(t / p.tin) : 1, prev = this.shots[i - 1] && this.shots[i - 1].s;
    // Someone jumped to this step before the screen underneath was there: then the new one just appears
    this.bare = x < 1 && prev && (this.bare === p || ![prev.img, s.under].every(function (n) { return !n || this.imgs[n] && this.imgs[n].ok; }, this)) ? p : null; if (this.bare) x = 1;
    var k = i + (x < 1 || end ? '~' : '');
    if (x >= 1 && !end && this.steady === k) return; this.steady = k;
    for (var n in this.imgs) this.imgs[n].style.cssText = '';
    this.dim.style.cssText = this.bar.style.cssText = '';
    var c = this.img(s.img);
    if (this.top !== c) {                                           // the screen that shows now stays until the new one is there
      if (this.top && !c.ok) { this.late = c; put(this.top, 1, 1); return; }
      this.late = null;
      if (this.top && this.imgs[this.top.dataset.name] !== this.top) this.top.remove();
      this.top = c;
    }
    if (x >= 1 || !prev) { put(c, 3, 1); if (end && end !== s.img) put(this.img(end), 6, 1 - smooth(t / 320)); return; }
    var b = this.img(s.under || prev.img), e = out(x), way = s.in || 'fade', top = s.top == null ? 79 : s.top, r = s.rect;
    if (s.under && prev.img !== s.under) { put(this.img(prev.img), 1, 1); put(b, 2, smooth(x / 0.35)); } else if (b !== c) put(b, 2, 1);
    var sheet = inset([0, top, W, H + R], R), whole = way === 'cover' || way === 'open' || way === 'push' && !top;
    if (whole) { top = B; this.bar.style.cssText = 'opacity:' + ramp(x, 0.55, 0.95).toFixed(3) + ';background-image:url("' + c.src + '")'; }
    if (way === 'push') { put(c, 6, 1, 'translateX(' + (100 * (1 - e)).toFixed(2) + '%)', inset([0, top, W, H], 0)); this.dim.style.cssText = 'opacity:' + (0.12 * e).toFixed(3) + ';clip-path:' + inset([0, top, W, H], 0); }
    else if (way === 'sheet') { this.dim.style.cssText = 'opacity:' + (0.2 * e).toFixed(3); put(c, 6, 1, 'translateY(' + (100 * (1 - e) * (H - top) / H).toFixed(2) + '%)', r ? inset(r, R) : sheet); }
    else if (way === 'cover') put(c, 6, 1, 'translateY(' + (100 * (1 - e) * (H - B) / H).toFixed(2) + '%)', inset([0, B, W, H], 0));
    else if (way === 'drop') { put(c, 1, 1); b.style.zIndex = 6; put(b, 6, 1, 'translateY(' + (100 * e * (H - top) / H).toFixed(2) + '%)', sheet); this.dim.style.cssText = 'opacity:' + (0.2 * (1 - e)).toFixed(3); }
    else if (way === 'menu') {                                      // grows out of the button that was tapped
      var a = centre(prev.tap || prev.hold || [W / 2, H / 2]), q = [mix(a[0] - 26, r[0], e), mix(a[1] - 26, r[1], e), mix(a[0] + 26, r[2], e), mix(a[1] + 26, r[3], e)];
      put(c, 6, ramp(x, 0, 0.45), '', inset(q, mix(26, 46, e)));
    }
    else if (way === 'alert') { put(c, 6, smooth(x), 'scale(' + (1 + 0.07 * (1 - e)).toFixed(4) + ')', '', r ? (100 * (r[0] + r[2]) / 2 / W).toFixed(1) + '% ' + (100 * (r[1] + r[3]) / 2 / H).toFixed(1) + '%' : ''); }
    else if (way === 'open') {                                      // a photo or an app opens from where it was tapped
      var f = prev.tap; f = f && f.length > 2 ? f : f ? [f[0] - 40, f[1] - 40, f[0] + 40, f[1] + 40] : [160, 400, 360, 700];
      var g = [mix(f[0], 0, e), mix(f[1], B, e), mix(f[2], W, e), mix(f[3], H, e)], z = Math.max((g[2] - g[0]) / W, 0.02), v = Math.min((g[3] - g[1]) / z, H - B), cut = (B + H - v) / 2;
      put(c, 6, ramp(x, 0, 0.3), 'translate(' + (100 * g[0] / W).toFixed(2) + '%,' + (100 * (g[1] - cut * z) / H).toFixed(2) + '%) scale(' + z.toFixed(4) + ')', inset([0, cut, W, cut + v], mix(130, 60, e) * (1 - ramp(x, 0.8, 1))), '0 0');
    }
    else if (way === 'home') { put(c, 1, 1); put(b, 6, 1 - smooth(x * 1.15), 'scale(' + mix(1, 0.62, e).toFixed(4) + ')', inset([0, B, W, H], 72)); }
    else put(c, 6, smooth(x));
  };

  P.finger = function (p, t) {
    var w = this.w || this.screen.clientWidth || 260, u = w / W, sz = 0.11 * w, i, a, b, x = 0, y = 0, o = 0, k = 1, path = p.path;
    if (path.length) {
      var f = path[0]; o = ramp(t, p.enter, p.enter + 150) * (1 - ramp(t, p.leave, p.leave + 180));
      if (t <= f[0]) { var e = smooth((t - p.enter) / (f[0] - p.enter)); x = mix(f[1][0] + 74, f[1][0], e); y = mix(f[1][1] + 118, f[1][1], e); }
      else {
        x = path[path.length - 1][1][0]; y = path[path.length - 1][1][1];
        for (i = 1; i < path.length; i++) if (t < path[i][0]) { a = path[i - 1]; b = path[i]; var q = (t - a[0]) / (b[0] - a[0]); q = p.pts ? q : smooth(q); x = mix(a[1][0], b[1][0], q); y = mix(a[1][1], b[1][1], q); break; }
      }
      p.press.forEach(function (d) { k = Math.min(k, 1 - 0.2 * smooth((t - d[0]) / 70) * (1 - smooth((t - d[1]) / 110))); });
    }
    this.dot.style.cssText = 'opacity:' + o.toFixed(3) + ';transform:translate(' + (x * u - sz / 2).toFixed(2) + 'px,' + (y * u - sz / 2).toFixed(2) + 'px) scale(' + k.toFixed(3) + ')';
    // The ring of a tap, or the one that closes while the finger holds
    var ring = 0, rs = 1; p.ripple.forEach(function (d) { var q = (t - d) / 560; if (q > 0 && q < 1) { ring = 0.95 * (1 - q); rs = 1 + 1.25 * out(q); } });
    if (p.hold && t > p.hold[0] && t < p.hold[1] + 60) { var h = (t - p.hold[0]) / (p.hold[1] - p.hold[0]); ring = 0.9; rs = mix(2.1, 1.05, smooth(h)); }
    this.ring.style.cssText = 'opacity:' + ring.toFixed(3) + ';transform:translate(' + (x * u - sz / 2).toFixed(2) + 'px,' + (y * u - sz / 2).toFixed(2) + 'px) scale(' + rs.toFixed(3) + ')';
    // What's being pressed
    var hit = 0, r = null; p.hits.forEach(function (d) { if (d[2].length > 2) { var v = smooth((t - d[0]) / 60) * (1 - smooth((t - d[1]) / 160)); if (v > hit) { hit = v; r = d[2]; } } });
    this.hit.style.cssText = r ? 'opacity:' + hit.toFixed(3) + ';left:' + (100 * r[0] / W).toFixed(2) + '%;top:' + (100 * r[1] / H).toFixed(2) + '%;width:' + (100 * (r[2] - r[0]) / W).toFixed(2) + '%;height:' + (100 * (r[3] - r[1]) / H).toFixed(2) + '%;border-radius:' + ((r[4] || (r[3] - r[1]) / 2) * u).toFixed(1) + 'px' : '';
    // What to look at, when there's nothing to tap
    var l = p.s.look, lo = l ? ramp(t, p.tin + 350, p.tin + 750) * (1 - ramp(t, p.dur - 260, p.dur)) : 0;
    this.look.style.cssText = l ? 'opacity:' + lo.toFixed(3) + ';left:' + (100 * (l[0] - 8) / W).toFixed(2) + '%;top:' + (100 * (l[1] - 8) / H).toFixed(2) + '%;width:' + (100 * (l[2] - l[0] + 16) / W).toFixed(2) + '%;height:' + (100 * (l[3] - l[1] + 16) / H).toFixed(2) + '%;transform:scale(' + (1 + 0.22 * (1 - out((t - p.tin - 350) / 520))).toFixed(3) + ')' : '';
    // The pattern, drawn as the app draws it: a 4 pt line, 32 pt dots, a soft halo
    if (!p.lit) { if (this.drawn) { this.drawn = 0; this.line.setAttribute('points', ''); this.dots.forEach(function (d) { d.setAttribute('r', 0); }); } return; }
    this.drawn = 1; var on = 0, pts = []; while (on < p.lit.length && t >= p.lit[on]) on++;
    for (i = 0; i < 25; i++) {
      var lit = i < on, sp = lit ? out((t - p.lit[i]) / 200) : 0;
      if (i < p.pts.length) { var hx = this.dots[2 * i], dx = this.dots[2 * i + 1]; [hx, dx].forEach(function (c) { c.setAttribute('cx', p.pts[i][0]); c.setAttribute('cy', p.pts[i][1]); }); hx.setAttribute('r', (27.2 * sp).toFixed(1)); dx.setAttribute('r', lit ? mix(15.5, 20.7, sp).toFixed(1) : 0); }
      else { this.dots[2 * i].setAttribute('r', 0); this.dots[2 * i + 1].setAttribute('r', 0); }
    }
    for (i = 0; i < on; i++) pts.push(p.pts[i].join(',')); if (on && t < p.up) pts.push(x.toFixed(1) + ',' + y.toFixed(1));
    this.line.setAttribute('points', on ? pts.join(' ') : '');
  };
  window.VaultPlayer = Player;
})();
