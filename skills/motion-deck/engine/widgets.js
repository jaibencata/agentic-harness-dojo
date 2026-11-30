/* motion-deck widgets: diagrams the engine builds from one element and wires to the slide's steps.

   <svg class="ring" data-widget="ring" data-items="Plan|Build|Test|Ship" data-center="Sprint" data-sub="every two weeks">
     A cycle. It draws itself on the step it appears on; then item k lights on step (from + k - 1), where
     from = data-step-from (default: the next step). data-close="false" drops the last step that closes the loop.
   <div class="pipeline" data-widget="pipeline" data-items="Build|Test|Ship" data-notes="12 services|640 tests|1 release">
     A line of stages; stage k lights on step (from + k - 1).
   <div class="waffle" data-widget="waffle" data-groups="Failed:24|Flaky:16|Passed:600" data-cols="41">
     One tile per item. Tiles appear grey; with data-step-from, group k colours in on step (from + k - 1);
     without it, every group colours in as the waffle appears.

   A widget returns { steps, animate(tls) }: the engine sizes the slide's steps to fit, then calls animate. */
(() => {
  const g = window.gsap;
  const pad = n => String(n).padStart(2, '0');
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const list = v => (v || '').split('|').map(s => s.trim());
  const firstStep = (el, entry) => (el.dataset.stepFrom !== undefined ? +el.dataset.stepFrom : entry + 1);

  const W = {
    ring(svg, { entry }) {
      const items = list(svg.dataset.items).filter(Boolean);
      const N = items.length;
      const from = firstStep(svg, entry);
      const close = svg.dataset.close !== 'false';
      const C = 430;
      const R = 290;
      svg.setAttribute('viewBox', '0 0 860 860');
      const d = `M${C},${C - R} A${R},${R} 0 1,1 ${C},${C + R} A${R},${R} 0 1,1 ${C},${C - R}`;
      // the pulse sits under the nodes, so a lit node's number stays readable when the pulse arrives
      let out = `<path class="track" d="${d}"/><path class="progress" d="${d}"/><g class="pulse"><circle class="halo" r="30"/><circle class="dot" r="13"/></g>`;
      items.forEach((name, j) => {
        const a = ((-90 + (j * 360) / N) * Math.PI) / 180;
        const x = C + R * Math.cos(a);
        const y = C + R * Math.sin(a);
        const cos = Math.cos(a);
        const anchor = cos > 0.3 ? 'start' : cos < -0.3 ? 'end' : 'middle';
        const lx = 78 * Math.cos(a) + (anchor === 'start' ? -6 : anchor === 'end' ? 6 : 0);
        const ly = 78 * Math.sin(a);
        out += `<g class="node" data-state="idle" transform="translate(${x.toFixed(1)} ${y.toFixed(1)})"><circle r="44"/>`
          + `<text class="n">${pad(j + 1)}</text><text class="lbl" x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="${anchor}">${esc(name)}</text></g>`;
      });
      if (svg.dataset.center) {
        out += `<g class="core"><text class="c1" x="${C}" y="${C + 4}">${esc(svg.dataset.center)}</text>`
          + `${svg.dataset.sub ? `<text class="c2" x="${C}" y="${C + 52}">${esc(svg.dataset.sub)}</text>` : ''}</g>`;
      }
      svg.innerHTML = out;
      return {
        steps: from + N - 1 + (close ? 1 : 0),
        animate(tls) {
          const track = svg.querySelector('.track');
          const progress = svg.querySelector('.progress');
          const pulse = svg.querySelector('.pulse');
          const nodes = [...svg.querySelectorAll('.node')];
          const along = (a, b) => ({ motionPath: { path: track, align: track, alignOrigin: [0.5, 0.5], start: a, end: b } });
          const state = (k, j, s, at) => tls[k].set(nodes[j], { attr: { 'data-state': s } }, at);
          const pop = (k, j, at) => tls[k].fromTo(nodes[j].querySelector('circle'), { scale: 1 },
            { scale: 1.22, duration: 0.2, yoyo: true, repeat: 1, ease: 'power2.out', transformOrigin: '50% 50%' }, at);
          g.set(progress, { drawSVG: '0% 0%' });
          g.set(pulse, along(0, 0));
          g.set(pulse, { opacity: 0, scale: 0.3, transformOrigin: '50% 50%' });

          tls[entry].from(track, { drawSVG: '0%', duration: 1.3, ease: 'power2.inOut' }, 0.25)
            .from(nodes, { opacity: 0, scale: 0.3, transformOrigin: '50% 50%', duration: 0.55, ease: 'back.out(2)', stagger: 0.08 }, 0.45);
          const core = svg.querySelector('.core');
          if (core) tls[entry].from(core, { opacity: 0, y: 24, duration: 0.7, ease: 'power3.out' }, 0.9);

          tls[from].to(pulse, { opacity: 1, scale: 1, duration: 0.5, ease: 'back.out(2.2)' }, 0.1);
          state(from, 0, 'on', 0.15);
          pop(from, 0, 0.15);
          for (let j = 1; j < N; j++) {
            const k = from + j;
            tls[k].to(pulse, { ...along((j - 1) / N, j / N), duration: 0.9, ease: 'power2.inOut' }, 0)
              .to(progress, { drawSVG: `0% ${(j * 100) / N}%`, duration: 0.9, ease: 'power2.inOut' }, 0);
            state(k, j - 1, 'done', 0.05);
            state(k, j, 'on', 0.8);
            pop(k, j, 0.8);
          }
          if (close) {
            const k = from + N;
            tls[k].to(pulse, { ...along((N - 1) / N, 1), duration: 0.9, ease: 'power2.inOut' }, 0)
              .to(progress, { drawSVG: '0% 100%', duration: 0.9, ease: 'power2.inOut' }, 0)
              .fromTo(progress, { strokeWidth: 6 }, { strokeWidth: 12, duration: 0.3, yoyo: true, repeat: 1, ease: 'power2.out' }, 0.9);
            state(k, N - 1, 'done', 0.05);
            state(k, 0, 'on', 0.85);
            pop(k, 0, 0.85);
          }
        },
      };
    },

    pipeline(el, { entry }) {
      const items = list(el.dataset.items).filter(Boolean);
      const notes = list(el.dataset.notes);
      const N = items.length;
      const from = firstStep(el, entry);
      const xs = items.map((_, j) => (N === 1 ? 50 : 8 + (j * 84) / (N - 1)));
      // the SVG uses the element's own width in stage pixels, so the drawn line's dash maths stays exact
      const w = el.offsetWidth || 1640;
      el.innerHTML = `<svg viewBox="0 0 ${w} 100" aria-hidden="true">`
        + `<line class="track" x1="${(xs[0] * w) / 100}" y1="50" x2="${(xs[N - 1] * w) / 100}" y2="50"/>`
        + `<line class="progress" x1="${(xs[0] * w) / 100}" y1="50" x2="${(xs[N - 1] * w) / 100}" y2="50"/></svg>`
        + items.map((name, j) => `<div class="stage-node" data-state="idle" style="left:${xs[j]}%"><div class="disc">${pad(j + 1)}</div>`
          + `<div class="name">${esc(name)}</div>${notes[j] ? `<div class="note">${esc(notes[j])}</div>` : ''}</div>`).join('');
      return {
        steps: from + N - 1,
        animate(tls) {
          const track = el.querySelector('.track');
          const progress = el.querySelector('.progress');
          const nodes = [...el.querySelectorAll('.stage-node')];
          g.set(progress, { drawSVG: '0% 0%' });
          tls[entry].from(track, { drawSVG: '0%', duration: 1, ease: 'power2.inOut' }, 0.2)
            .from(nodes, { opacity: 0, y: 30, duration: 0.6, ease: 'power3.out', stagger: 0.08 }, 0.35);
          nodes.forEach((node, j) => {
            const k = from + j;
            const at = j > 0 ? 0.7 : 0.1;
            if (j > 0) {
              tls[k].to(progress, { drawSVG: `0% ${(j / (N - 1)) * 100}%`, duration: 0.8, ease: 'power2.inOut' }, 0);
              tls[k].set(nodes[j - 1], { attr: { 'data-state': 'done' } }, 0.05);
            }
            tls[k].set(node, { attr: { 'data-state': 'on' } }, at);
            tls[k].fromTo(node.querySelector('.disc'), { scale: 1 }, { scale: 1.18, duration: 0.2, yoyo: true, repeat: 1, ease: 'power2.out' }, at);
          });
        },
      };
    },

    waffle(el, { entry }) {
      const groups = list(el.dataset.groups).filter(Boolean).map(s => {
        const i = s.lastIndexOf(':');
        return { name: s.slice(0, i).trim(), n: Math.max(0, parseInt(s.slice(i + 1), 10) || 0) };
      });
      const total = groups.reduce((a, b) => a + b.n, 0);
      const cols = +(el.dataset.cols || Math.ceil(Math.sqrt(total * 2.4)));
      const stepped = el.dataset.stepFrom !== undefined;
      const from = stepped ? +el.dataset.stepFrom : entry;
      let tiles = '';
      groups.forEach((gr, gi) => { for (let i = 0; i < gr.n; i++) tiles += `<i class="tile g${gi}" data-on="0"></i>`; });
      el.innerHTML = `<div class="tiles" style="grid-template-columns:repeat(${cols},1fr)">${tiles}</div>`
        + `<div class="legend">${groups.map((gr, gi) => `<span class="lg"><i class="sw g${gi}"></i>${esc(gr.name)} <b>${gr.n}</b></span>`).join('')}</div>`;
      return {
        steps: stepped ? from + groups.length - 1 : entry,
        animate(tls) {
          const all = [...el.querySelectorAll('.tiles .tile')];
          const legends = [...el.querySelectorAll('.legend .lg')];
          // scale only: an opacity tween would leave an inline opacity that beats the CSS "lit" state
          tls[entry].from(all, { scale: 0, duration: 0.4, ease: 'back.out(1.6)', stagger: { each: Math.min(0.004, 1.2 / Math.max(1, all.length)), from: 'start' } }, 0.2);
          let start = 0;
          groups.forEach((gr, gi) => {
            const k = stepped ? from + gi : entry;
            const at = stepped ? 0.1 : 1.1 + gi * 0.5;
            const mine = all.slice(start, start + gr.n);
            start += gr.n;
            const each = Math.min(0.006, 0.7 / Math.max(1, mine.length));
            mine.forEach((t, i) => tls[k].set(t, { attr: { 'data-on': '1' } }, at + i * each));
            tls[k].from(legends[gi], { opacity: 0, y: 14, duration: 0.5, ease: 'power3.out' }, at);
          });
        },
      };
    },
  };

  window.WIDGETS = W;
})();
