/* motion-deck: the animation vocabulary.
   Put data-anim="<name>" on an element. The engine calls MOTION[name](el) when it builds the element's step,
   adds the result to that step's timeline, and plays, reverses or seeks the timeline. "from" tweens put the
   element in its hidden state at build time, so nothing flashes before its step.
   Options are data attributes: data-duration, data-stagger, data-from (rise: up|down|left|right),
   data-rot (stamp), data-to / data-from-value / data-decimals / data-prefix / data-suffix / data-format (count).
   Add your own: MOTION.myname = el => gsap.from(el, {...}) in the deck's deck.js. */
(() => {
  const g = window.gsap;
  g.registerPlugin(SplitText, DrawSVGPlugin, MotionPathPlugin, CustomEase);

  const num = (v, d) => (v === undefined || v === '' || Number.isNaN(parseFloat(v)) ? d : parseFloat(v));
  const dur = (el, d) => num(el.dataset.duration, d);
  const shapesIn = el =>
    el.matches('path,line,polyline,polygon,circle,ellipse,rect') ? [el] : [...el.querySelectorAll('path,line,polyline,polygon,circle,ellipse,rect')];
  const offsets = { up: { y: 46 }, down: { y: -46 }, left: { x: -90 }, right: { x: 90 } };

  const M = {
    // ---- one element ----
    rise: el => g.from(el, { ...(offsets[el.dataset.from] || offsets.up), opacity: 0, duration: dur(el, 0.8), ease: 'power3.out' }),
    fade: el => g.from(el, { opacity: 0, duration: dur(el, 0.7), ease: 'power1.out' }),
    pop: el => g.from(el, { scale: 0.4, opacity: 0, duration: dur(el, 0.7), ease: 'back.out(1.9)' }),
    blur: el => g.from(el, { opacity: 0, filter: 'blur(22px)', scale: 1.04, duration: dur(el, 1), ease: 'power3.out' }),
    focus: el => g.from(el, { opacity: 0, filter: 'blur(26px)', scale: 1.18, duration: dur(el, 1.2), ease: 'expo.out' }),
    stamp: el => g.from(el, { scale: 1.5, rotation: num(el.dataset.rot, -4), opacity: 0, duration: dur(el, 0.55), ease: 'back.out(2)' }),
    tilt: el => g.from(el, { rotationY: -38, rotationX: 10, z: -300, opacity: 0, transformPerspective: 1600, duration: dur(el, 1.1), ease: 'power3.out' }),
    // highlighter sweep: the element needs a background-image (class "mark" gives one)
    mark: el => {
      const height = (getComputedStyle(el).backgroundSize.split(' ')[1] || '38%');
      return g.from(el, { backgroundSize: `0% ${height}`, duration: dur(el, 0.7), ease: 'power2.inOut' });
    },

    // ---- text, split by GSAP SplitText (the engine waits for fonts first) ----
    // each line rises out of its mask; masks have 0.22em of room below (deck.css), so lines start at 145%
    lines: el => {
      const s = SplitText.create(el, { type: 'lines', mask: 'lines', linesClass: 'sl-line' });
      return g.from(s.lines, { yPercent: 145, duration: dur(el, 1.05), ease: 'expo.out', stagger: num(el.dataset.stagger, 0.11) });
    },
    words: el => {
      const s = SplitText.create(el, { type: 'words', wordsClass: 'sl-word' });
      return g.from(s.words, { y: 34, opacity: 0, filter: 'blur(10px)', duration: dur(el, 0.8), ease: 'power3.out', stagger: num(el.dataset.stagger, 0.045) });
    },
    chars: el => {
      const s = SplitText.create(el, { type: 'chars', charsClass: 'sl-char' });
      return g.from(s.chars, { opacity: 0, y: 26, rotateX: -70, duration: dur(el, 0.6), ease: 'power3.out', stagger: num(el.dataset.stagger, 0.022) });
    },
    // types the element's text, one character at a time (terminal lines, file excerpts). Plain text only:
    // markup inside the element (a coloured span) is flattened to its text.
    type: el => {
      const text = el.textContent;
      const o = { n: 0 };
      el.textContent = '';
      return g.to(o, { n: text.length, duration: dur(el, Math.min(2.2, text.length * 0.03)), ease: 'none',
        onUpdate: () => { el.textContent = text.slice(0, Math.round(o.n)); } });
    },

    // ---- SVG strokes draw themselves: underlines, arrows, rings, chart lines ----
    draw: el => g.from(shapesIn(el), { drawSVG: '0%', duration: dur(el, 1.1), ease: 'power2.inOut', stagger: num(el.dataset.stagger, 0.12) }),

    // ---- numbers count up from data-from-value (default 0) to data-to (default: the text as written) ----
    count: el => {
      const to = num(el.dataset.to, parseFloat(el.textContent.replace(/[^0-9.-]/g, '')) || 0);
      const from = num(el.dataset.fromValue, 0);
      const dec = num(el.dataset.decimals, 0);
      const pre = el.dataset.prefix || '';
      const suf = el.dataset.suffix || '';
      const fmt = v => pre + (el.dataset.format === 'plain' ? v.toFixed(dec)
        : v.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec })) + suf;
      const o = { v: from };
      el.textContent = fmt(from);
      return g.timeline()
        .from(el, { opacity: 0, y: 30, duration: 0.5, ease: 'power3.out' }, 0)
        .to(o, { v: to, duration: dur(el, 1.7), ease: 'power2.out', onUpdate: () => { el.textContent = fmt(o.v); } }, 0.05);
    },

    // ---- groups: the element's children, one after another ----
    stagger: el => g.from(el.children, { opacity: 0, y: 40, duration: dur(el, 0.7), ease: 'power3.out', stagger: num(el.dataset.stagger, 0.12) }),
    cascade: el => g.from(el.children, { opacity: 0, x: 130, y: -26, rotation: 3, scale: 0.9, duration: dur(el, 0.85), ease: 'power3.out',
      stagger: num(el.dataset.stagger, 0.2) }),
    wall: el => g.from(el.children, { scale: 0, opacity: 0, duration: dur(el, 0.5), ease: 'back.out(1.6)',
      stagger: { each: num(el.dataset.stagger, 0.006), from: 'center', grid: 'auto' } }),
    // bar chart: each bar's fill grows from the baseline, then its value fades in
    bars: el => {
      const bars = [...el.querySelectorAll('.bar')];
      const tl = g.timeline();
      tl.from(bars.map(b => b.querySelector('i')), { scaleY: 0, transformOrigin: '50% 100%', duration: dur(el, 0.9), ease: 'power3.out', stagger: num(el.dataset.stagger, 0.09) }, 0);
      tl.from(bars.map(b => b.querySelector('b')), { opacity: 0, y: 16, duration: 0.4, stagger: num(el.dataset.stagger, 0.09) }, 0.45);
      tl.from(bars.map(b => b.querySelector('span')), { opacity: 0, duration: 0.4, stagger: num(el.dataset.stagger, 0.09) }, 0.2);
      return tl;
    },
    // children fly out from the element's centre to where the layout puts them
    burst: el => {
      const box = el.getBoundingClientRect();
      const cx = box.left + box.width / 2;
      const cy = box.top + box.height / 2;
      const kids = [...el.children];
      const scale = box.width / (el.offsetWidth || 1) || 1; // stage scale, measured, so a hidden or zoomed page still works
      return g.from(kids, {
        x: (i, k) => { const r = k.getBoundingClientRect(); return (cx - (r.left + r.width / 2)) / scale; },
        y: (i, k) => { const r = k.getBoundingClientRect(); return (cy - (r.top + r.height / 2)) / scale; },
        scale: 0.2, rotation: i => ((i * 47) % 70) - 35, opacity: 0,
        duration: dur(el, 1), ease: 'back.out(1.3)', stagger: num(el.dataset.stagger, 0.035),
      });
    },
  };

  window.MOTION = M;
})();
