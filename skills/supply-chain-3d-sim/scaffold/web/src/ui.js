// UI. Information lives in 2D (the planning-files panel on the left), goods live in the 3D world,
// outcomes sit on the right, the clock runs along the bottom. All client content (files, facts,
// what-if text, assumptions) comes from scenario.js; this file only lays it out.
import { WEEK, DAY, DAYS, T, fmtClock, fmtDur, SHIFT_NAMES, shiftOf, exampleIds } from './core.js';
import { sampleHist, movesOf, TICK } from './model.js';
import { personAt } from './people.js';
import * as S from './scenario.js';

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmtN = (n) => Math.round(n).toLocaleString('en-US');
const SRC = (S.CLIENT && S.CLIENT.sources) || { C: 'call', W: 'files', A: 'assumed' };
const src = (k) => `<span class="src ${k}">${esc(SRC[k] || k)}</span>`;
const pill = (cls, txt) => `<span class="pill ${cls}">${esc(txt)}</span>`;
const ex = (s) => exampleIds(s, S.CLIENT);                    // invented PO numbers read as examples
const IDS_EXAMPLE = !(S.CLIENT && S.CLIENT.idsAreExamples === false);
const lev = (n) => (n === 2 ? 'r' : n === 1 ? 'a' : 'g');
const wosLev = (w) => (w < S.WOS_RULES.red ? 'r' : w < S.WOS_RULES.amber ? 'a' : 'g');
const wosColor = (w) => (w < S.WOS_RULES.red ? '#d14432' : w < S.WOS_RULES.amber ? '#d99411' : '#2f9e62');
// cover: hours under a week, weeks from a week up, everywhere (the same rule as the model's badges)
const fmtWk = (w) => (w >= 6 ? '6+ wk' : w <= 0.004 ? 'out' : w < 1 ? Math.max(1, Math.round(w * 7 * 24)) + ' h' : w.toFixed(1) + ' wk');
const fmtQ = (q, unit) => {
  if (Math.abs(q) >= 1e6) return (q / 1e6).toFixed(2).replace(/\.?0+$/, '') + 'M ' + unit;
  if (Math.abs(q) >= 1e4) return Math.round(q / 1000) + 'k ' + unit;
  return fmtN(q) + ' ' + unit;
};
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);
const MARK = ['①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧'];
const TH = S.THRESHOLDS;
// when the first line opens: the week's real start, for the tiles' zeros
const LINE_START = Math.min(...Object.values(S.LINES).map((pl) => ((S.CAL[pl.cal || S.NODES[pl.node].cal] || [[T(0, 6)]])[0] || [T(0, 6)])[0]));
const ZONE_HELP = {
  stock: ['W', `Red when a stock's floor runway at this site is under ${S.WOS_RULES.red} weeks, the files' own red line (their amber band, ${S.WOS_RULES.red}-${S.WOS_RULES.amber} weeks, stays green on the board). The floor counts usable stock here, trucks already loaded and deliveries on the dock schedule, drained at the site's production rate.`],
  kit: ['A', `How long the kit build has waited for a component: amber from ${TH.stopAmberMin} min, red from 6 h or when a kit order is past due.`],
  work: ['A', `How long a line has been stopped (starved of a material or down). Stops under ${TH.stopAmberMin} min are routine and stay green; amber from ${TH.stopAmberMin} min, red from ${TH.stopRedMin / 60} h.`],
  dc: ['A', `Customer trucks waiting: amber ${TH.dcDueAmberMin} min after the appointment (loading takes about 40), red after ${TH.dcDueRedMin / 60} h or when an order leaves short; a truck waiting over ${TH.doorWaitAmberMin} min for a door also counts.`],
};

