/* motion-deck engine.

   Slides are <section class="slide"> inside .slides. On a slide:
     data-section="02"       act number; a change of section turns the deck like a cube (transition auto)
     data-kicker / data-label  the chrome's top-left and top-right text
     data-world="night"      palette for this slide (paper, night, blueprint, sunrise)
     data-transition="card"  force the transition into this slide (rise, card, cube, blur, push, zoom, fade, none)
     data-bg="off"           background for this slide (polyhedra, dots, off)
     data-chrome="off"       hide the chrome on this slide
     data-steps="n"          minimum number of clicks (widgets and hooks add their own)
   On elements: data-anim (motion.js), data-step="n" (appears on click n; 0 = with the slide), data-at (seconds
   into its step), data-gap (seconds before the next element), data-swap on a container (each child replaces the
   one before it on its step), data-widget (widgets.js). Speaker notes: <aside class="notes">.
   Custom motion: DECK.hook('slide-id', ({ el, tls }) => tls[2].to(...)); asking for tls[k] adds click k.

   Keys: → Space PageDown next · ← PageUp back · Home End · G grid · B background · T transition · A accent ·
         P presenter window · F full screen · H hide chrome · ? help · Esc close.
   URL:  #/3/2 opens slide 3 at step 2. ?presenter (presenter window), ?print (every slide finished, one per page),
         ?capture=3.2@0.4 (a still: slide 3, step 2, 0.4 s in; &from=2 for a frame of the transition from slide 2;
         &chrome=0; &report=1 writes a JSON report for tools/shoot.py), ?selftest=1 (the controls self-test),
         ?t=cube, ?bg=dots, ?accent=vermilion. */
