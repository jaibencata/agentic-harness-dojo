// Core: seeded random streams, a discrete-event engine with generator processes, and small
// geometry helpers.  No three.js here, so the model also runs headless in Node.

// ---------------------------------------------------------------- time (minutes from Monday 00:00)
export const DAY = 1440;
export const WEEK = 7 * DAY;
export const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
export const T = (d, h, m = 0) => d * DAY + h * 60 + m;
export function fmtClock(t) {
  const tt = Math.max(-WEEK, t);
  const d = Math.floor(tt / DAY);
  const mins = Math.floor(tt - d * DAY);
  const hh = Math.floor(mins / 60), mm = mins % 60;
  const name = d < 0 ? 'prev ' + DAYS[(d % 7 + 7) % 7] : d > 6 ? 'next ' + DAYS[d % 7] : DAYS[d];
  return `${name} ${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`;
}
export function fmtDur(min) {
  if (min < 60) return `${Math.round(min)} min`;
  const h = min / 60;
  return h < 10 ? `${h.toFixed(1)} h` : `${Math.round(h)} h`;
}
export const shiftOf = (t) => {
  // day 06-14, swing 14-22, night 22-06 (a night shift belongs to the day it starts)
  const d = Math.floor((t - 360) / DAY);
  const m = t - 360 - d * DAY;
  const k = m < 480 ? 0 : m < 960 ? 1 : 2;
  return { day: d, k, idx: d * 3 + k, start: d * DAY + 360 + k * 480 };
};
export const SHIFT_NAMES = ['day', 'swing', 'night'];
// PO numbers the scenario invented read as "(example)" wherever a viewer sees them; a build whose
// IDs come from the client's own files sets CLIENT.idsAreExamples to false
export const exampleIds = (s, client) => (client && client.idsAreExamples === false ? String(s) : String(s).replace(/\bPO[ #-][A-Z]*-?\d[\w-]*/g, (id, i, all) => (all.startsWith(' (example)', i + id.length) ? id : id + ' (example)')));

// ---------------------------------------------------------------- seeded random streams
function hashStr(s) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
  return h >>> 0;
}
function mulberry32(a) {
  return function () {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export class Rng {
  // One independent stream per named process (common random numbers): a what-if that changes
  // one process does not reshuffle the draws of every other process, so differences between
  // the baseline and the what-if come from the move, not from noise.
  constructor(seed) { this.seed = seed >>> 0; this.streams = new Map(); }
  s(name) {
    let r = this.streams.get(name);
    if (!r) { r = mulberry32((this.seed ^ hashStr(name)) >>> 0); this.streams.set(name, r); }
    return r;
  }
  u(name, a = 0, b = 1) { return a + (b - a) * this.s(name)(); }
  normal(name, mean = 0, sd = 1) {
    const r = this.s(name);
    let u1 = r(); if (u1 < 1e-12) u1 = 1e-12;
    const u2 = r();
    return mean + sd * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  }
  logn(name, mean, cv) {
    // lognormal with the given mean and coefficient of variation
    const s2 = Math.log(1 + cv * cv);
    const mu = Math.log(mean) - s2 / 2;
    return Math.exp(this.normal(name, mu, Math.sqrt(s2)));
  }
  exp(name, mean) { return -mean * Math.log(1 - this.s(name)()); }
  pick(name, arr) { return arr[Math.floor(this.s(name)() * arr.length) % arr.length]; }
}

// ---------------------------------------------------------------- event engine
class Heap {
  constructor() { this.a = []; }
  get size() { return this.a.length; }
  push(x) {
    const a = this.a; a.push(x);
    let i = a.length - 1;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (less(a[i], a[p])) { [a[i], a[p]] = [a[p], a[i]]; i = p; } else break;
    }
  }
  pop() {
    const a = this.a, top = a[0], last = a.pop();
    if (a.length) {
      a[0] = last;
      let i = 0;
      for (;;) {
        const l = 2 * i + 1, r = l + 1;
        let m = i;
        if (l < a.length && less(a[l], a[m])) m = l;
        if (r < a.length && less(a[r], a[m])) m = r;
        if (m === i) break;
        [a[i], a[m]] = [a[m], a[i]]; i = m;
      }
    }
    return top;
  }
  peek() { return this.a[0]; }
}
const less = (x, y) => x.t < y.t || (x.t === y.t && x.s < y.s);

export class Signal {
  // a repeating wake-up: processes `yield signal` and resume on the next fire()
  constructor() { this.waiters = []; }
  _sub(sim, cb) { this.waiters.push(cb); }
  fire(v) { const w = this.waiters; this.waiters = []; for (const cb of w) cb(v); }
}

export function waitAny(signals, dt) {
  // resume on the first of several signals, or after dt minutes (returns 'timeout')
  return {
    _sub(sim, cb) {
      let done = false;
      const f = (v) => { if (!done) { done = true; cb(v); } };
      for (const s of signals) s._sub(sim, f);
      if (dt != null && isFinite(dt)) sim.after(Math.max(0, dt), () => f('timeout'));
    },
  };
}

export class Sim {
  constructor() { this.now = 0; this.heap = new Heap(); this.seq = 0; this.events = 0; }
  at(t, fn) { this.heap.push({ t: Math.max(t, this.now), s: this.seq++, fn }); }
  after(dt, fn) { this.at(this.now + Math.max(0, dt), fn); }
  // processes are generator functions; they yield a number (minutes to wait), a Signal,
  // or an object with _sub(sim, cb) (resource grants, waitAny)
  process(gen, name = '') {
    const p = { gen, name, done: false, doneSig: new Signal() };
    this.at(this.now, () => this._step(p, undefined));
    return p;
  }
  _step(p, val) {
    const r = p.gen.next(val);
    if (r.done) { p.done = true; p.doneSig.fire(r.value); return; }
    const y = r.value;
    if (typeof y === 'number') this.after(y, () => this._step(p, undefined));
    else if (y && y._sub) y._sub(this, (v) => this.at(this.now, () => this._step(p, v)));
    else if (y && y.doneSig) { if (y.done) this.at(this.now, () => this._step(p, undefined)); else y.doneSig._sub(this, () => this.at(this.now, () => this._step(p, undefined))); }
    else throw new Error('bad yield in ' + p.name + ': ' + JSON.stringify(y));
  }
  run(tEnd) {
    while (this.heap.size && this.heap.peek().t <= tEnd) {
      const e = this.heap.pop();
      this.now = e.t; this.events++;
      e.fn();
    }
    this.now = tEnd;
  }
}

// ---------------------------------------------------------------- shift calendars: [[start, end], ...] in minutes
export function openAt(cal, t) { for (const [a, b] of cal) if (t >= a && t < b) return true; return false; }
export function nextOpen(cal, t) { let best = Infinity; for (const [a, b] of cal) { if (t >= a && t < b) return t; if (a >= t && a < best) best = a; } return best; }
export function windowEnd(cal, t) { for (const [a, b] of cal) if (t >= a && t < b) return b; return t; }
export function openMinutes(cal, t0, t1) { let m = 0; for (const [a, b] of cal) m += Math.max(0, Math.min(b, t1) - Math.max(a, t0)); return m; }

// ---------------------------------------------------------------- geometry (map x east, z south)
export function dist(a, b) { return Math.hypot(b[0] - a[0], b[1] - a[1]); }
export function polyLen(pts) { let L = 0; for (let i = 1; i < pts.length; i++) L += dist(pts[i - 1], pts[i]); return L; }

export function dedupe(pts, eps = 1e-3) {
  const out = [];
  for (const p of pts) if (!out.length || dist(out[out.length - 1], p) > eps) out.push(p);
  return out;
}

export function offsetRight(pts, d) {
  // drive on the right: offset a polyline by d to the right of travel
  if (pts.length < 2 || !d) return pts.map((p) => [p[0], p[1]]);
  const n = (a, b) => { const dx = b[0] - a[0], dz = b[1] - a[1], L = Math.hypot(dx, dz) || 1; return [-dz / L, dx / L]; };
  const out = [];
  for (let i = 0; i < pts.length; i++) {
    if (i === 0) { const m = n(pts[0], pts[1]); out.push([pts[0][0] + m[0] * d, pts[0][1] + m[1] * d]); continue; }
    if (i === pts.length - 1) { const m = n(pts[i - 1], pts[i]); out.push([pts[i][0] + m[0] * d, pts[i][1] + m[1] * d]); continue; }
    const m1 = n(pts[i - 1], pts[i]), m2 = n(pts[i], pts[i + 1]);
    let mx = m1[0] + m2[0], mz = m1[1] + m2[1];
    const L = Math.hypot(mx, mz);
    if (L < 1e-6) { out.push([pts[i][0] + m1[0] * d, pts[i][1] + m1[1] * d]); continue; }
    mx /= L; mz /= L;
    const cos = mx * m1[0] + mz * m1[1];
    const k = d / Math.max(0.35, cos);
    out.push([pts[i][0] + mx * k, pts[i][1] + mz * k]);
  }
  return out;
}

export function roundCorners(pts, r = 3.0, steps = 4) {
  if (pts.length < 3) return pts;
  const out = [pts[0]];
  for (let i = 1; i < pts.length - 1; i++) {
    const a = pts[i - 1], b = pts[i], c = pts[i + 1];
    const l1 = dist(a, b), l2 = dist(b, c);
    const rr = Math.min(r, l1 * 0.45, l2 * 0.45);
    if (rr < 0.2) { out.push(b); continue; }
    const p1 = [b[0] + (a[0] - b[0]) * rr / l1, b[1] + (a[1] - b[1]) * rr / l1];
    const p2 = [b[0] + (c[0] - b[0]) * rr / l2, b[1] + (c[1] - b[1]) * rr / l2];
    for (let k = 0; k <= steps; k++) {
      const t = k / steps;
      const x = (1 - t) * (1 - t) * p1[0] + 2 * (1 - t) * t * b[0] + t * t * p2[0];
      const z = (1 - t) * (1 - t) * p1[1] + 2 * (1 - t) * t * b[1] + t * t * p2[1];
      out.push([x, z]);
    }
  }
  out.push(pts[pts.length - 1]);
  return dedupe(out);
}

export class Graph {
  // undirected weighted graph over 2D points; Dijkstra with a binary heap; cached paths
  constructor(nodes, edges) {
    this.nodes = nodes;
    this.adj = nodes.map(() => []);
    for (const e of edges) {
      const a = e[0], b = e[1];
      const w = dist(nodes[a], nodes[b]);
      this.adj[a].push([b, w, e]); this.adj[b].push([a, w, e]);
    }
    this.cache = new Map();
  }
  path(a, b) {
    if (a === b) return [a];
    const key = a + ':' + b;
    const c = this.cache.get(key);
    if (c) return c;
    const N = this.nodes.length;
    const d = new Float64Array(N).fill(Infinity), prev = new Int32Array(N).fill(-1);
    const h = new Heap();
    d[a] = 0; h.push({ t: 0, s: a });
    while (h.size) {
      const { t, s: u } = h.pop();
      if (t > d[u]) continue;
      if (u === b) break;
      for (const [v, w] of this.adj[u]) {
        const nd = t + w;
        if (nd < d[v]) { d[v] = nd; prev[v] = u; h.push({ t: nd, s: v }); }
      }
    }
    if (!isFinite(d[b])) return null;
    const out = [];
    for (let u = b; u !== -1; u = prev[u]) out.push(u);
    out.reverse();
    this.cache.set(key, out);
    return out;
  }
  pts(path) { return path.map((i) => this.nodes[i]); }
}