export function initUI(ST, api) {
  const app = $('app');
  const L0 = () => ST.logs[ST.scen];
  const lay = ST.layout;
  const siteById = Object.fromEntries(lay.sites.map((s) => [s.id, s]));
  const siteName = (key) => (siteById[key] ? siteById[key].short || siteById[key].name : (S.SUPPLIERS[key] ? S.SUPPLIERS[key].name : key));
  const tickOf = (L, t) => Math.max(0, Math.min(L.nT - 1, Math.floor(t / TICK)));
  const zoneOf = (site, kind) => { const s = siteById[site]; return s ? s.zones.find((z) => z.kind === kind) : null; };
  // badge priority on ties: line stops first, then stock, then warehouses, in board order
  const ZONE_ORDER = S.ZONE_PRIORITY || ['work', 'kit', 'stock', 'dc'].flatMap((k) => lay.sites.flatMap((s) => s.zones.filter((z) => z.kind === k).map((z) => z.id)));
  let lastDom = 0;
  const C = S.CLIENT || { short: 'Client', tagline: 'one week' };
  $('hud-title').textContent = `${C.short} · ${C.tagline}`;

  // ------------------------------------------------------------ layout measures (bar height feeds the CSS + camera)
  const root = document.documentElement;
  const measure = () => {
    root.style.setProperty('--barH', $('bar').offsetHeight + 'px');
    root.style.setProperty('--hudH', $('hud').offsetHeight + 'px');
    api.layoutChanged();
  };
  if (window.ResizeObserver) { const ro = new ResizeObserver(measure); ro.observe($('bar')); ro.observe($('hud')); ro.observe($('left')); }
  addEventListener('resize', measure);

  // ------------------------------------------------------------ controls
  const playBtn = $('b-play');
  const setPlayIcon = () => {
    playBtn.innerHTML = ST.playing
      ? '<svg viewBox="0 0 16 16"><rect x="3" y="2" width="3.5" height="12" rx="1"/><rect x="9.5" y="2" width="3.5" height="12" rx="1"/></svg>'
      : '<svg viewBox="0 0 16 16"><path d="M4 2.2v11.6c0 .6.6.9 1.1.6l9-5.8c.5-.3.5-.9 0-1.2l-9-5.8C4.6 1.3 4 1.6 4 2.2z"/></svg>';
    playBtn.setAttribute('aria-label', ST.playing ? 'Pause' : 'Play');
  };
  playBtn.onclick = () => { api.play(); setPlayIcon(); hideToast(); if (ST.playing && ST.resOpen) closeResult(); };
  $('b-restart').onclick = () => { api.restart(); setPlayIcon(); hideToast(); closeResult(); };
  for (const b of document.querySelectorAll('.seg button')) b.onclick = () => setSpeed(b.dataset.sp);
  function setSpeed(sp) { api.speed(sp); for (const x of document.querySelectorAll('.seg button')) x.classList.toggle('on', x.dataset.sp === sp); }
  $('b-cam').onclick = () => api.resetCamera();
  const hide = (on) => { ST.hidden = on; app.classList.toggle('hidden-ui', on); if (on) closePop(); api.layoutChanged(); };
  $('b-hide').onclick = () => hide(true);
  $('showui').onclick = () => hide(false);
  const phone = () => innerWidth <= 860;
  const files = $('files');
  if (phone()) files.classList.add('collapsed');
  $('files-tog').onclick = () => { files.classList.toggle('collapsed'); $('files-tog').textContent = files.classList.contains('collapsed') ? '+' : '–'; measure(); };
  $('b-files').onclick = () => { files.classList.toggle('collapsed'); if (!files.classList.contains('collapsed')) { closePop(); select(null); closeResult(); } };
  if (!S.WHAT_IF) $('b-whatif').hidden = true;
  let mouseT = 0;
  addEventListener('pointermove', () => { mouseT = performance.now(); app.classList.add('mouse'); });
  addEventListener('keydown', (e) => {
    if (e.target.closest && e.target.closest('input,textarea')) return;
    if (e.key === ' ') { e.preventDefault(); api.play(); setPlayIcon(); if (ST.playing) closeResult(); }
    else if (e.key === 'h' || e.key === 'H') hide(!ST.hidden);
    else if (e.key === 'r' || e.key === 'R') { api.restart(); setPlayIcon(); closeResult(); }
    else if (e.key === 'w' || e.key === 'W') { if (ST.logs.whatif) togglePop('whatif'); }
    else if (e.key === '1') setSpeed('slow'); else if (e.key === '2') setSpeed('normal'); else if (e.key === '3') setSpeed('fast');
    else if (e.key === 'ArrowRight') api.seek(ST.t + 60); else if (e.key === 'ArrowLeft') api.seek(ST.t - 60);
    else if (e.key === 'Escape') { closePop(); select(null); closeResult(); }
  });

  // ------------------------------------------------------------ timeline: nights, days, key-moment flags + chips
  const tl = $('tl');
  const pct = (t) => (t / WEEK * 100).toFixed(3) + '%';
  let html = `<div class="night" style="left:0;width:${pct(360)}"></div>`;
  for (let d = 0; d < 7; d++) html += `<div class="night" style="left:${pct(d * DAY + 1320)};width:${pct(Math.min(480, WEEK - d * DAY - 1320))}"></div>`;
  html += '<div class="past"></div>';
  for (let d = 0; d < 7; d++) html += `<div class="day" style="left:${pct(d * DAY)};width:${pct(DAY)}">${DAYS[d]}</div>`;
  for (let h = 6; h < 168; h += 6) if (h % 24) html += `<div class="tick" style="left:${pct(h * 60)}"></div>`;
  html += '<div id="flags"></div><div class="head"></div>';
  tl.innerHTML = html;
  const pastEl = tl.querySelector('.past'), headEl = tl.querySelector('.head');
  const keyEvents = () => L0().events.filter((e) => e.key && e.t >= 0 && e.t <= WEEK).sort((a, b) => a.t - b.t);
  function drawFlags() {
    const ks = keyEvents();
    $('flags').innerHTML = ks.map((e) => `<div class="flag ${e.kind}" style="left:${pct(e.t)}" title="${esc(fmtClock(e.t) + ' · ' + ex(e.text))}"></div>`).join('');
    $('chips').innerHTML = ks.map((e, i) => `<button class="kchip" data-i="${i}" title="${esc(ex(e.text))}"><i class="${e.kind}"></i><b>${esc(fmtClock(e.t))}</b>${esc(ex(e.short || e.text))}</button>`).join('');
    for (const b of $('chips').querySelectorAll('.kchip')) b.onclick = () => { const e = ks[+b.dataset.i]; api.seek(Math.max(0, e.t - 25)); flyToEvent(e); };
    const cs = $('chips');
    cs._lp = null; cs._over = null; cs._fr = null; cs._fl = null; cs.scrollLeft = 0;
  }
  {
    // a mouse wheel scrolls the chip row sideways; hovering pauses the auto-scroll
    const cs = $('chips');
    cs.addEventListener('wheel', (e) => { if (Math.abs(e.deltaY) > Math.abs(e.deltaX) && cs.scrollWidth > cs.clientWidth) { cs.scrollLeft += e.deltaY; e.preventDefault(); } }, { passive: false });
    cs.addEventListener('pointerenter', () => { cs._hover = true; });
    cs.addEventListener('pointerleave', () => { cs._hover = false; cs._lp = null; });
  }
  function flyToEvent(e) {
    if (!e.site) return;
    const c = api.siteCenter(e.site);
    if (c) api.focus(c[0], c[1], 170);
  }
  let drag = false;
  const seekX = (x) => { const r = tl.getBoundingClientRect(); api.seek((x - r.left) / r.width * WEEK); };
  tl.addEventListener('pointerdown', (e) => { drag = true; tl.setPointerCapture(e.pointerId); seekX(e.clientX); });
  tl.addEventListener('pointermove', (e) => {
    if (drag) seekX(e.clientX);
    else { const r = tl.getBoundingClientRect(); tl.title = 'Jump to ' + fmtClock((e.clientX - r.left) / r.width * WEEK); }
  });
  tl.addEventListener('pointerup', () => { drag = false; });
  tl.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight') { api.seek(ST.t + 60); e.preventDefault(); }
    if (e.key === 'ArrowLeft') { api.seek(ST.t - 60); e.preventDefault(); }
    if (e.key === 'Home') api.seek(0);
    if (e.key === 'End') api.seek(WEEK);
  });

  // ------------------------------------------------------------ shift strip
  const strip = $('strip');
  const shiftName = (s) => `${DAYS[Math.floor((s.a - 360) / DAY)] || 'Sun'} ${SHIFT_NAMES[s.k % 3]} (${String(Math.floor(((s.a % DAY) / 60))).padStart(2, '0')}:00–${String(Math.floor(((s.b % DAY) / 60))).padStart(2, '0')}:00)`;
  const shiftLev = (score) => (score >= 16 ? 'r' : score >= 7 ? 'a' : 'g');
  function drawStrip() {
    const L = L0();
    let h = `<div class="prev" style="width:${pct(360)}" title="Last week's Sunday night shift"></div>`;
    L.shifts.forEach((s, k) => {
      if (s.a >= WEEK) return;
      h += `<button class="cell" data-k="${k}" style="left:calc(${pct(s.a)} + 1px);width:calc(${pct(Math.min(WEEK, s.b) - s.a)} - 2px)" aria-label="${esc(shiftName(s))}"><i></i></button>`;
    });
    strip.innerHTML = h;
    for (const c of strip.querySelectorAll('.cell')) {
      c.onmouseenter = c.onfocus = () => showTip(c, +c.dataset.k);
      c.onmouseleave = c.onblur = () => { $('tip').hidden = true; };
      c.onclick = () => api.seek(L0().shifts[+c.dataset.k].a + 1);
    }
  }
  function showTip(el, k) {
    const L = L0(), s = L.shifts[k];
    const B = ST.scen === 'whatif' ? ST.logs.base.shifts[k] : null;
    const tip = $('tip');
    tip.innerHTML = s.a > ST.t ? `<b>${esc(shiftName(s))}</b><br>Not played yet.`
      : `<b>${esc(shiftName(s))}</b><br>${s.lostH.toFixed(1)} line hours lost${B ? ` (baseline ${B.lostH.toFixed(1)})` : ''}<br>${s.late} order${s.late === 1 ? '' : 's'} went late${B ? ` (baseline ${B.late})` : ''}<br>Red zones ${(s.redMin / 60).toFixed(1)} zone-hours · trucks waited ${s.waitH.toFixed(1)} h`;
    tip.hidden = false;
    const r = el.getBoundingClientRect();
    tip.style.left = Math.max(8, Math.min(innerWidth - 280, r.left - 40)) + 'px';
    tip.style.top = (r.top - tip.offsetHeight - 8) + 'px';
  }
  function updStrip(t) {
    const L = L0();
    let worst = null;
    for (const c of strip.querySelectorAll('.cell')) {
      const s = L.shifts[+c.dataset.k];
      const started = s.a <= t, cur = started && t < s.b;
      const score = started ? s.score * (cur ? (t - s.a) / 480 : 1) : 0;
      c.className = 'cell' + (started ? ' ' + shiftLev(score) : '') + (cur ? ' now' : '');
      c.firstChild.style.height = Math.min(100, score / 30 * 100) + '%';
      if (started && !cur && (!worst || s.score > worst.score)) worst = s;
    }
    const done = L.shifts.filter((s) => s.b <= t);
    const mean = done.length ? done.reduce((a, s) => a + s.lostH, 0) / done.length : 0;
    const txt = worst ? `Worst shift so far: <b>${esc(shiftName(worst).replace(/ \(.*/, ''))}</b> · ${worst.lostH.toFixed(0)} h lost vs ${mean.toFixed(0)} h average` : 'Shift by shift: line hours lost, late orders, red zones';
    const w = $('worst');
    if (w._t !== txt) { w._t = txt; w.innerHTML = txt; }
    // chips: past ones darken; the row scrolls so the latest past chip stays in view
    const cs = $('chips');
    const ks = keyEvents();
    let lastPast = -1;
    for (const b of cs.querySelectorAll('.kchip')) {
      const i = +b.dataset.i, e = ks[i];
      if (!e) continue;
      b.classList.toggle('past', e.t <= t);
      if (e.t <= t) lastPast = i;
    }
    // the worst-shift note gives way when the chips need the room (decided on the whole row, so it cannot flicker)
    const over = cs.scrollWidth > $('keyrow').clientWidth - 270;
    if (cs._over !== over) { cs._over = over; $('keyrow').classList.toggle('over', over); }
    const fade = cs.scrollWidth > cs.clientWidth + 2;
    const fr = fade && cs.scrollLeft + cs.clientWidth < cs.scrollWidth - 2, fl = fade && cs.scrollLeft > 2;
    if (cs._fr !== fr) { cs._fr = fr; cs.classList.toggle('fr', fr); }
    if (cs._fl !== fl) { cs._fl = fl; cs.classList.toggle('fl', fl); }
    if (fade && cs._lp !== lastPast && !cs._hover) {
      cs._lp = lastPast;
      const b = cs.querySelector(`.kchip[data-i="${Math.max(0, lastPast)}"]`);
      if (b) cs.scrollTo({ left: Math.max(0, b.offsetLeft - cs.offsetLeft - 4), behavior: 'smooth' });
    }
  }

  // ------------------------------------------------------------ planning files (2D, information)
  // stocks where the file ever says fine and the floor runs out: numbered once, the same number in 3D
  const marks = {};
  {
    const L = ST.logs.base;
    const nodeOrder = Object.keys(S.NODES);
    const keys = [];
    for (const [key, st] of Object.entries(L.stocks)) {
      if (!st.fileKey || !L.runway[key]) continue;
      if (L.files[st.fileKey].wos < S.WOS_RULES.red) continue;
      const rw = L.runway[key];
      for (let i = Math.floor(T(0, 6) / TICK); i < rw.length; i++) if (rw[i] < S.WOS_RULES.red) { keys.push(key); break; }
    }
    keys.sort((a, b) => nodeOrder.indexOf(a.split(':')[0]) - nodeOrder.indexOf(b.split(':')[0]) || a.localeCompare(b));
    keys.forEach((k, i) => { marks[k] = MARK[i] || String(i + 1); });
  }
  const fbody = $('fbody');
  const FILES = S.FILES || [];
  fbody.innerHTML = FILES.map((f, i) => `<div class="fcard${f.input ? ' input' : ''}" data-node="${esc(f.id)}" tabindex="-1"><div class="ft">${esc(f.title)}</div><div class="fr">${esc(f.role)}</div><div class="fs"></div>${f.fid ? '<div class="frows"></div>' : ''}</div>`
    + (i < FILES.length - 1 ? `<div class="fconn" data-c="${i}"><i></i></div>` : '')).join('')
    + '<div class="ffoot">Information stays here. When a plan or PO reaches a site, a blue ring pings on the board.</div>';
  const fileIdx = Object.fromEntries(FILES.map((f, i) => [f.id, i]));
  for (const c of fbody.querySelectorAll('.fcard')) c.onclick = (e) => { if (e.target.closest('.frow')) return; select({ type: 'plan', id: c.dataset.node }); };
  const cardEl = (id) => fbody.querySelector(`.fcard[data-node="${id}"]`);
  const connEls = [...fbody.querySelectorAll('.fconn')];
  let hoverKey = null;
  function updFiles(t) {
    const L = L0();
    const active = L.pulses.filter((p) => t >= p.t0 && t <= p.t1);
    const on = new Set();
    for (const p of active) { on.add(p.from); on.add(p.to); }
    for (const c of fbody.querySelectorAll('.fcard')) c.classList.toggle('on', on.has(c.dataset.node));
    connEls.forEach((c) => {
      const k = +c.dataset.c;
      // connector k sits between card k and card k+1: lit while a pulse crosses it
      const p = active.find((x) => fileIdx[x.from] != null && fileIdx[x.to] != null && Math.min(fileIdx[x.from], fileIdx[x.to]) <= k && k < Math.max(fileIdx[x.from], fileIdx[x.to]));
      c.classList.toggle('on', !!p);
      if (p) c.firstChild.style.top = Math.round(((t - p.t0) / (p.t1 - p.t0)) * 100) + '%';
    });
    // status line: the latest thing each file sent
    for (const f of FILES) {
      const last = L.pulses.filter((p) => p.from === f.id && p.t0 <= t && p.kind !== 'to').pop() || L.pulses.filter((p) => p.to === f.id && p.t0 <= t).pop();
      const txt = last ? `${fmtClock(last.t0)} · ${ex(last.label)}` : (f.idle || '');
      const cls = last ? (last.kind === 'event' ? 'hot' : last.kind === 'move' ? 'ok' : '') : '';
      const el = cardEl(f.id).querySelector('.fs');
      if (el._t !== txt + cls) { el._t = txt + cls; el.textContent = txt; el.className = 'fs ' + cls; }
    }
    // file vs floor rows on the MRP cards
    const ti = tickOf(L, t);
    for (const f of FILES.filter((x) => x.fid)) {
      const box = cardEl(f.id).querySelector('.frows');
      const rows = [];
      let agree = 0;
      for (const [key, st] of Object.entries(L.stocks)) {
        if (!st.fileKey || !st.fileKey.startsWith(f.fid + ':') || !L.runway[key]) continue;
        const file = L.files[st.fileKey], r = L.runway[key][ti];
        if (file.wos >= S.WOS_RULES.red && r < S.WOS_RULES.red) rows.push({ key, st, file, r }); else agree++;
      }
      rows.sort((a, b) => (marks[a.key] || 'z').localeCompare(marks[b.key] || 'z'));
      const sig = rows.map((x) => x.key + fmtWk(x.r)).join('|') + agree;
      if (box._sig === sig) continue;
      box._sig = sig;
      box.innerHTML = rows.map((x) => `<button class="frow gap" data-key="${x.key}"><span class="mk">${esc(marks[x.key] || '•')}</span><span class="nm">${esc(S.MATERIALS[x.st.material].name)} · ${esc(siteName(x.st.node))}</span><span class="ch"><span class="chip ${wosLev(x.file.wos)}">file ${x.file.wos.toFixed(1)} wk</span><span class="chip ${wosLev(x.r)}">floor ${fmtWk(x.r)}</span></span></button>`).join('')
        + `<div class="fagree">${rows.length ? `+ ${agree} items with no file-says-fine gap` : `No file-says-fine gap on its ${agree} items`}</div>`;
      for (const b of box.querySelectorAll('.frow')) {
        b.onmouseenter = b.onfocus = () => { hoverKey = b.dataset.key; };
        b.onmouseleave = b.onblur = () => { if (hoverKey === b.dataset.key) hoverKey = null; };
        b.onclick = () => { const st = L0().stocks[b.dataset.key]; const p = pileById[st.piles[0]]; if (p) api.focus((p.rect[0] + p.rect[2]) / 2, (p.rect[1] + p.rect[3]) / 2, 85); select({ type: 'stock', key: b.dataset.key, pile: st.piles[0] }); };
      }
    }
  }
  const pileById = {};
  for (const s of lay.sites) for (const p of s.piles) pileById[p.id] = p;
  const leader = $('leader');
  function updLeader() {
    // hovering a file row draws a dashed line from the row to its pile in 3D
    if (!hoverKey || ST.hidden) { if (leader._on) { leader.innerHTML = ''; leader._on = false; } return; }
    const row = fbody.querySelector(`.frow[data-key="${hoverKey}"]`);
    const st = L0().stocks[hoverKey];
    const p = st && pileById[st.piles[0]];
    if (!row || !p || files.classList.contains('collapsed')) { leader.innerHTML = ''; leader._on = false; return; }
    const rr = row.getBoundingClientRect();
    const v = api.project(new api.THREE.Vector3((p.rect[0] + p.rect[2]) / 2, 2.4, (p.rect[1] + p.rect[3]) / 2));
    const x2 = (v.x + 1) / 2 * innerWidth, y2 = (1 - v.y) / 2 * innerHeight;
    const x1 = rr.right + 2, y1 = rr.top + rr.height / 2, mx = (x1 + x2) / 2;
    leader.innerHTML = `<path d="M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}" fill="none" stroke="#2f6fe0" stroke-width="2" stroke-dasharray="5 4"/><circle cx="${x2}" cy="${y2}" r="6" fill="none" stroke="#2f6fe0" stroke-width="2"/>`;
    leader._on = true;
  }

  // ------------------------------------------------------------ what matters now (max 3)
  const focusList = $('focus-list');
  function updFocus(t) {
    const L = L0();
    const ti = tickOf(L, t);
    const items = [];
    for (const [zid, z] of Object.entries(L.zones)) {
      const st = z.st[ti];
      if (!st || !z.label[ti]) continue;
      const k = z.key ? z.key[ti] : null;
      items.push({ zid, st, site: z.def.site, label: (k && marks[k] ? marks[k] + ' ' : '') + z.label[ti], step: z.def.step });
    }
    items.sort((a, b) => b.st - a.st || ZONE_ORDER.indexOf(a.zid) - ZONE_ORDER.indexOf(b.zid));
    const top = items.slice(0, 3);
    const sig = top.map((x) => x.zid + x.st + x.label).join('|');
    if (focusList._sig === sig) return;
    focusList._sig = sig;
    if (!top.length) { focusList.innerHTML = '<div class="none">Nothing is waiting or late right now.</div>'; return; }
    focusList.innerHTML = top.map((x) => `<button class="fitem" data-z="${x.zid}"><span class="dt" style="background:${x.st === 2 ? '#d14432' : '#d99411'}"></span><span class="tx"><b>${esc(siteName(x.site))} · ${esc(x.step)}</b>${esc(x.label)}</span></button>`).join('');
    for (const b of focusList.querySelectorAll('.fitem')) b.onclick = () => {
      const r = L0().zones[b.dataset.z].def.rect;
      api.focus((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, 120);
      select({ type: 'zone', id: b.dataset.z });
    };
  }

  // ------------------------------------------------------------ overlays anchored in 3D
  const ov = $('ov');
  const items = [];
  const V = new api.THREE.Vector3();
  function mk(cls, html2, x, y, z, extra = {}) {
    const el = document.createElement('div');
    el.className = 'o ' + cls;
    el.innerHTML = html2;
    ov.appendChild(el);
    const it = { el, x, y, z, vis: true, kind: extra.kind, ...extra };
    items.push(it);
    return it;
  }
  const ROLE = { plant: 'own plant', comanufacturer: 'co-manufacturer', warehouse: 'warehouse' };
  for (const s of lay.sites) {
    const a = s.label || [(s.campus[0] + s.campus[2]) / 2, 6, (s.campus[1] + s.campus[3]) / 2];
    const major = !s.compact;
    const cls = 'lbl site' + (s.owner === 'client' ? ' rl' : '') + (major ? '' : ' minor');
    const sub = (S.SITE_FACTS && S.SITE_FACTS[s.id] && S.SITE_FACTS[s.id].tag) || s.role || ROLE[s.kind] || s.kind;
    mk(cls, `${esc(s.short || s.name)}<span class="sub">${esc(sub)}</span>`, a[0], a[1] + 2, a[2], { kind: 'site', major, site: s.id });
  }
  for (const s of lay.sites) for (const z of s.zones) {
    const bz = z.kind === 'stock' ? z.rect[3] - 2 : z.rect[1] + 2;
    const it = mk('badge g', `<span class="n">${esc(z.step)}</span><span class="t" hidden></span>`, (z.rect[0] + z.rect[2]) / 2, 7.5, bz, { kind: 'badge', zone: z.id });
    it.el.title = `${z.step} · ${z.label}`;
    it.el.onclick = () => select({ type: 'zone', id: z.id });
  }
  const tags = [];
  for (const key of Object.keys(marks)) {
    const st = ST.logs.base.stocks[key];
    const p = pileById[st.piles[0]];
    if (!p) continue;
    const it = mk('tag', '', (p.rect[0] + p.rect[2]) / 2, 3.1, (p.rect[1] + p.rect[3]) / 2, { kind: 'tag', key });
    it.el.onclick = () => select({ type: 'stock', key, pile: p.id });
    tags.push(it);
  }
  const callouts = [0, 1, 2, 3, 4, 5].map(() => mk('callout', '', 0, 0, 0, { kind: 'callout' }));
  function place(it, W, H) {
    V.set(it.x, it.y, it.z);
    const v = api.project(V);
    if (v.z > 1 || v.x < -1.15 || v.x > 1.15 || v.y < -1.15 || v.y > 1.15) { if (it.vis) { it.el.style.display = 'none'; it.vis = false; } return false; }
    const sx = (v.x + 1) / 2 * W, sy = (1 - v.y) / 2 * H;
    it.sx = sx; it.sy = sy;
    if (it.kind === 'badge') {
      if (it.nW == null) it.nW = it.el.firstChild.offsetWidth || 14;
      it.el.style.transform = `translate(${(sx - it.nW / 2).toFixed(1)}px, ${sy.toFixed(1)}px) translate(0, -50%)`;
    } else {
      it.el.style.transform = `translate(${sx.toFixed(1)}px, ${sy.toFixed(1)}px) translate(-50%, -100%)`;
    }
    if (!it.vis) { it.el.style.display = ''; it.vis = true; }
    return true;
  }
  const show = (it, on) => { if (!on && it.vis) { it.el.style.display = 'none'; it.vis = false; } return on; };
  function updOverlays(t) {
    const L = L0();
    const W = innerWidth, H = innerHeight;
    const d = api.camDist();
    const ph = phone();
    ov.classList.toggle('night', (ST.night || 0) > 0.55);
    const ti = tickOf(L, t);
    const placed = [];
    const carried = {};
    const badges = items.filter((x) => x.kind === 'badge').map((it) => {
      const z = L.zones[it.zone];
      return { it, st: z ? z.st[ti] : 0, lab: z ? z.label[ti] : null, key: z && z.key ? z.key[ti] : null, pri: ZONE_ORDER.indexOf(it.zone) };
    }).sort((a, b) => b.st - a.st || a.pri - b.pri);
    // pass 1: every number pill on its anchor
    const pills = [];
    for (const b of badges) {
      const it = b.it;
      const cls = 'o badge ' + lev(b.st);
      if (it.el.className !== cls) { it.el.className = cls; it.nW = null; it.side = null; }
      b.on = place(it, W, H);
      if (b.on) pills.push([it.sx - it.nW / 2 - 2, it.sy - 9, it.sx + it.nW / 2 + 2, it.sy + 9, it]);
    }
    // pass 2: labels by priority: right of the number, else left, below, above; dropped if no spot is free
    const ovl = (r, q) => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1];
    const names = [];     // site names (last frame's spot) are soft obstacles
    for (const it of items) if (it.kind === 'site' && it.vis && it.sx != null) {
      if (it.w == null || it._wsub !== it._sub) { it._wsub = it._sub; it.w = it.el.offsetWidth; it.h = it.el.offsetHeight; }
      names.push([it.sx - it.w / 2, it.sy - it.h, it.sx + it.w / 2, it.sy]);
    }
    const hit = (r, self, soft) => pills.some((q) => q[4] !== self && ovl(r, q)) || placed.some((q) => ovl(r, q)) || (soft && names.some((q) => ovl(r, q)));
    const F = ST.free || { x0: 0, x1: W, y0: 0, y1: H };
    const inside = (r) => r[0] > F.x0 && r[2] < F.x1 && r[1] > F.y0 && r[3] < F.y1;
    for (const b of badges) {
      if (!b.on) continue;
      const it = b.it;
      const tEl = it.el.lastChild;
      // a label about a numbered stock carries its mark, so the pile needs no separate tag
      const mk2 = b.key && marks[b.key] ? marks[b.key] + ' ' : '';
      let want = b.st && b.lab && (!ph || b.st === 2) ? mk2 + b.lab : '';      // phones label red only
      let side = 'r';
      if (want) {
        const capW = ph ? 150 : W <= 1320 ? 220 : 280;
        const raw = 14 + want.length * (ph ? 5.6 : 6.2);
        const tW = Math.min(capW, raw), hh = raw > capW && ph ? 18 : 12;     // phones wrap a long label to two lines
        const xl = it.sx - it.nW / 2, xr = it.sx + it.nW / 2;
        const opts = [
          ['r', [xr + 4, it.sy - hh, xr + 6 + tW + 2, it.sy + hh]],
          ['l', [xl - 6 - tW - 2, it.sy - hh, xl - 4, it.sy + hh]],
          ['d', [it.sx - tW / 2 - 2, it.sy + 11, it.sx + tW / 2 + 2, it.sy + 13 + 2 * hh]],
          ['u', [it.sx - tW / 2 - 2, it.sy - 13 - 2 * hh, it.sx + tW / 2 + 2, it.sy - 11]],
        ];
        const pick = opts.find(([, r]) => inside(r) && !hit(r, it, true)) || opts.find(([, r]) => inside(r) && !hit(r, it, false));
        if (pick) { side = pick[0]; placed.push(pick[1]); } else want = '';
      }
      if (it.side !== side) {
        it.side = side;
        it.el.classList.toggle('lft', side === 'l');
        it.el.classList.toggle('dn', side === 'd');
        it.el.classList.toggle('up', side === 'u');
      }
      it.el.style.transform = side === 'l' ? `translate(${(it.sx + it.nW / 2).toFixed(1)}px, ${it.sy.toFixed(1)}px) translate(-100%, -50%)`
        : side === 'd' ? `translate(${it.sx.toFixed(1)}px, ${(it.sy - 9).toFixed(1)}px) translate(-50%, 0)`
        : side === 'u' ? `translate(${it.sx.toFixed(1)}px, ${(it.sy + 9).toFixed(1)}px) translate(-50%, -100%)`
        : `translate(${(it.sx - it.nW / 2).toFixed(1)}px, ${it.sy.toFixed(1)}px) translate(0, -50%)`;
      if (want && mk2) carried[b.key] = true;
      if (tEl._t !== want) { tEl._t = want; tEl.textContent = want; tEl.hidden = !want; }
    }
    const tagged = [];     // file-vs-floor tags go first, so site names and callouts can step around them
    for (const it of tags) {
      const st = L.stocks[it.key];
      const f = L.files[st.fileKey];
      const r = L.runway[it.key] ? L.runway[it.key][ti] : 9;
      if (!show(it, f && f.wos >= S.WOS_RULES.red && r < S.WOS_RULES.red && !carried[it.key])) continue;
      const mini = d >= (ph ? 230 : 380);
      if (it._mini !== mini) { it._mini = mini; it.el.classList.toggle('mini', mini); }
      const sig = f.wos.toFixed(1) + '|' + fmtWk(r);
      if (it._sig !== sig) {
        it._sig = sig;
        it.el.innerHTML = `<span class="mk">${esc(marks[it.key])}</span><span><span class="q" style="background:${wosColor(f.wos)}"></span>File ${f.wos.toFixed(1)} wk</span><span><span class="q" style="background:${wosColor(r)}"></span>Floor ${fmtWk(r)}</span>`;
        it.el.title = `${S.MATERIALS[st.material].name} at ${siteName(st.node)}: the file says ${f.wos.toFixed(1)} weeks, the floor ${fmtWk(r)}`;
      }
      if (place(it, W, H)) tagged.push([it.sx - it.el.offsetWidth / 2, it.sy - it.el.offsetHeight, it.sx + it.el.offsetWidth / 2, it.sy]);
    }
    const named = [];
    for (const it of items) {
      if (it.kind !== 'site') continue;
      if (show(it, it.major || !ph || d < 380)) {          // desktop: every supplier and customer keeps its name
        if (!place(it, W, H)) continue;
        const subOn = it.major ? d < 1100 : d < 560;
        if (it._sub !== subOn) { it._sub = subOn; const sb = it.el.querySelector('.sub'); if (sb) sb.style.display = subOn ? '' : 'none'; }
        // problem labels keep their spot: a site name steps above or below them and other names
        if (it.w != null) {
          const r = (dy) => [it.sx - it.w / 2, it.sy - it.h + dy, it.sx + it.w / 2, it.sy + dy];
          const busy = (q) => placed.some((p) => ovl(q, p)) || pills.some((p) => ovl(q, p)) || named.some((p) => ovl(q, p)) || tagged.some((p) => ovl(q, p));
          const dy = busy(r(0)) ? [-it.h - 2, it.h + 2, -2 * it.h - 4, 2 * it.h + 4].find((y) => !busy(r(y))) : 0;
          if (dy == null && !it.major) { show(it, false); continue; }     // the problem label wins; the name returns when it goes
          if (dy) it.el.style.transform += ` translate(0, ${dy}px)`;
          named.push(r(dy || 0));
        }
      }
    }
    // callouts: the trucks the story is about (the model marks them)
    let c = 0;
    for (const tr of L.trucks) {
      if (c >= callouts.length) break;
      if (!tr.callout || !tr.callout.text || !tr._pos) continue;
      const it = callouts[c++];
      it.x = tr._pos[0]; it.y = 7; it.z = tr._pos[1];
      const cls = 'o callout ' + (tr.callout.kind || '');
      if (it._t !== tr.callout.text || it.el.className !== cls) { it._t = tr.callout.text; it.el.textContent = ex(tr.callout.text); it.el.className = cls; it.w = null; }
      show(it, true);
      if (!place(it, W, H)) continue;
      // a callout steps up past site names and other callouts, and is dropped if it can't (like badge labels)
      if (it.w == null) { it.w = it.el.offsetWidth; it.h = it.el.offsetHeight; }
      let dy = 0;
      const r = () => [it.sx - it.w / 2, it.sy - it.h + dy, it.sx + it.w / 2, it.sy + dy];
      const free = () => !names.some((q) => ovl(r(), q)) && !named.some((q) => ovl(r(), q)) && !tagged.some((q) => ovl(r(), q));
      for (let k = 0; k < 2 && !free(); k++) dy -= it.h + 2;
      if (!free()) { show(it, false); continue; }
      if (dy) it.el.style.transform += ` translate(0, ${dy}px)`;
      named.push(r());
    }
    for (; c < callouts.length; c++) show(callouts[c], false);
  }

  // ------------------------------------------------------------ HUD + tiles
  function updHud(t) {
    const L = L0();
    const d = Math.floor(t / DAY), m = Math.floor(t - d * DAY);
    const clk = $('clk');
    clk.firstChild.textContent = DAYS[Math.min(6, d)];
    clk.lastChild.textContent = `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
    $('shift').textContent = t >= WEEK ? 'week done' : SHIFT_NAMES[shiftOf(t).k] + ' shift';
    let last = null;
    for (const e of L.events) if (e.t <= t && e.t > t - 480 && (!last || e.t >= last.t)) last = e;
    const tk = $('ticker');
    const txt = last ? `<b>${esc(fmtClock(last.t))}</b>${esc(ex(last.text))}` : '';
    if (tk._t !== txt) { tk._t = txt; tk.innerHTML = txt; tk.className = last ? last.kind : ''; }
    const k = (key) => api.kAt(L, key, t);
    const B = ST.scen === 'whatif' ? ST.logs.base : null;
    const kb = (key) => (B ? api.kAt(B, key, t) : null);
    const due = k('due'), shp = k('shipped');
    // a zero at the start of the week says why
    const first = Math.min(...L.orders.map((o) => o.due)), early = t < first;
    setTile('t-cases', fmtN(shp), `/ ${fmtN(due)}`, B ? `baseline ${fmtN(kb('shipped'))}` : (due ? `${(Math.min(1, shp / Math.max(1, due)) * 100).toFixed(0)}% of cases due so far` : `first pickup ${fmtClock(first)}`), Math.min(1, due ? shp / due : 0), B);
    const late = k('late');
    const dueN = L.orders.filter((o) => o.due <= t && o.known <= t).length;
    setTile('t-late', String(late), `of ${dueN}`, B ? `baseline ${kb('late')}` : (late ? lateWhy(L, t) : dueN ? 'none late so far' : `none due before ${fmtClock(first)}`), null, B, late > 0 ? 'bad' : '');
    const lost = k('lost');
    const top = topLost(L, t);
    setTile('t-lost', lost.toFixed(1), 'h', B ? `baseline ${kb('lost').toFixed(1)} h` : (top ? `${top[0]} ${top[1].toFixed(0)} h, ${top[2]}` : early ? `week began ${fmtClock(LINE_START)}` : 'all lines running'), null, B, lost > 40 ? 'warn' : '');
    const so = k('stockouts');
    const outNow = so ? Object.values(L.stocks).filter((st) => st.use > 0 && sampleHist(st.hist, t) <= Math.max(1e-6, st.use * 0.02)).map((st) => `${S.MATERIALS[st.material].name.toLowerCase()} at ${siteName(st.node)}`) : [];
    setTile('t-out', String(so), so === 1 ? 'material' : 'materials', B ? `baseline ${kb('stockouts')}` : (so ? outNow.join(', ') : 'every line has its materials'), null, B, so ? 'bad' : '');
  }
  function lateWhy(L, t) {
    const lt = L.orders.filter((o) => o.late && o.due + S.ON_TIME_GRACE_MIN <= t && o.known <= t);
    const ids = lt.sort((a, b) => a.due - b.due).map((o) => o.id);
    return ids.length <= 3 ? ids.join(', ') : `${ids.slice(0, 2).join(', ')} +${ids.length - 2} more`;
  }
  function topLost(L, t) {
    const by = {};
    for (const [a, b, m, lid, why] of L.lostEv) {
      if (t <= a) continue;
      by[lid] = by[lid] || [0, why];
      by[lid][0] += (t >= b ? m : m * (t - a) / Math.max(1, b - a)) / 60;
      if (why !== 'breakdown') by[lid][1] = why;
    }
    let best = null;
    for (const [lid, [h, why]] of Object.entries(by)) if (!best || h > best[1]) best = [`${siteName(S.LINES[lid].node)} ${S.lineShort(lid).toLowerCase()}`, h, why === 'breakdown' ? 'breakdowns' : 'no ' + (S.MATERIALS[why] ? S.MATERIALS[why].name.toLowerCase() : why)];
    return best;
  }
  function setTile(id, v, small, sub, frac, B, cls = '') {
    const el = $(id);
    const key = v + small + sub + cls + frac;
    if (el._k === key) return;
    el._k = key;
    el.querySelector('.v').innerHTML = `${esc(v)}<small>${esc(small)}</small>`;
    const s = el.querySelector('.s');
    s.textContent = sub;
    s.classList.toggle('cmp', !!B);
    el.classList.toggle('bad', cls === 'bad'); el.classList.toggle('warn', cls === 'warn');
    const bar = el.querySelector('.bar i');
    if (bar && frac != null) bar.style.width = (frac * 100).toFixed(1) + '%';
  }

  // ------------------------------------------------------------ cards (replace "what matters now" while open)
  const card = $('card'), focus = $('focus');
  let cardT = 0;
  function select(sel) {
    ST.sel = sel;
    if (sel) closeResult();
    if (!sel) { card.hidden = true; focus.hidden = false; return; }
    closePop();
    if (phone()) files.classList.add('collapsed');
    renderCard();
    card.hidden = false;
    focus.hidden = !phone();
  }
  function renderCard() {
    const sel = ST.sel;
    if (!sel) return;
    let h = '';
    try { h = CARD[sel.type] ? CARD[sel.type](sel, ST.t) : ''; } catch (e) { console.error(e); h = '<p>Could not describe this item.</p>'; }
    if (!h) { card.hidden = true; focus.hidden = false; return; }
    card.innerHTML = `<button class="btn icon x" aria-label="Close" id="card-x">×</button>${h}`;
    $('card-x').onclick = () => select(null);
  }
  const factList = (fs) => `<ul class="facts">${(fs || []).map(([k, x]) => `<li>${src(k)}${esc(ex(x))}</li>`).join('')}</ul>`;
  const CARD = {
    truck(sel, t) {
      const L = L0();
      const tr = L.trucks.find((x) => x.id === sel.id);
      if (!tr) return '';
      let now = 'Not on the board right now';
      for (const s of tr.status) if (s[0] <= t) now = s[1];
      if (t < tr.ts) now = 'Not dispatched yet';
      if (t > tr.te) now = 'Gone';
      const kind = { inbound: 'Inbound truck', transfer: 'Transfer truck', shuttle: 'Shuttle (transfer order)', pickup: 'Customer pickup' }[tr.kind] || 'Truck';
      const fromS = tr.laneFrom ? (S.SUPPLIERS[tr.laneFrom] ? S.SUPPLIERS[tr.laneFrom].name : siteName(tr.from)) : siteName(tr.from);
      let extra = '';
      if (tr.order) {
        const o = L.orders.find((x) => x.id === tr.order);
        if (o) extra += `<h4>Order ${esc(o.id)}</h4><dl class="kv"><dt>Due</dt><dd>${esc(fmtClock(o.due))}${o.event ? ' · confirmed ' + esc(fmtClock(o.known)) : ''}</dd><dt>Lines</dt><dd>${esc(Object.entries(o.lines).map(([s, q]) => fmtN(q) + ' ' + S.SKUS[s].short).join(', '))}</dd><dt>Outcome</dt><dd>${o.shipT != null && o.shipT <= t ? (o.late ? pill('r', o.status === 'short' ? 'left short' : 'late') : pill('g', 'on time')) : 'still open'}</dd></dl>`;
      }
      return `<div class="eyebrow">${esc(kind)}</div><h3>${esc(tr.title)}</h3><div class="now">${esc(now)}</div>
        <dl class="kv"><dt>Route</dt><dd>${esc(fromS)} → ${esc(siteName(tr.to))}</dd><dt>Lane</dt><dd><span class="lane ${tr.solid ? '' : 'd'}"></span>${tr.solid ? 'confirmed by the materials' : 'not confirmed'}</dd>
        <dt>Cargo</dt><dd>${esc(tr.cargoText || 'empty')}</dd>${tr.hours ? `<dt>Transit</dt><dd>${tr.hours.toFixed(0)} h door to door ${src('A')}</dd>` : ''}
        ${tr.departed != null ? `<dt>Left</dt><dd>${esc(fmtClock(tr.departed))}</dd>` : ''}${tr.arrived != null ? `<dt>Arrives</dt><dd>${esc(fmtClock(tr.arrived))}</dd>` : ''}</dl>
        <ul class="facts" style="margin-top:8px">${tr.laneNote ? `<li>${src(tr.laneSrc || 'A')}${esc(tr.laneNote)}</li>` : ''}<li>${src('A')}Assumed here: ${esc((tr.assumed || []).join(', '))}.</li></ul>${extra}`;
    },
    lift(sel, t) {
      const lf = L0().lifts.find((x) => x.id === sel.id);
      if (!lf) return '';
      const s = lf.segs[lf._i];
      const doing = s && t <= s.t1 ? (s.desc ? cap(s.desc) : 'moving') : 'Waiting for the next task';
      return `<div class="eyebrow">Forklift · ${esc(siteName(lf.node))}</div><h3>${esc(lf.id)}</h3><div class="now">${esc(doing)}</div>
        <dl class="kv"><dt>Pallet moves</dt><dd>${fmtN(lf.tasks.filter((x) => x[1] <= t).length)} so far this week</dd></dl>
        <ul class="facts" style="margin-top:8px"><li>${src('A')}Unloads trucks, feeds lines from the stock piles, takes finished pallets to staging and loads trucks; works the site's shifts.</li></ul>`;
    },
    person(sel, t) {
      const p = ST.people.people.find((x) => x.id === sel.id);
      if (!p) return '';
      const o = {};
      const on = personAt(p, t, o);
      const st = !on ? 'Off shift' : o.state === 'walk' ? (t < p.t0 ? 'Walking in from the parking lot' : 'Walking out after the shift') : 'At the station';
      return `<div class="eyebrow">${esc(p.role)} · ${esc(siteName(p.site))}</div><h3>${esc(p.stationName)}</h3><div class="now">${esc(st)}</div>
        <dl class="kv"><dt>Shift</dt><dd>${esc(fmtClock(p.t0))} – ${esc(fmtClock(p.t1))}</dd></dl>
        <ul class="facts" style="margin-top:8px"><li>${src('A')}Crew sizes and shift times are assumed. Crews walk in 15 minutes before the shift.</li></ul>`;
    },
    stock(sel, t) {
      const L = L0();
      const st = L.stocks[sel.key];
      if (!st) return '';
      const m = S.MATERIALS[st.material];
      const v = sampleHist(st.hist, t);
      const r = L.runway[sel.key] ? L.runway[sel.key][tickOf(L, t)] : null;
      const f = st.fileKey ? L.files[st.fileKey] : null;
      const z = zoneOf(st.site, 'stock');
      let fileHtml = '';
      if (f) {
        fileHtml = `<div class="cmp2"><div><div class="k">File · weeks of supply</div><div class="v" style="color:${wosColor(f.wos)}">${f.wos >= S.WOS_RULES.cap ? S.WOS_RULES.cap : f.wos.toFixed(1)} wk</div><div class="num">${esc(f.file)} · RE-ORDER ${f.reorder ? 'on' : 'off'}</div></div>
          <div><div class="k">Floor · this site</div><div class="v" style="color:${wosColor(r ?? 0)}">${r != null ? fmtWk(r) : '–'}</div><div class="num">${fmtQ(v, m.unit)} on hand</div></div></div>
          <h4>How the file gets to ${f.wos.toFixed(1)} weeks · quantities ${src('A')}</h4>
          <dl class="kv">${f.rows.map(([w, q]) => `<dt>${esc(w)}</dt><dd class="num">${fmtQ(q, m.unit)}</dd>`).join('')}
          <dt>+ POs in the file</dt><dd class="num">${fmtQ(f.wk1, m.unit)}${f.pos.some((p) => p.pastDue) ? ' incl. re-dated' : ''}</dd><dt>− demand (week)</dt><dd class="num">${fmtQ(f.demand, m.unit)}</dd></dl>
          <ul class="facts" style="margin-top:6px"><li>${src('W')}The file pools its sites after dropping location, counts held and supplier-held rows, and re-dates open lines into this week; the floor counts only what this site can use. RE-ORDER stays off while any receipt is due in the file (lead time ${f.lt} wk).</li>
          ${f.pos.filter((p) => p.pastDue || p.stale).map((p) => `<li>${pill('a', ex(p.po))} ${p.stale ? 'open since ' + esc(p.dueWas) + ', still counted' + (p.note ? ' (' + esc(p.note) + ')' : '') : 'past due, counted as this week'}</li>`).join('')}</ul>`;
      } else if (m.metric === 'hours') {
        const use = st.use / (5 * 24);
        fileHtml = `<ul class="facts"><li>${src('A')}Delivered daily, so the floor uses hours of cover: ${use ? (v / use).toFixed(0) + ' h now' : '–'}; it flags only when a scheduled truck is overdue.</li></ul>`;
      } else fileHtml = `<ul class="facts"><li>${src('A')}Not netted in the planning files shown here.</li></ul>`;
      const rec = (st.receipts || []).map(([tt, q, po]) => `<li>${tt <= t ? pill('g', 'in') : pill('i', 'due')} ${esc(fmtClock(tt))} · ${po ? esc(ex(po)) + ' · ' : ''}${fmtQ(q, m.unit)}</li>`).join('');
      const n = Math.ceil(Math.max(0, v) / m.perPallet - 1e-9);
      return `<div class="eyebrow">Stock pile · ${z ? esc(z.step) + ' ' : ''}${esc(siteName(st.node))}${marks[sel.key] ? ' · ' + marks[sel.key] : ''}</div><h3>${esc(m.name)}</h3>
        <div class="now ${r != null ? wosLev(r) : ''}">${fmtQ(v, m.unit)} · ${n} pallet${n === 1 ? '' : 's'} on the floor</div>
        ${fileHtml}${rec ? `<h4>Trucks this week</h4><ul class="facts">${rec}</ul>` : ''}
        <ul class="facts" style="margin-top:8px"><li>${src('A')}Plan use ${fmtQ(st.use, m.unit)} a week; ${fmtQ(m.perPallet, m.unit)} per pallet; Monday floor stock and truck sizes are assumed.</li></ul>`;
    },
    pile(sel, t) {
      const p = pileById[sel.pile];
      const pc = L0().piles[sel.pile];
      const n = pc ? Math.round(sampleHist(pc.hist, t)) : 0;
      const site = lay.sites.find((s) => s.piles.includes(p));
      return `<div class="eyebrow">Pallets · ${esc(site ? site.short : '')}</div><h3>${esc(p ? cap(p.label) : sel.pile)}</h3><div class="now">${n} pallet${n === 1 ? '' : 's'} here now</div>
        <ul class="facts"><li>${src('A')}Finished pallets wait here for the next truck: plants dispatch at the daily cutoffs or when ${S.DISPATCH.fullTruck} pallets wait; warehouses stage orders ${S.PICK_LEAD_H} h before the pickup.</li></ul>`;
    },
    rack(sel, t) {
      const R = L0().racks[sel.site];
      const rows = Object.entries(R.skuHist).map(([sku, h]) => [sku, sampleHist(h, t)]).filter(([, q]) => q > 0.5).sort((a, b) => b[1] - a[1]);
      return `<div class="eyebrow">Racks · ${esc(siteName(sel.site))}</div><h3>Finished cases on hand</h3><div class="now">${fmtN(sampleHist(R.hist, t))} pallets in the racks</div>
        <dl class="kv">${rows.map(([s, q]) => `<dt>${esc(S.SKUS[s].short)}</dt><dd class="num">${fmtN(q)} cases</dd>`).join('')}</dl>
        <ul class="facts" style="margin-top:8px"><li>${src('A')}Monday stock and pallet sizes are assumed.</li></ul>`;
    },
    line(sel, t) {
      const line = L0().lines[sel.id];
      if (!line) return '';
      const [st, det, since] = api.lineStateAt(line, t);
      const run = api.runAt(line, t);
      const made = Math.round(sampleHist(line.prod, t));
      let lost = 0;
      for (const [a, b, why, m] of line.lostLog) if (t > a) lost += t >= b ? m : m * (t - a) / Math.max(1, b - a);
      const cls = st === 'starved' || st === 'down' ? 'r' : st === 'changeover' ? 'a' : st === 'run' ? 'g' : '';
      const z = zoneOf(line.site, 'work');
      const facts = [...((S.LINE_FACTS && S.LINE_FACTS[sel.id]) || []), ['A', `Rate ${run ? S.LINES[sel.id].rates[run[1]] : '–'} cases an hour at standard, about ${Math.round((1 - S.OEE.mean) * 100)}% speed losses, a breakdown every ~${S.BREAKDOWN.mtbfH} running hours.`]];
      return `<div class="eyebrow">${esc(siteName(line.site))}${z ? ' · ' + esc(z.step) : ''}</div><h3>${esc(line.label)}</h3>
        <div class="now ${cls}">${esc(cap(st))}${det ? ': ' + esc(det) : ''}${since != null && (st === 'starved' || st === 'down') ? ` · ${fmtDur(t - since)}` : ''}</div>
        <dl class="kv"><dt>Running now</dt><dd>${run ? esc(S.SKUS[run[1]].name) : '–'}</dd><dt>Made this week</dt><dd class="num">${fmtN(made)} cases</dd><dt>Hours lost</dt><dd class="num">${(lost / 60).toFixed(1)} h</dd></dl>
        <div style="margin-top:8px">${factList(facts)}</div>`;
    },
    zone(sel, t) {
      const L = L0();
      const z = L.zones[sel.id];
      if (!z) return '';
      const ti = tickOf(L, t);
      const st = z.st[ti];
      const help = ZONE_HELP[z.def.kind] || ZONE_HELP.work;
      let red = 0, amb = 0;
      for (let i = 0; i <= ti; i++) { if (z.st[i] === 2) red += TICK; else if (z.st[i] === 1) amb += TICK; }
      return `<div class="eyebrow">Stress point ${esc(z.def.step)} · ${esc(siteName(z.def.site))}</div><h3>${esc(z.def.label)}</h3>
        <div class="now ${lev(st)}">${st ? esc(z.label[ti] || '') : 'No problem right now'}</div>
        <dl class="kv"><dt>Red so far</dt><dd class="num">${fmtDur(red)}</dd><dt>Amber so far</dt><dd class="num">${fmtDur(amb)}</dd></dl>
        <ul class="facts" style="margin-top:8px"><li>${src(help[0])}${esc(help[1])}</li></ul>`;
    },
    site(sel, t) {
      const L = L0();
      const s = siteById[sel.id];
      if (!s) return '';
      const F = (S.SITE_FACTS && S.SITE_FACTS[s.id]) || { role: s.kind, facts: [] };
      const ti = tickOf(L, t);
      const zs = s.zones.map((z) => `${pill(lev(L.zones[z.id].st[ti]), z.step)} ${esc(z.label)}`).join('<br>');
      return `<div class="eyebrow">${esc(F.role)}</div><h3>${esc(s.name)}</h3>${zs ? `<div class="now">${zs}</div>` : ''}
        ${factList(F.facts)}<ul class="facts" style="margin-top:6px"><li>The lanes that touch this site stand out on the board while it is selected.</li></ul>`;
    },
    plan(sel) {
      const f = FILES.find((x) => x.id === sel.id);
      if (!f) return '';
      return `<div class="eyebrow">${esc(S.STEPS[1] || 'Plan')} · a planning file</div><h3>${esc(f.title)}</h3><div class="now">${esc(f.role)}</div>
        ${factList(f.facts)}<ul class="facts" style="margin-top:6px"><li>Blue rings on the board show where its plans and POs land.</li></ul>`;
    },
    truckstop() {
      return `<div class="eyebrow">Highway layby</div><h3>Drivers' rest</h3><ul class="facts"><li>${src('A')}Solo drivers on ${S.REST_OVER_H}-${S.TEAM_OVER_H} h lanes take one ${S.REST_H} h rest on the shoulder (hours of service); longer lanes run with team drivers.</li></ul>`;
    },
  };

  // ------------------------------------------------------------ popovers: what-if, legend, assumptions
  const pop = $('pop');
  let popKind = null;
  function closePop() { pop.hidden = true; popKind = null; }
  function togglePop(kind) {
    if (popKind === kind) { closePop(); return; }
    popKind = kind;
    closeResult();          // the result card would cover a popover (on phones both are bottom sheets)
    pop.innerHTML = `<button class="btn icon x" aria-label="Close" id="pop-x">×</button>` + POP[kind]();
    pop.hidden = false;
    if (phone()) { files.classList.add('collapsed'); select(null); }
    $('pop-x').onclick = closePop;
    if (kind === 'whatif') {
      const again = () => { popKind = null; togglePop('whatif'); };
      $('wi-toggle').onclick = () => { api.scenario(ST.scen === 'whatif' ? 'base' : 'whatif'); again(); };     // calls scenarioChanged()
      for (const b of pop.querySelectorAll('[data-move]')) b.onclick = () => { api.scenario('whatif', b.dataset.move); again(); };
    }
    if (kind === 'legend') {
      const cb = $('lg-lanes');
      cb.checked = !!ST.showLanes;
      cb.onchange = () => api.showLanes(cb.checked);
    }
  }
  const W8 = (S.WHAT_IF && S.WHAT_IF.watch) || {};
  const endVals = (L) => {
    const lateOrders = L.orders.filter((o) => o.late);
    const shortSkus = {};
    for (const o of lateOrders) for (const sku of Object.keys(o.shortBy || {})) shortSkus[sku] = (shortSkus[sku] || 0) + 1;
    return { late: lateOrders.length, lost: L.k.lost[L.nT - 1], line: W8.line ? L.lostByLine[W8.line] : null,
      ev: W8.event ? L.orders.filter((o) => o.event === W8.event && !o.late).length : null, evN: W8.event ? L.orders.filter((o) => o.event === W8.event).length : 0, shortSkus };
  };
  // the Monday moves a planner would weigh: each one is simulated on top of the same week and
  // compared here; only the chosen one replays
  const MOVES = movesOf(S);
  const curMove = () => MOVES.find((m) => m.id === ST.moveId) || S.WHAT_IF;
  const usd = (x) => (x == null ? '' : ` · about $${fmtN(x)}`);
  function movesHtml(b) {
    const cur = curMove();
    const rows = MOVES.map((mv) => {
      const L = ST.moveLogs && ST.moveLogs[mv.id], v = L ? endVals(L) : null, on = mv === cur;
      return `<tr class="${on ? 'on' : ''}"><td>${esc(ex(mv.title))}<div class="num">${esc(mv.cost || '')}${usd(mv.costUsd)}</div></td><td>${v ? `${v.late} late · ${v.lost.toFixed(0)} line h lost` : '…'}</td>
        <td>${on && ST.scen === 'whatif' ? 'replaying' : `<button class="btn small" data-move="${esc(mv.id)}">Replay</button>`}</td></tr>`;
    }).join('');
    const others = ((S.WHAT_IF && S.WHAT_IF.considered) || []).map((c) => `<tr><td>${esc(ex(c.title))}<div class="num">${esc(c.cost || '')}${usd(c.costUsd)}</div></td><td colspan="2">${esc(ex(c.why))}</td></tr>`).join('');
    return `<h4>Monday moves compared · costs ${src('A')}</h4><table class="tbl"><tr><th>Move</th><th>End of week</th><th></th></tr>
      <tr><td>No move (baseline)</td><td>${b.late} late · ${b.lost.toFixed(0)} line h lost</td><td></td></tr>${rows}${others}</table>
      <p style="margin-top:6px">Each simulated move is the only change to the same week; one move at a time.</p>`;
  }
  const POP = {
    whatif() {
      const Wf = curMove();
      const b = endVals(ST.logs.base), w = ST.logs.whatif ? endVals(ST.logs.whatif) : null;
      const on = ST.scen === 'whatif';
      const side = (x, cls) => `<div><div class="k">${cls === 'b' ? 'Baseline' : 'With the move'}</div><div class="v"${cls === 'w' ? ' style="color:var(--good)"' : ''}>${x.late} late</div><div class="num">${x.lost.toFixed(0)} line h lost${x.line != null ? ` · ${esc(S.lineShort(W8.line).toLowerCase())} ${x.line.toFixed(0)} h` : ''}</div>${x.ev != null ? `<div class="num">${x.ev} of ${x.evN} ${esc(W8.eventLabel || 'event orders on time')}</div>` : ''}</div>`;
      const still = w && Object.keys(w.shortSkus).length ? `<p>Still late with the move: ${w.late} order${w.late === 1 ? '' : 's'}, short on ${esc(Object.keys(w.shortSkus).map((s) => S.SKUS[s].short).join(', '))}.${Wf.next ? ' ' + esc(ex(Wf.next)) : ''}</p>` : (w && Wf.next ? `<p>${esc(ex(Wf.next))}</p>` : '');
      return `<div class="eyebrow">What-if · one planner move</div><h3>${esc(ex(Wf.title))}</h3>
        <p>${esc(ex(Wf.move))}</p><p>${esc(ex(Wf.why))}</p><p>${src('A')}${esc(ex(Wf.lock))} ${esc(ex(Wf.cost))}</p>
        ${w ? `<h4>Same week, end of Sunday</h4><div class="cmp2">${side(b, 'b')}${side(w, 'w')}</div>${still}${movesHtml(b)}` : '<p>Running the what-if…</p>'}
        <button class="btn ${on ? '' : 'primary'}" id="wi-toggle" style="margin-top:4px">${on ? 'Back to the baseline week' : 'Replay the week with this move'}</button>`;
    },
    legend() {
      return `<h3>How to read the replay</h3>
        <h4>Information and goods</h4>
        <div class="legend-row"><span class="sw" style="background:var(--info-bg);border:1px solid var(--info-edge)"></span>The planning files sit on the left in 2D: information, not goods. A lit card is running.</div>
        <div class="legend-row"><span class="dot" style="background:#3b82f6"></span>A blue ring on a site: a plan or a PO just reached it</div>
        <div class="legend-row"><span class="lane"></span>Lane the materials confirm (always shown, thin) <span class="lane d" style="margin-left:10px"></span>lane they don't</div>
        <label class="toggle"><input type="checkbox" id="lg-lanes"> Show every lane, including the ones the materials don't confirm</label>
        <h4>Stress points, numbered by the process map</h4>
        <div class="legend-row"><span class="badge g"><span class="n">2.1</span></span>Green is a quiet dot; amber and red show the number and a short label.</div>
        <div class="legend-row">Stock zones turn red when a stock's floor runway falls under ${S.WOS_RULES.red} weeks, the files' own red line. Cover under a week shows in hours, a week or more in weeks, everywhere. Work areas use how long a line has been stopped.</div>
        <div class="legend-row"><span class="tag" style="position:static;outline-width:1.5px"><span class="mk">①</span><span><span class="q" style="background:#2f9e62"></span>File 6.0 wk</span><span><span class="q" style="background:#d14432"></span>Floor out</span></span>A pile where the file says fine and the floor runs out. The number leads its badge label and its row in the planning files; hover the row to see the line to the pile.</div>
        <h4>On the board</h4>
        <div class="legend-row"><span class="sw" style="background:var(--brand)"></span>${esc((S.CLIENT && S.CLIENT.short) || 'The client')}'s own sites; partners, suppliers and customers are neutral</div>
        <div class="legend-row"><span class="sw" style="background:#f4f4f1;border:1px solid var(--edge)"></span>Trucks: white inbound, warm grey transfers, green-grey shuttles, blue-grey customer pickups</div>
        <div class="legend-row"><span class="dot" style="background:#2ed86b"></span><span class="dot" style="background:#ffb31a"></span><span class="dot" style="background:#ff2e26"></span>Stack light on each line: running, changeover, stopped</div>
        <h4>Controls</h4>
        <p>Drag to pan, scroll or pinch to zoom, right-drag or two fingers to rotate. Tap anything to inspect it. Space plays or pauses, 1-3 set the speed, arrows step an hour, H hides the panels.</p>`;
    },
    assume() {
      const notes = (S.CLIENT && S.CLIENT.sourceNotes) || {};
      return `<h3>What comes from where</h3><p>Grouped by the process map's steps. ${['C', 'W', 'A'].map((k) => `${src(k)} ${esc(notes[k] || '')}`).join(' · ')}</p>
        ${S.ASSUMPTIONS.map((g) => `<h4>${esc(g.step)}</h4>${factList(g.items)}`).join('')}
        <h4>How the week is played</h4><ul class="facts"><li>${src('A')}A discrete-event simulation: each process draws from its own repeatable random stream, so the week plays the same way every time and a Monday move changes only what the move changes. The week runs in about ${Math.round(ST.simMs || 300)} ms; the 3D world replays its log.</li></ul>`;
    },
  };
  $('b-whatif').onclick = () => togglePop('whatif');
  $('b-legend').onclick = () => togglePop('legend');
  $('b-assume').onclick = () => togglePop('assume');
  function afterScenario() {
    const on = ST.scen === 'whatif';
    $('b-whatif').classList.toggle('on', on);
    $('b-whatif').textContent = on ? 'What-if on' : 'What-if…';
    const chip = $('scenchip');
    chip.textContent = on ? 'What-if: ' + ((S.WHAT_IF && curMove().chip) || 'Monday move') : 'Baseline';
    chip.classList.toggle('on', on);
    drawStrip(); drawFlags(); setPlayIcon(); hideToast();
    if (ST.resOpen) closeResult();
    for (const el of fbody.querySelectorAll('.frows, .fs')) { el._sig = null; el._t = null; }
    focusList._sig = null;
    if (ST.sel) renderCard();
  }

  // ------------------------------------------------------------ the result card: the week's punchline, from the run's own numbers
  const resEl = $('result');
  const R = { stock: ((S.EXPECT && S.EXPECT.tags) || [])[0], line: W8.line, at: T(0, 8), move: S.WHAT_IF && S.WHAT_IF.title, ...(S.RESULT || {}) };
  const lineName = (lid) => (S.LINES[lid] ? `${siteName(S.LINES[lid].node)} ${S.lineShort(lid).toLowerCase()}` : lid);
  const shortOf = (o) => Object.entries(o.shortBy || {}).map(([k, q]) => `${fmtN(q)} × ${S.SKUS[k] ? S.SKUS[k].short : k}`).join(', ');
  function lateTable(L) {
    const lt = L.orders.filter((o) => o.late).sort((a, b) => a.due - b.due);
    if (!lt.length) return '<p>Every order shipped on time.</p>';
    return `<table class="tbl"><tr><th>Order</th><th>Customer</th><th>Due</th><th>Short of</th></tr>${lt.map((o) => `<tr><td>${esc(o.id)}</td><td>${esc(siteName(o.customer))}</td><td class="num">${esc(fmtClock(o.due))}</td><td>${o.shortBy && Object.keys(o.shortBy).length ? esc(shortOf(o)) : o.status === 'short' ? fmtN(o.total - o.shipped) + ' cases short' : o.shipT != null ? 'complete, shipped ' + esc(fmtClock(o.shipT)) : 'not shipped'}</td></tr>`).join('')}</table>`;
  }
  function resultHtml(end) {
    const B = ST.logs.base, W = ST.logs.whatif, on = ST.scen === 'whatif' && !!W;
    const D = ST.moveLogs && S.WHAT_IF ? ST.moveLogs[S.WHAT_IF.id] : null;          // the default move
    const b = endVals(B), cur = on ? endVals(W) : b, d = D ? endVals(D) : null;
    const lineH = (L) => (R.line && L.lostByLine[R.line] != null ? L.lostByLine[R.line] : 0);
    const st = R.stock && B.stocks[R.stock], f = st && st.fileKey ? B.files[st.fileKey] : null;
    let cause = '';
    if (on && R.line) cause = `With the move, ${esc(lineName(R.line))} lost ${lineH(W).toFixed(0)} h instead of ${lineH(B).toFixed(0)} h.`;
    else if (!on && f && B.runway[R.stock]) {
      const stop = R.line && B.lines[R.line] ? B.lines[R.line].lostLog.find((x) => x[2] === st.material) : null;
      cause = `On ${esc(fmtClock(R.at))} the planning file showed <b>${f.wos.toFixed(1)} weeks</b> of ${esc(S.MATERIALS[st.material].name.toLowerCase())} for ${esc(siteName(st.node))}; the floor had <b>${esc(fmtWk(B.runway[R.stock][tickOf(B, R.at)]))}</b>.`
        + (stop ? ` ${esc(cap(lineName(R.line)))} ran out ${esc(fmtClock(stop[0]))} and lost ${lineH(B).toFixed(0)} h.` : '');
    }
    const other = on ? `Without the move: ${b.late} late · ${b.lost.toFixed(0)} line hours lost.`
      : d ? `${esc(ex(R.move || 'The Monday move'))}: <b>${d.late} late · ${d.lost.toFixed(0)} line hours lost</b>.` : S.WHAT_IF ? 'Running the Monday move…' : '';
    const first = !end && !ST.resSeen;
    const btn = [];
    if (first) btn.push('<button class="btn primary" id="res-play">Watch the week</button>');
    if (W) btn.push(on ? '<button class="btn" id="res-base">Back to the baseline week</button>' : `<button class="btn${first ? '' : ' primary'}" id="res-wi">Replay with the Monday move</button>`);
    if (end) btn.push('<button class="btn" id="res-again">Watch again</button>');
    return `<button class="btn icon x" aria-label="Close" id="res-x">×</button>
      <div class="eyebrow">Simulated week · ${on ? 'with the Monday move' : 'the result'}</div>
      <h3>${cur.late} of ${B.orders.length} orders late · ${cur.lost.toFixed(0)} line hours lost</h3>
      ${cause ? `<p>${cause}</p>` : ''}${other ? `<p class="${on ? '' : 'good'}">${other}</p>` : ''}
      <h4>${on ? 'Still late with the move' : 'The late orders'}${IDS_EXAMPLE ? ' · order IDs are examples' : ''}</h4>${lateTable(on ? W : B)}
      <div class="row">${btn.join('')}</div>`;
  }
  function openResult(end = false) {
    resEl.innerHTML = resultHtml(end);
    resEl.hidden = false; ST.resOpen = true; ST.resEnd = end;
    const on = (id, fn) => { const el = $(id); if (el) el.onclick = fn; };
    on('res-x', closeResult);
    on('res-play', () => { closeResult(); api.play(true); setPlayIcon(); });
    on('res-wi', () => { closeResult(); api.scenario('whatif', S.WHAT_IF.id); });      // the move the card quotes
    on('res-base', () => { closeResult(); api.scenario('base'); });
    on('res-again', () => { closeResult(); api.restart(); setPlayIcon(); });
  }
  function closeResult() { resEl.hidden = true; ST.resOpen = false; ST.resSeen = true; }
  $('b-result').onclick = () => (ST.resOpen ? closeResult() : openResult(ST.t >= WEEK));

  // ------------------------------------------------------------ end of week
  const toast = $('toast');
  function hideToast() { toast.hidden = true; }
  function ended() {
    setPlayIcon();
    if (!ST.hidden) openResult(true);          // the end of the week opens the result, with every late order
  }

  // ------------------------------------------------------------ frame
  function frame(t) {
    const now = performance.now();
    if (now - mouseT > 2500) app.classList.remove('mouse');
    pastEl.style.width = pct(t);
    headEl.style.left = pct(t);
    updOverlays(t);
    updLeader();
    if (now - lastDom > 120) {
      lastDom = now;
      updHud(t); updStrip(t); updFiles(t); updFocus(t);
      tl.setAttribute('aria-valuenow', Math.round(t));
      tl.setAttribute('aria-valuetext', fmtClock(t));
    }
    if (ST.sel && now - cardT > 300) { cardT = now; renderCard(); }
  }
  drawFlags();
  drawStrip();
  openResult();          // open on the punchline; the replay waits until the viewer starts it
  api.play(false);
  setPlayIcon();
  measure();
  return {
    // a seek to the end lists the late orders too
    frame, select, seeked() { hideToast(); if (ST.t >= WEEK && !ST.hidden && !(ST.resOpen && ST.resEnd)) openResult(true); }, ended, scenarioChanged: afterScenario,
    whatIfReady() { $('b-whatif').disabled = false; if (ST.resOpen) openResult(ST.t >= WEEK); },
  };
}