(() => {
  'use strict';
  const g = window.gsap;
  const html = document.documentElement;
  const params = new URLSearchParams(location.search);
  const MODE = params.has('presenter') ? 'presenter' : params.has('print') ? 'print' : params.has('capture') ? 'capture'
    : params.has('follow') ? 'follow' : 'live';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const MODES = ['auto', 'rise', 'card', 'cube', 'blur', 'push', 'zoom', 'fade', 'none'];
  const BGS = ['polyhedra', 'dots', 'off'];
  const BG_NAMES = { polyhedra: 'Polyhedra', dots: 'Dots', off: 'Off' };
  const ACCENTS = (html.dataset.accents || 'cobalt vermilion forest').split(/\s+/).filter(Boolean);
  const pad = n => String(n).padStart(2, '0');
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const h = (tag, cls, inner) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (inner) e.innerHTML = inner;
    return e;
  };

  const errors = [];
  const fail = msg => {
    errors.push(String(msg));
    html.dataset.errors = String(errors.length);
    console.error('motion-deck:', msg);
  };
  addEventListener('error', e => fail(e.message || e.type));
  addEventListener('unhandledrejection', e => fail(e.reason));

  const listeners = {};
  const DECK = (window.DECK = {
    slides: [], i: -1, step: 0, errors, hooks: {}, scale: 1, captured: null, printing: false, mode: MODE,
    transition: MODES.includes(params.get('t')) ? params.get('t') : 'auto',
    lastKind: 'none',
    bg: params.get('bg') || html.dataset.bg || 'polyhedra',
    on(ev, fn) { (listeners[ev] ||= []).push(fn); },
    emit(ev, arg) { (listeners[ev] || []).forEach(fn => { try { fn(arg); } catch (e) { fail(e); } }); },
    hook(id, fn) { DECK.hooks[id] = fn; },
  });

  const stage = document.querySelector('.stage');
  const slidesEl = stage.querySelector('.slides');
  const channel = 'BroadcastChannel' in window ? new BroadcastChannel(`motion-deck:${location.pathname}`) : null;

  // ---------- scaling: the stage is always 1920x1080, scaled to fit the window ----------
  function fit() {
    if (MODE === 'print') return;
    const s = Math.min(innerWidth / 1920, innerHeight / 1080);
    stage.style.transform = `translate(${(innerWidth - 1920 * s) / 2}px, ${(innerHeight - 1080 * s) / 2}px) scale(${s})`;
    DECK.scale = s;
    DECK.emit('resize', s);
  }

  // ---------- building a slide's step timelines ----------
  function stepOf(node, root) {
    for (let n = node; n && n !== root; n = n.parentElement) {
      if (n.dataset && n.dataset.step !== undefined) return +n.dataset.step || 0;
    }
    return 0;
  }

  function build(s) {
    if (s.built) return s;
    s.built = true;
    const el = s.el;
    let n = +(el.dataset.steps || 0);

    // widgets write their markup first, and say how many steps they need
    const widgets = [];
    el.querySelectorAll('[data-widget]').forEach(w => {
      const make = window.WIDGETS && window.WIDGETS[w.dataset.widget];
      if (!make) return fail(`slide ${s.idx + 1}: unknown data-widget "${w.dataset.widget}"`);
      try {
        const r = make(w, { entry: stepOf(w, el), gsap: g });
        if (r) { n = Math.max(n, r.steps || 0); widgets.push(r); }
      } catch (e) { fail(`slide ${s.idx + 1}, widget ${w.dataset.widget}: ${e.message}`); }
    });
    el.querySelectorAll('[data-step]').forEach(e => { n = Math.max(n, +e.dataset.step || 0); });
    s.steps = n;
    s.tls = Array.from({ length: n + 1 }, () => g.timeline({ paused: true }));
    const cursor = new Array(n + 1).fill(0);
    const place = (k, anim, node) => {
      const at = node.dataset.at !== undefined ? +node.dataset.at : cursor[k];
      s.tls[k].add(anim, at);
      cursor[k] = at + (node.dataset.gap !== undefined ? +node.dataset.gap : 0.13);
    };

    // swap regions: on its step, each child slides in and the one before it slides out
    const swapped = new Set();
    el.querySelectorAll('[data-swap]').forEach(region => {
      region.classList.add('swap'); // the class stacks the children in one grid cell
      const kids = [...region.children].sort((a, b) => stepOf(a, el) - stepOf(b, el));
      kids.forEach((kid, j) => {
        if (j === 0) return;
        swapped.add(kid);
        const k = stepOf(kid, el);
        s.tls[k].to(kids[j - 1], { x: -70, opacity: 0, duration: 0.38, ease: 'power2.in' }, 0);
        s.tls[k].from(kid, { x: 90, opacity: 0, duration: 0.7, ease: 'power3.out' }, 0.22);
        cursor[k] = Math.max(cursor[k], 0.4);
      });
    });

    el.querySelectorAll('[data-anim]').forEach(node => {
      if (swapped.has(node)) return;
      const make = window.MOTION[node.dataset.anim];
      if (!make) return fail(`slide ${s.idx + 1}: unknown data-anim "${node.dataset.anim}"`);
      try { place(stepOf(node, el), make(node), node); } catch (e) { fail(`slide ${s.idx + 1}: ${e.message}`); }
    });

    widgets.forEach(r => { try { if (r.animate) r.animate(s.tls); } catch (e) { fail(`slide ${s.idx + 1}, widget: ${e.message}`); } });

    const hook = DECK.hooks[s.id];
    if (hook) {
      // asking for tls[k] past the slide's last step adds the steps up to k, so a hook can add its own clicks
      const tls = new Proxy(s.tls, {
        get(t, p) {
          if (typeof p === 'string' && /^\d+$/.test(p)) {
            while (t.length <= +p) t.push(g.timeline({ paused: true }));
            s.steps = Math.max(s.steps, +p);
          }
          return t[p];
        },
      });
      try { hook({ el, tls, steps: n, gsap: g, DECK }); } catch (e) { fail(`hook ${s.id}: ${e.message}`); }
    }
    return s;
  }

  // put a slide's timelines at "steps 0..k done" (k = -1: nothing shown yet)
  function setSteps(s, k) {
    for (let j = s.steps; j >= 0; j--) s.tls[j].timeScale(1).progress(0).pause();
    for (let j = 0; j <= k; j++) s.tls[j].progress(1).pause();
  }

  // run fn on slide s, then put its timelines back exactly as they were, even mid-play
  function keepState(s, fn) {
    build(s);
    const saved = s.tls.map(tl => [tl.progress(), tl.timeScale(), tl.reversed(), tl.paused()]);
    try {
      return fn();
    } finally {
      for (let j = s.steps; j >= 0; j--) s.tls[j].progress(0);
      saved.forEach(([p, ts, rev, paused], j) => s.tls[j].progress(p).timeScale(ts).reversed(rev).paused(paused));
    }
  }

  // run fn with slide i shown finished (every step done). The background measures slides this way, so it
  // avoids the same boxes live, in stills and in print, whatever moment it is called at.
  function atFinished(i, fn) {
    const s = DECK.slides[i];
    return keepState(s, () => { setSteps(s, s.steps); return fn(s); });
  }

  // ---------- transitions between slides ----------
  function pick(from, to, dir) {
    if (!from) return 'none';
    if (reduced) return 'fade';
    if (DECK.transition !== 'auto') return DECK.transition;
    const lead = dir > 0 ? to : from; // going back replays the transition that led forward
    if (lead.el.dataset.transition) return lead.el.dataset.transition;
    const a = from.el.dataset.section;
    const b = to.el.dataset.section;
    if (a && b && a !== b) return 'cube';
    if (to.el.classList.contains('l-statement')) return 'blur';
    return 'rise';
  }

  function transition(fromEl, toEl, kind, dir) {
    const tl = g.timeline({ paused: true });
    const both = [fromEl, toEl].filter(Boolean);
    let enterAt = 0.15;
    g.set(toEl, { zIndex: 2 });
    if (fromEl) g.set(fromEl, { zIndex: 1 });
    switch (kind) {
      case 'rise':
        tl.fromTo(toEl, { y: 80 * dir, opacity: 0, filter: 'blur(8px)' }, { y: 0, opacity: 1, filter: 'blur(0px)', duration: 0.85, ease: 'expo.out' }, 0.12);
        if (fromEl) tl.to(fromEl, { y: -60 * dir, opacity: 0, filter: 'blur(6px)', duration: 0.45, ease: 'power2.in' }, 0);
        enterAt = 0.2;
        break;
      case 'fade':
        tl.fromTo(toEl, { opacity: 0 }, { opacity: 1, duration: 0.5, ease: 'power1.out' }, 0.15);
        if (fromEl) tl.to(fromEl, { opacity: 0, duration: 0.35 }, 0);
        enterAt = 0.2;
        break;
      case 'blur':
        tl.fromTo(toEl, { opacity: 0, scale: 1.06, filter: 'blur(30px)' }, { opacity: 1, scale: 1, filter: 'blur(0px)', duration: 1, ease: 'power3.out' }, 0.18);
        if (fromEl) tl.to(fromEl, { opacity: 0, scale: 0.96, filter: 'blur(20px)', duration: 0.5, ease: 'power2.in' }, 0);
        enterAt = 0.35;
        break;
      case 'push':
        tl.fromTo(toEl, { xPercent: 100 * dir }, { xPercent: 0, duration: 0.95, ease: 'power4.inOut' }, 0);
        if (fromEl) tl.to(fromEl, { xPercent: -100 * dir, duration: 0.95, ease: 'power4.inOut' }, 0);
        enterAt = 0.55;
        break;
      case 'zoom':
        tl.fromTo(toEl, { scale: dir > 0 ? 0.72 : 1.3, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.95, ease: 'expo.out' }, 0.12);
        if (fromEl) tl.to(fromEl, { scale: dir > 0 ? 1.25 : 0.8, opacity: 0, duration: 0.55, ease: 'power2.in' }, 0);
        enterAt = 0.3;
        break;
      case 'cube':
        both.forEach(e => e.classList.add('is-face'));
        tl.set(both, { transformOrigin: '50% 50% -960px' }, 0);
        tl.fromTo(toEl, { rotationY: 90 * dir }, { rotationY: 0, duration: 1.15, ease: 'power3.inOut' }, 0);
        if (fromEl) tl.to(fromEl, { rotationY: -90 * dir, duration: 1.15, ease: 'power3.inOut' }, 0);
        tl.fromTo(slidesEl, { scale: 1 }, { scale: 0.8, duration: 0.575, ease: 'power2.inOut', yoyo: true, repeat: 1 }, 0);
        enterAt = 0.35; // content starts arriving while the face is still turning
        break;
      case 'card':
        both.forEach(e => e.classList.add('is-card'));
        if (fromEl) {
          tl.to(fromEl, { scale: 0.8, duration: 0.42, ease: 'power2.inOut' }, 0)
            .to(fromEl, { xPercent: -78 * dir, rotationY: 42 * dir, opacity: 0, duration: 0.7, ease: 'power2.in' }, 0.3);
        }
        tl.fromTo(toEl, { xPercent: 78 * dir, rotationY: -42 * dir, scale: 0.8, opacity: 0 },
          { xPercent: 0, rotationY: 0, opacity: 1, duration: 0.75, ease: 'power3.out' }, 0.45)
          .to(toEl, { scale: 1, borderRadius: 0, duration: 0.5, ease: 'power2.inOut' }, 1.0);
        enterAt = 0.6;
        break;
      default:
        tl.set(toEl, { opacity: 1 }, 0);
        enterAt = 0;
    }
    return { tl, enterAt };
  }

  function cleanup(fromEl, toEl) {
    const props = 'transform,opacity,filter,zIndex,borderRadius,transformOrigin';
    if (fromEl) {
      fromEl.classList.remove('is-leaving', 'is-card', 'is-face');
      g.set(fromEl, { clearProps: props });
    }
    toEl.classList.remove('is-card', 'is-face');
    g.set(toEl, { clearProps: props });
    g.set(slidesEl, { clearProps: 'transform' });
  }

  // ---------- navigation ----------
  let running = []; // functions that jump in-flight animations to their end
  function settle() {
    const r = running;
    running = [];
    r.forEach(fn => fn());
  }

  function setWorld(s) {
    const world = s.el.dataset.world;
    if (html.dataset.world !== world) {
      html.dataset.world = world;
      DECK.emit('theme');
    }
    html.dataset.slideChrome = s.el.dataset.chrome === 'off' ? 'off' : 'on';
    applyBg(s);
  }

  function applyBg(s = DECK.slides[DECK.i]) {
    const bg = (s && s.el.dataset.bg) || DECK.bg;
    if (html.dataset.bg !== bg) {
      html.dataset.bg = bg;
      DECK.emit('bg', bg);
    }
  }

  function show(idx, dir, opts = {}) {
    idx = Math.max(0, Math.min(DECK.slides.length - 1, idx));
    const from = DECK.i >= 0 ? DECK.slides[DECK.i] : null;
    const to = build(DECK.slides[idx]);
    settle();
    const target = opts.step !== undefined ? Math.max(0, Math.min(opts.step, to.steps)) : dir > 0 ? 0 : to.steps;
    const playEntry = opts.step === undefined && dir > 0;
    setSteps(to, playEntry ? -1 : target);
    setWorld(to);
    const fromEl = from && from !== to ? from.el : null;
    if (fromEl) {
      fromEl.classList.remove('is-current');
      fromEl.classList.add('is-leaving');
    }
    to.el.classList.add('is-current');
    DECK.i = idx;
    DECK.step = target;
    const kind = opts.kind || (fromEl ? pick(from, to, dir) : 'none');
    DECK.lastKind = kind;
    const { tl, enterAt } = transition(fromEl, to.el, kind, dir);
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      tl.progress(1).pause();
      cleanup(fromEl, to.el);
    };
    tl.eventCallback('onComplete', finish);
    running.push(finish);
    if (playEntry) {
      const call = g.delayedCall(enterAt, () => to.tls[0].play(0));
      running.push(() => { call.kill(); to.tls[0].progress(1).pause(); });
    }
    tl.play(0);
    paint();
    DECK.emit('slide', { i: idx, dir, kind, step: target });
  }

  function toStep(k) {
    const s = DECK.slides[DECK.i];
    settle();
    if (k > DECK.step) {
      const tl = s.tls[k];
      tl.timeScale(1).play(0);
      running.push(() => tl.progress(1).pause());
    } else {
      const tl = s.tls[DECK.step];
      tl.timeScale(2.2).reverse();
      running.push(() => tl.timeScale(1).progress(0).pause());
    }
    DECK.step = k;
    paint();
    DECK.emit('step', { i: DECK.i, step: k });
  }

  function next() {
    const s = DECK.slides[DECK.i];
    if (DECK.step < s.steps) toStep(DECK.step + 1);
    else if (DECK.i < DECK.slides.length - 1) show(DECK.i + 1, 1);
  }

  function prev() {
    if (DECK.step > 0) toStep(DECK.step - 1);
    else if (DECK.i > 0) show(DECK.i - 1, -1);
  }

  function go(i, step) {
    if (i === DECK.i && step === DECK.step) return;
    if (i === DECK.i && step === DECK.step + 1) return toStep(step);
    if (i === DECK.i && step === DECK.step - 1) return toStep(step);
    if (i === DECK.i + 1 && step === 0) return show(i, 1);
    show(i, i >= DECK.i ? 1 : -1, { step, kind: 'fade' });
  }

  // ---------- chrome ----------
  let chromeTop;
  let chromeBottom;
  function chrome() {
    chromeTop = h('div', 'chrome-top', '<span class="k-left"></span><span class="k-right"></span>');
    chromeBottom = h('div', 'chrome-bottom',
      `<span class="count"></span><div class="dashes">${DECK.slides.map(() => '<i></i>').join('')}</div><div class="keys"></div>`);
    stage.append(chromeTop, chromeBottom);
    chromeBottom.querySelector('.keys').addEventListener('click', e => {
      const k = e.target.closest('[data-key]');
      e.stopPropagation();
      if (k) key(k.dataset.key);
    });
  }

  function nextSpec() {
    const s = DECK.slides[DECK.i];
    if (DECK.step < s.steps) return `${DECK.i + 1}.${DECK.step + 1}`;
    if (DECK.i + 1 < DECK.slides.length) return `${DECK.i + 2}.0`;
    return '';
  }

  function post() {
    if (!channel || MODE !== 'live') return;
    const s = DECK.slides[DECK.i];
    const notes = s.el.querySelector('.notes');
    channel.postMessage({ type: 'state', i: DECK.i, step: DECK.step, n: DECK.slides.length, steps: s.steps,
      label: s.el.dataset.label || '', notes: notes ? notes.innerHTML : '', next: nextSpec() });
  }

  function paint() {
    const s = DECK.slides[DECK.i];
    if (!s) return;
    const n = DECK.slides.length;
    const d = s.el.dataset;
    chromeTop.querySelector('.k-left').innerHTML = d.section
      ? `<span class="k-num">${esc(d.section)}</span><span class="k-rule"></span>${esc(d.kicker || '')}`
      : esc(d.kicker || '');
    chromeTop.querySelector('.k-right').textContent = `${d.label ? d.label + ' · ' : ''}${pad(DECK.i + 1)}/${pad(n)}`;
    chromeBottom.querySelector('.count').textContent = `${pad(DECK.i + 1)} / ${pad(n)}`;
    chromeBottom.querySelectorAll('.dashes i').forEach((dash, j) => {
      dash.className = j < DECK.i ? 'past' : j === DECK.i ? 'now' : '';
    });
    // the audience's keys only; A (accent) and P (presenter window) are in the help
    const keys = [
      ['b', 'B', BG_NAMES[html.dataset.bg] || html.dataset.bg],
      ['t', 'T', DECK.transition === 'auto' && DECK.lastKind !== 'none' ? `auto · ${DECK.lastKind}` : DECK.transition],
      ['g', 'G', 'Grid'],
      ['?', '?', ''],
      ['ArrowLeft', '←', ''],
      ['ArrowRight', '→', ''],
    ];
    chromeBottom.querySelector('.keys').innerHTML = keys
      .map(([k, label, val]) => `<span class="key" data-key="${k}"><b>${label}</b>${val ? `<span>${esc(val)}</span>` : ''}</span>`).join('');
    if (MODE === 'live') history.replaceState(null, '', `#/${DECK.i + 1}${DECK.step ? '/' + DECK.step : ''}`);
    post();
  }

  // ---------- overlays: help and grid ----------
  let helpEl;
  let gridEl;
  let gridSel = 0;
  const isOpen = el => el && el.classList.contains('open');

  function toggleHelp() {
    if (!helpEl) {
      helpEl = h('div', 'overlay help', `<h2>Keys</h2><dl>
        <dt>→  Space</dt><dd>Next step, then next slide</dd>
        <dt>←</dt><dd>Back one step</dd>
        <dt>G</dt><dd>Grid of every slide (arrows and Enter to jump)</dd>
        <dt>P</dt><dd>Presenter window: notes, next slide, timer</dd>
        <dt>B</dt><dd>Background: ${BGS.map(b => BG_NAMES[b]).join(', ')}</dd>
        <dt>T</dt><dd>Transition: ${MODES.join(', ')}</dd>
        <dt>A</dt><dd>Accent colour on paper slides: ${ACCENTS.join(', ')}</dd>
        <dt>F</dt><dd>Full screen</dd>
        <dt>H</dt><dd>Hide or show the chrome</dd>
        <dt>Esc</dt><dd>Close</dd></dl>`);
      helpEl.addEventListener('click', e => { e.stopPropagation(); helpEl.classList.remove('open'); });
      stage.append(helpEl);
    }
    helpEl.classList.toggle('open');
  }

  function openGrid() {
    settle();
    if (!gridEl) {
      gridEl = h('div', 'overlay grid-view');
      gridEl.addEventListener('click', e => e.stopPropagation());
      stage.append(gridEl);
    }
    const wrap = h('div', 'thumbs');
    DECK.slides.forEach((s, j) => {
      build(s);
      if (j !== DECK.i) setSteps(s, s.steps); // thumbnails show each slide finished
      const thumb = h('div', 'thumb');
      const clone = s.el.cloneNode(true);
      clone.removeAttribute('id');
      clone.classList.remove('is-current', 'is-leaving', 'is-card', 'is-face');
      clone.style.cssText = '';
      thumb.append(clone, h('span', 'tn', `${pad(j + 1)}  ${esc(s.el.dataset.label || '')}`));
      thumb.addEventListener('click', () => jumpFromGrid(j));
      wrap.append(thumb);
    });
    gridEl.replaceChildren(wrap);
    gridEl.classList.add('open');
    gridSel = DECK.i;
    markGrid();
  }

  function markGrid() {
    gridEl.querySelectorAll('.thumb').forEach((t, j) => t.classList.toggle('now', j === gridSel));
    // keep the selected thumbnail in view (offsets are in stage pixels, so the stage's scale doesn't matter)
    const t = gridEl.querySelectorAll('.thumb')[gridSel];
    if (t.offsetTop < gridEl.scrollTop) gridEl.scrollTop = t.offsetTop - 40;
    else if (t.offsetTop + t.offsetHeight > gridEl.scrollTop + gridEl.clientHeight) gridEl.scrollTop = t.offsetTop + t.offsetHeight - gridEl.clientHeight + 40;
  }

  function jumpFromGrid(j) {
    gridEl.classList.remove('open');
    if (j !== DECK.i) show(j, j > DECK.i ? 1 : -1, { step: j > DECK.i ? undefined : DECK.slides[j].steps, kind: 'blur' });
  }

  function gridKey(e) {
    const cols = 4;
    const n = DECK.slides.length;
    const moves = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: cols, ArrowUp: -cols };
    if (moves[e.key] !== undefined) {
      gridSel = Math.max(0, Math.min(n - 1, gridSel + moves[e.key]));
      markGrid();
      e.preventDefault();
    } else if (e.key === 'Enter' || e.key === ' ') {
      jumpFromGrid(gridSel);
      e.preventDefault();
    } else if (e.key === 'Escape' || e.key === 'g' || e.key === 'G') {
      gridEl.classList.remove('open');
    }
  }

  // ---------- keys, pointer, hash ----------
  function key(k) {
    switch (k) {
      case 'ArrowRight': case 'ArrowDown': case ' ': case 'PageDown': case 'Enter': next(); break;
      case 'ArrowLeft': case 'ArrowUp': case 'PageUp': case 'Backspace': prev(); break;
      case 'Home': show(0, -1, { step: 0, kind: 'blur' }); break;
      case 'End': show(DECK.slides.length - 1, 1, { step: DECK.slides[DECK.slides.length - 1].steps, kind: 'blur' }); break;
      case 'g': case 'G': openGrid(); break;
      case 'b': case 'B':
        DECK.bg = BGS[(BGS.indexOf(DECK.bg) + 1) % BGS.length];
        applyBg();
        paint();
        break;
      case 't': case 'T':
        DECK.transition = MODES[(MODES.indexOf(DECK.transition) + 1) % MODES.length];
        paint();
        break;
      case 'a': case 'A':
        html.dataset.accent = ACCENTS[(ACCENTS.indexOf(html.dataset.accent) + 1) % ACCENTS.length];
        DECK.emit('theme');
        paint();
        break;
      case 'p': case 'P':
        window.open(`${location.pathname}?presenter`, 'motion-deck-presenter', 'width=1400,height=860');
        break;
      case 'f': case 'F':
        if (document.fullscreenElement) document.exitFullscreen();
        else if (html.requestFullscreen) html.requestFullscreen();
        break;
      case 'h': case 'H': html.dataset.chrome = html.dataset.chrome === 'off' ? 'on' : 'off'; break;
      case '?': toggleHelp(); break;
      case 'Escape': if (helpEl) helpEl.classList.remove('open'); break;
      default:
    }
  }

  function liveInput() {
    addEventListener('keydown', e => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (isOpen(gridEl)) return gridKey(e);
      if ([' ', 'ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown', 'PageDown', 'PageUp', 'Backspace'].includes(e.key)) e.preventDefault();
      key(e.key);
    });
    stage.addEventListener('click', e => {
      if (e.target.closest('a, button, input, .key, .overlay')) return;
      next();
    });
    let x0 = null;
    addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse') x0 = e.clientX; });
    addEventListener('pointerup', e => {
      if (x0 === null) return;
      const dx = e.clientX - x0;
      x0 = null;
      if (Math.abs(dx) > 70) (dx < 0 ? next : prev)();
    });
    addEventListener('hashchange', () => {
      const m = location.hash.match(/^#\/(\d+)(?:\/(\d+))?/);
      if (m) go(+m[1] - 1, m[2] !== undefined ? +m[2] : 0);
    });
    if (channel) {
      channel.onmessage = e => {
        const m = e.data || {};
        if (m.type === 'hello') post();
        if (m.type === 'cmd' && m.cmd === 'next') next();
        if (m.type === 'cmd' && m.cmd === 'prev') prev();
      };
    }
  }

  // ---------- presenter window and its follower view ----------
  function presenter() {
    html.dataset.mode = 'presenter';
    const base = location.pathname;
    const ui = h('div', 'presenter', `
      <header><span class="p-count">waiting for the deck…</span><span class="p-step"></span><span class="p-name"></span>
        <button data-cmd="prev">← Back</button><button data-cmd="next">Next →</button>
        <span class="p-timer" title="R resets">00:00</span></header>
      <section class="p-now"><iframe title="Current slide" src="${base}?follow=1&chrome=0"></iframe></section>
      <aside><div class="p-label">Next</div><div class="p-next"><iframe title="Next slide"></iframe></div>
        <div class="p-label">Notes</div><div class="p-notes"></div></aside>`);
    document.body.append(ui);
    let t0 = Date.now();
    const timer = ui.querySelector('.p-timer');
    setInterval(() => {
      const s = Math.floor((Date.now() - t0) / 1000);
      timer.textContent = `${pad(Math.floor(s / 60))}:${pad(s % 60)}`;
    }, 500);
    const cmd = c => channel && channel.postMessage({ type: 'cmd', cmd: c });
    ui.querySelectorAll('[data-cmd]').forEach(b => b.addEventListener('click', () => cmd(b.dataset.cmd)));
    addEventListener('keydown', e => {
      if (['ArrowRight', ' ', 'PageDown'].includes(e.key)) { cmd('next'); e.preventDefault(); }
      if (['ArrowLeft', 'PageUp'].includes(e.key)) { cmd('prev'); e.preventDefault(); }
      if (e.key === 'r' || e.key === 'R') t0 = Date.now();
    });
    let lastNext = null;
    if (channel) {
      channel.onmessage = e => {
        const m = e.data || {};
        if (m.type !== 'state') return;
        ui.querySelector('.p-count').textContent = `Slide ${pad(m.i + 1)} / ${pad(m.n)}`;
        ui.querySelector('.p-step').textContent = m.steps ? `step ${m.step} / ${m.steps}` : '';
        ui.querySelector('.p-name').textContent = m.label;
        ui.querySelector('.p-notes').innerHTML = m.notes || '<span style="color:#777">No notes on this slide.</span>';
        if (m.next !== lastNext) {
          lastNext = m.next;
          ui.querySelector('.p-next iframe').src = m.next ? `${base}?capture=${m.next}&chrome=0` : 'about:blank';
        }
      };
      channel.postMessage({ type: 'hello' });
    }
  }

  function follow() {
    html.dataset.chrome = params.get('chrome') === '0' ? 'off' : 'on';
    if (!channel) return;
    channel.onmessage = e => {
      const m = e.data || {};
      if (m.type === 'state') go(m.i, m.step);
    };
    channel.postMessage({ type: 'hello' });
  }

  // ---------- print: every slide finished, one per page ----------
  function printAll() {
    html.dataset.print = '1';
    html.dataset.capture = '1';
    const n = DECK.slides.length;
    DECK.slides.forEach((s, j) => {
      build(s);
      setSteps(s, s.steps);
      s.el.classList.add('is-current');
      s.el.append(h('div', 'print-foot', `<span>${pad(j + 1)} / ${pad(n)}</span><span>${esc(s.el.dataset.label || '')}</span>`));
    });
    DECK.printing = true;
    DECK.emit('print');
  }

  // ---------- capture: one exact still for headless screenshots ----------
  function slideIndex(ref) {
    if (/^\d+$/.test(ref)) return Math.max(0, Math.min(DECK.slides.length - 1, +ref - 1));
    const j = DECK.slides.findIndex(s => s.id === ref);
    if (j < 0) fail(`capture: no slide "${ref}"`);
    return Math.max(0, j);
  }

  function capture(spec) {
    const m = String(spec).match(/^([\w-]+)(?:\.(\d+))?(?:@([\d.]+))?$/);
    if (!m) return fail(`capture: can't read "${spec}"`);
    const idx = slideIndex(m[1]);
    const s = build(DECK.slides[idx]);
    const step = m[2] !== undefined ? Math.min(+m[2], s.steps) : s.steps;
    const t = m[3] !== undefined ? +m[3] : null;
    html.dataset.capture = '1'; // CSS transitions off, so a still never catches a colour mid-fade
    html.dataset.chrome = params.get('chrome') === '0' ? 'off' : 'on';
    DECK.i = idx;
    setWorld(s);
    s.el.classList.add('is-current');
    if (params.has('from') && t !== null) {
      const fi = slideIndex(params.get('from'));
      const f = build(DECK.slides[fi]);
      setSteps(f, f.steps);
      setSteps(s, -1);
      f.el.classList.add('is-leaving');
      const dir = fi < idx ? 1 : -1;
      const kind = pick(f, s, dir);
      DECK.lastKind = kind;
      DECK.step = 0;
      // seek(t, false): callbacks must run, because count and type write their text in onUpdate
      const { tl, enterAt } = transition(f.el, s.el, kind, dir);
      tl.seek(Math.min(t, tl.duration()), false).pause();
      if (t > enterAt) s.tls[0].seek(t - enterAt, false).pause();
      DECK.captured = { i: idx, t, from: fi, kind };
    } else {
      setSteps(s, step - 1);
      if (t === null) s.tls[step].progress(1).pause();
      else s.tls[step].seek(t, false).pause();
      DECK.step = step;
      DECK.captured = { i: idx, t: t === null ? 30 : t, step };
    }
    paint();
    DECK.emit('capture', DECK.captured);
  }

  // ---------- report: what tools/shoot.py reads (?capture=1&report=1) ----------
  // Every slide with its steps and timings. Each step is measured as it looks once that click is done: every box
  // and every line of text must sit in the safe area and nothing may be cut off. At the end, windows, stickers and
  // burst tiles must not pile up on one spot. Decorations that bleed off the edge on purpose are exempt from the
  // safe area: .ghost-num, .burst, and anything marked data-bleed.
  function report() {
    const safe = { left: 40, top: 96, right: 1920 - 40, bottom: 1080 - 80 };
    const BOXES = '.card,.window,.sticker,.bubble,.definition,.quote,.chip,.tag,.big-num,img,svg,figure,table,pre,.bars,.timeline,[data-widget]';
    const FIGURES = '[data-anim=count],.big-num,.stat .num,.bars b,h1,h2,h3,.display,.h2,.h3';
    const count = t => t.split(/\s+/).filter(Boolean).length;
    const name = e => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className ? '.' + e.className.split(' ')[0] : '');
    const slides = DECK.slides.map(s => {
      const out = [];
      const flagged = new Set();
      let words = 0;
      let figures = [];
      let text = '';
      const wasCurrent = s.el.classList.contains('is-current');
      s.el.classList.add('is-current'); // visible, so checkVisibility can judge each element
      keepState(s, () => {
        for (let k = 0; k <= s.steps; k++) {
          setSteps(s, k);
          const box0 = s.el.getBoundingClientRect();
          const z = box0.width / 1920 || 1;
          const rel = r => [(r.left - box0.left) / z, (r.top - box0.top) / z, (r.right - box0.left) / z, (r.bottom - box0.top) / z];
          const outside = ([l, t, r, b]) => l < safe.left - 1 || t < safe.top - 1 || r > safe.right + 1 || b > safe.bottom + 1;
          const shown = e => !e.closest('.notes, .ghost-num, .burst, [data-bleed]') && stepOf(e, s.el) <= k
            && e.checkVisibility({ opacityProperty: true, visibilityProperty: true });
          const flag = (e, box, why) => {
            if (flagged.has(e)) return;
            flagged.add(e);
            out.push({ el: name(e), text: (e.textContent || '').trim().slice(0, 40), box: box.map(Math.round), why, step: k });
          };
          s.el.querySelectorAll(BOXES).forEach(e => {
            if (!shown(e)) return;
            const r = e.getBoundingClientRect();
            if (r.width < 1 || r.height < 1) return;
            const cs = getComputedStyle(e);
            const cut = e instanceof HTMLElement
              && ((e.scrollWidth > e.clientWidth + 2 && !['visible', 'clip'].includes(cs.overflowX))
                || (e.scrollHeight > e.clientHeight + 4 && !['visible', 'clip'].includes(cs.overflowY)));
            if (cut) flag(e, rel(r), 'cut off');
            else if (outside(rel(r))) flag(e, rel(r), 'outside');
          });
          // every line of text, whatever element holds it
          const walk = document.createTreeWalker(s.el, NodeFilter.SHOW_TEXT);
          for (let n = walk.nextNode(); n; n = walk.nextNode()) {
            const e = n.parentElement;
            if (!n.textContent.trim() || !shown(e)) continue;
            const range = document.createRange();
            range.selectNodeContents(n);
            const r = [...range.getClientRects()].find(q => q.width >= 1 && outside(rel(q)));
            if (r) flag(e, rel(r), 'text outside');
          }
          if (k < s.steps) continue;
          // the end state: groups placed child by child, the words, and the figures shown
          s.el.querySelectorAll('.stack-windows, .stickers, .burst').forEach(group => {
            const kids = [...group.children].filter(c => c.checkVisibility({ opacityProperty: true }));
            const spots = new Set(kids.map(c => { const r = c.getBoundingClientRect(); return `${Math.round(r.left)},${Math.round(r.top)}`; }));
            if (kids.length > 1 && spots.size < kids.length) {
              flag(group, rel(group.getBoundingClientRect()), `${kids.length - spots.size + 1} of ${kids.length} children on one spot: positions missing`);
            }
            if (group.classList.contains('burst')) {
              const lost = kids.find(c => { const [l, t, r, b] = rel(c.getBoundingClientRect()); const x = (l + r) / 2; const y = (t + b) / 2; return x < 0 || x > 1920 || y < safe.top || y > safe.bottom; });
              if (lost) flag(lost, rel(lost.getBoundingClientRect()), 'burst tile off the slide or in the chrome band');
            }
          });
          // The slide's text as the browser lays it out (innerText), for the word count and the check's writing lint.
          // textContent ran the words of neighbouring blocks together ("PlanPick the work"). Here blocks, flex items,
          // table cells and SVG labels stand apart, while inline markup, its padding and SplitText's wrappers never
          // split a word ("cutting-<b>edge</b>", "<b>Plan</b>:"). The notes are display: none, so they are left out,
          // and so is text a hook hides with visibility or display (motion.md: hide with opacity). Words set apart only
          // by layout read as one, such as a margin, two inline-blocks (.tag) or <tspan>s placed with x and y: put a
          // space between them in the markup.
          const visible = s.el.innerText;
          words = count(visible);
          text = visible.replace(/\s+/g, ' ').trim().slice(0, 3000);
          // innerText is HTML only: a figure in an SVG (a <text data-anim="count">) is read with textContent
          figures = [...new Set([...s.el.querySelectorAll(FIGURES)].filter(e => !e.closest('.notes'))
            .flatMap(e => (e instanceof HTMLElement ? e.innerText : e.textContent).match(/\d[\d,]*(?:\.\d+)?/g) || []))];
        }
      });
      if (!wasCurrent) s.el.classList.remove('is-current');
      const notesEl = s.el.querySelector('.notes');
      const headEl = s.el.querySelector('h1[data-anim], h2[data-anim], .display[data-anim], .h2[data-anim]');
      const prevSlide = DECK.slides[s.idx - 1];
      let kind = 'none';
      let enter = 0;
      let trans = 0;
      if (prevSlide) {
        build(prevSlide);
        kind = pick(prevSlide, s, 1);
        const t = transition(prevSlide.el, s.el, kind, 1);
        enter = t.enterAt;
        trans = t.tl.duration();
        t.tl.kill();
        cleanup(prevSlide.el, s.el);
      }
      return {
        n: s.idx + 1, id: s.id, steps: s.steps, label: s.el.dataset.label || '', section: s.el.dataset.section || '',
        world: s.el.dataset.world, notes: notesEl ? count(notesEl.textContent) : 0, words, outside: out,
        figures, src: !!s.el.querySelector('.src, .cite'), head: headEl ? headEl.dataset.anim : '', text,
        accentHead: !!s.el.querySelector('h1 .accent, h2 .accent, .display .accent, .h2 .accent'),
        anims: [...new Set([...s.el.querySelectorAll('[data-anim]')].map(e => e.dataset.anim).concat([...s.el.querySelectorAll('[data-widget]')].map(e => 'widget:' + e.dataset.widget)))],
        kind, enter: +enter.toFixed(2), transition: +trans.toFixed(2), durations: s.tls.map(tl => +tl.duration().toFixed(2)),
      };
    });
    const pre = h('pre', '', '');
    pre.id = 'deck-report';
    pre.hidden = true;
    const display = (getComputedStyle(html).getPropertyValue('--font-display').split(',')[0] || '').trim().replace(/^['"]|['"]$/g, '');
    pre.textContent = JSON.stringify({ slides, errors, gallery: html.hasAttribute('data-gallery'), bg: html.dataset.bg, display,
      fonts: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family) });
    document.body.append(pre);
  }

  // ---------- self-test of the controls (?selftest=1): what tools/shoot.py --check reads ----------
  // Walks every step forward and back, opens the grid and help, cycles B, T and A, and loads the presenter
  // window in a frame: it must get the deck's state, and its → key must move the deck (the clicker path).
  // No animation needs to finish: each move settles the last.
  async function selftest() {
    const out = { states: 0, visited: 0, forward: false, back: false, grid: false, keys: {}, presenter: false, errors: [] };
    DECK.slides.forEach(s => { build(s); out.states += s.steps + 1; });
    show(0, 1, { step: 0, kind: 'none' });
    const seen = new Set([`${DECK.i}.${DECK.step}`]);
    for (let guard = 0; guard < out.states + 5; guard++) {
      const before = `${DECK.i}.${DECK.step}`;
      next();
      const now = `${DECK.i}.${DECK.step}`;
      if (now === before) break;
      seen.add(now);
    }
    out.visited = seen.size;
    out.forward = seen.size === out.states;
    for (let guard = 0; guard < out.states + 5 && (DECK.i > 0 || DECK.step > 0); guard++) prev();
    settle();
    out.back = DECK.i === 0 && DECK.step === 0;
    key('g');
    out.grid = isOpen(gridEl) && gridEl.querySelectorAll('.thumb').length === DECK.slides.length;
    gridEl.classList.remove('open');
    const cycle = (k, read, n) => { const a = read(); key(k); const changed = read() !== a; for (let j = 1; j < n; j++) key(k); return changed && read() === a; };
    out.keys.background = cycle('b', () => DECK.bg, BGS.length);
    out.keys.transition = cycle('t', () => DECK.transition, MODES.length);
    out.keys.accent = cycle('a', () => html.dataset.accent, ACCENTS.length);
    key('?');
    out.keys.help = isOpen(helpEl);
    key('Escape');
    // The result so far is written before each wait on the presenter window, with that step marked failed: if
    // Chrome's time runs out during a wait, the page still names the step that didn't finish.
    const pre = h('pre', '', '');
    pre.id = 'deck-selftest';
    pre.hidden = true;
    document.body.append(pre);
    const write = () => { out.errors = errors.slice(); pre.textContent = JSON.stringify(out); };
    write();
    const frame = h('iframe');
    frame.style.cssText = 'position:fixed;left:0;top:0;width:1280px;height:800px;visibility:hidden';
    frame.src = `${location.pathname}?presenter`;
    // The waits count 100 ms ticks of headless Chrome's virtual clock, which runs on while the presenter window
    // loads the deck again in its own frames. So the ticks start once that load is done. (Ticks during the load,
    // as a limit on it, failed remote in 4 of 34 runs; waiting on the load event failed it in none of 42.)
    const loaded = new Promise(r => frame.addEventListener('load', r, { once: true }));
    document.body.append(frame);
    await loaded;
    const wait = async (ok, tries) => { for (let t = 0; t < tries && !ok(); t++) await new Promise(r => setTimeout(r, 100)); return ok(); };
    out.presenter = await wait(() => {
      const count = frame.contentDocument && frame.contentDocument.querySelector('.p-count');
      return !!count && /^Slide 01 \//.test(count.textContent);
    }, 60);
    if (out.presenter) {
      out.keys.remote = false;
      write();
      const W = frame.contentWindow;
      W.dispatchEvent(new W.KeyboardEvent('keydown', { key: 'ArrowRight' }));
      out.keys.remote = await wait(() => DECK.i > 0 || DECK.step > 0, 60);
    }
    frame.remove();
    write();
  }

  // ---------- start ----------
  async function init() {
    DECK.slides = [...slidesEl.querySelectorAll(':scope > .slide')].map((el, idx) => ({ el, idx, id: el.id || `s${idx + 1}`, built: false, tls: [], steps: 0 }));
    html.dataset.defaultWorld = html.dataset.world || 'paper';
    html.dataset.world = html.dataset.defaultWorld;
    // every slide carries its own world, so the slide leaving keeps its colours while the deck turns to a new act
    DECK.slides.forEach(s => { s.el.dataset.world ||= html.dataset.defaultWorld; });
    if (params.get('accent')) html.dataset.accent = params.get('accent');
    html.dataset.accent ||= ACCENTS[0];
    html.dataset.mode = MODE;
    if (window.lucide && window.lucide.createIcons) {
      try { window.lucide.createIcons(); } catch (e) { fail(`icons: ${e.message}`); }
    }
    fit();
    addEventListener('resize', fit);
    if (MODE === 'presenter') return presenter();
    chrome();
    // SplitText measures lines, so every font the deck uses must be in before a slide is built
    const cs = getComputedStyle(html);
    const families = ['--font-display', '--font-text', '--font-mono']
      .map(v => (cs.getPropertyValue(v).split(',')[0] || '').trim().replace(/^['"]|['"]$/g, '')).filter(Boolean);
    const loads = [...new Set(families)].flatMap(f => [`700 1em "${f}"`, `400 1em "${f}"`, `italic 400 1em "${f}"`]);
    await Promise.race([
      Promise.all(loads.map(f => document.fonts.load(f).catch(() => null))).then(() => document.fonts.ready),
      new Promise(r => setTimeout(r, 4000)),
    ]);
    if (MODE === 'print') {
      printAll();
    } else if (MODE === 'capture') {
      capture(params.get('capture'));
      if (params.has('report')) report();
    } else {
      const m = location.hash.match(/^#\/(\d+)(?:\/(\d+))?/);
      const start = m ? +m[1] - 1 : 0;
      show(start, 1, m && m[2] !== undefined ? { step: +m[2] } : {});
      if (MODE === 'follow') follow();
      else liveInput();
      if (params.has('selftest')) await selftest();
    }
    html.dataset.ready = '1';
  }

  Object.assign(DECK, { next, prev, go, build, capture, show, toStep, atFinished });
  init().catch(fail);
})();
