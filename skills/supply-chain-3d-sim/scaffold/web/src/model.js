// Model: runWeek(layout, {whatIf, move, scenario}) plays one week through a discrete-event simulation and
// returns a replay log: every truck, forklift, line, stock pile, order and planning pulse with its
// timeline. The renderer is a pure function of (log, t): it never simulates anything itself.
import { Sim, Rng, Signal, Graph, waitAny, openAt, nextOpen, windowEnd, openMinutes, T, DAY, WEEK, dist, polyLen, offsetRight, roundCorners, dedupe, fmtDur, exampleIds } from './core.js';
import * as DEFAULT_SCENARIO from './scenario.js';

const LIFT_SPEED = 42;          // units per minute in aisles                                   [A]
const LIFT_HANDLE = 0.7;        // minutes to pick or drop a pallet                             [A]
const YARD_SPEED = 90;          // units per minute in yards                                    [A]
const GATE_MIN = [6, 12];       // gate check-in                                                [A]
const SEAL_MIN = 12;            // paperwork + seal after loading                               [A]
const LANE_OFF = 2.2;           // drive on the right

export const TICK = 10;         // minutes per status tick (badges, tiles, runway)

// the Monday moves the page compares: the default what-if first, then its alternatives
export const movesOf = (S) => (S.WHAT_IF ? [S.WHAT_IF, ...(S.WHAT_IF.alternatives || [])] : []);

export function sampleHist(hist, t) {
  // hist = [t0, v0, t1, v1, ...] sorted by time; the value at t
  let lo = 0, hi = hist.length / 2 - 1;
  if (hi < 0) return 0;
  if (t < hist[0]) return hist[1];
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (hist[mid * 2] <= t) lo = mid; else hi = mid - 1;
  }
  return hist[lo * 2 + 1];
}

// Named errors for the id mistakes that would otherwise fail silently (a typo in a pile's material
// quietly removes a shortage) or with a bare TypeError deep inside a process.
export function validate(S, layout) {
  const siteById = Object.fromEntries(layout.sites.map((s) => [s.id, s]));
  const err = (m) => { throw new Error('scenario/layout mismatch: ' + m); };
  const cal = (name, where) => { if (!S.CAL[name]) err(`${where} uses calendar '${name}', which is not in CAL`); };
  const SPECIAL = new Set(['fg', 'staging', 'depot']);
  for (const [key, def] of Object.entries(S.NODES)) {
    const s = siteById[key];
    if (!s) err(`NODES.${key} has no site in the layout (tools/layout.py)`);
    if (!s.aisle || s.compact) err(`NODES.${key} is a compact ${s.kind} site; only Plant and Warehouse sites are nodes`);
    cal(def.cal, `NODES.${key}`);
    for (const p of s.piles) {
      if (!SPECIAL.has(p.material) && !S.MATERIALS[p.material]) err(`pile ${p.id} at ${key} holds '${p.material}', which is not in MATERIALS`);
      if (p.material === 'fg' && !S.NODES[p.dest]) err(`pile ${p.id} at ${key} stages for '${p.dest}', which is not in NODES`);
    }
  }
  const hasPile = (node, mat) => siteById[node].piles.some((p) => p.material === mat);
  for (const [lid, pl] of Object.entries(S.LINES)) {
    if (!S.NODES[pl.node]) err(`LINES.${lid}.node '${pl.node}' is not in NODES`);
    if (pl.cal) cal(pl.cal, `LINES.${lid}`);
    for (const [sku, , split] of pl.runs) {
      const k = S.SKUS[sku];
      if (!k) err(`LINES.${lid} runs '${sku}', which is not in SKUS`);
      if (!pl.rates || !pl.rates[sku]) err(`LINES.${lid} has no rate for ${sku}`);
      for (const m of Object.keys((k.bomAt && k.bomAt[pl.node]) || k.bom || {})) {
        if (!S.MATERIALS[m]) err(`SKUS.${sku}.bom uses '${m}', which is not in MATERIALS`);
        if (!hasPile(pl.node, m)) err(`${sku} on ${lid} needs ${m}, but ${pl.node} has no pile for it (add one in tools/layout.py, or give ${sku} a bomAt.${pl.node} without it)`);
      }
      for (const d of Object.keys(split || {})) if (!siteById[pl.node].piles.some((p) => p.material === 'fg' && p.dest === d)) err(`LINES.${lid} ships to '${d}', but ${pl.node} has no staging pile for it (Plant(fg=...))`);
    }
  }
  for (const [mat, pol] of Object.entries(S.STOCK_POLICY)) {
    if (!S.MATERIALS[mat]) err(`STOCK_POLICY.${mat} is not in MATERIALS`);
    for (const [node, n] of Object.entries(pol.perWeek)) {
      if (!S.NODES[node]) err(`STOCK_POLICY.${mat}.perWeek names '${node}', which is not in NODES`);
      if (n && !hasPile(node, mat)) err(`STOCK_POLICY.${mat}.perWeek delivers to ${node}, which has no pile for ${mat}`);
    }
    for (const sup of pol.from) if (!S.SUPPLIERS[sup]) err(`STOCK_POLICY.${mat}.from names '${sup}', which is not in SUPPLIERS`);
  }
  for (const [sup, d] of Object.entries(S.SUPPLIERS)) if (!siteById[d.depot] || siteById[d.depot].kind !== 'supplier') err(`SUPPLIERS.${sup}.depot '${d.depot}' is not a Depot site`);
  for (const [fid, f] of Object.entries(S.MRP_FILES || {})) for (const n of f.nodes) if (!S.NODES[n]) err(`MRP_FILES.${fid} nets '${n}', which is not in NODES`);
  for (const is of S.ISSUES || []) {
    const id = is.id || is.type;
    if (is.node && !S.NODES[is.node]) err(`ISSUES ${id}: node '${is.node}' is not in NODES`);
    if (is.material && !S.MATERIALS[is.material]) err(`ISSUES ${id}: material '${is.material}' is not in MATERIALS`);
    if (is.supplier && !S.SUPPLIERS[is.supplier]) err(`ISSUES ${id}: supplier '${is.supplier}' is not in SUPPLIERS`);
  }
  const ids = new Set();
  for (const mv of movesOf(S)) {
    if (!mv.id || ids.has(mv.id)) err(`WHAT_IF move '${mv.title}' needs its own id`);
    if (!mv.note || mv.note.t == null) err(`WHAT_IF move ${mv.id} needs note.t: when the planner makes the move (the audit checks every action against it)`);
    ids.add(mv.id);
    for (const a of mv.actions || []) {
      const where = `WHAT_IF move ${mv.id}: ${a.type}`;
      if (a.type === 'expedite') {
        const is = (S.ISSUES || []).find((x) => x.id === a.issue);
        if (!is || is.type !== 'pastDue') err(`${where} names issue '${a.issue}', which is not a pastDue entry in ISSUES`);
        if (!S.LANES[is.supplier + '>' + is.node]) err(`${where}: no lane ${is.supplier}>${is.node}`);
      } else if (a.type === 'transfer') {
        for (const n of [a.from, a.to]) if (!S.NODES[n]) err(`${where}: node '${n}' is not in NODES`);
        if (!S.MATERIALS[a.material]) err(`${where}: material '${a.material}' is not in MATERIALS`);
        if (!hasPile(a.from, a.material) || !hasPile(a.to, a.material)) err(`${where}: ${a.from} and ${a.to} both need a pile for ${a.material}`);
        if (!S.LANES[a.from + '>' + a.to]) err(`${where}: no lane ${a.from}>${a.to}`);
      } else err(`${where}: unknown action type (expedite or transfer)`);
    }
  }
  const R = S.RESULT || {}, watch = (S.WHAT_IF && S.WHAT_IF.watch) || {};
  for (const [k, lid] of [['RESULT.line', R.line], ['WHAT_IF.watch.line', watch.line]]) if (lid && !S.LINES[lid]) err(`${k} '${lid}' is not in LINES`);
  if (R.stock && !(S.NODES[R.stock.split(':')[0]] && hasPile(...R.stock.split(':')))) err(`RESULT.stock '${R.stock}' must be node:material with a pile there`);
  for (const E of S.EVENTS || []) if (E.replan) {
    if (!S.LINES[E.replan.line]) err(`EVENTS.${E.id}.replan.line '${E.replan.line}' is not in LINES`);
    if (E.replan.cal) cal(E.replan.cal, `EVENTS.${E.id}.replan`);
  }
  for (const o of [...S.ORDERS, ...(S.EVENTS || []).flatMap((E) => E.orders || [])]) {
    if (!siteById[o.customer] || siteById[o.customer].kind !== 'customer') err(`order ${o.id}: customer '${o.customer}' is not an Endpoint site`);
    if (!S.NODES[o.wh] || S.NODES[o.wh].kind !== 'warehouse') err(`order ${o.id} ships from '${o.wh}', which is not a warehouse node`);
    for (const sku of Object.keys(o.lines)) if (!S.SKUS[sku]) err(`order ${o.id} asks for '${sku}', which is not in SKUS`);
  }
  if (S.KITTING) {
    const K = S.KITTING;
    if (!S.NODES[K.wh] || S.NODES[K.wh].kind !== 'warehouse') err(`KITTING.wh '${K.wh}' is not a warehouse node`);
    if (!S.SKUS[K.sku]) err(`KITTING.sku '${K.sku}' is not in SKUS`);
    for (const c of Object.keys(K.bom)) if (!S.SKUS[c]) err(`KITTING.bom uses '${c}', which is not in SKUS`);
    cal(K.cal, 'KITTING');
    if (!siteById[K.wh].tables.length) err(`KITTING at ${K.wh} needs work tables: Warehouse(..., work_tables=n) in tools/layout.py`);
  }
}

export function runWeek(layout, opts = {}) {
  const S = opts.scenario || DEFAULT_SCENARIO;
  validate(S, layout);
  const whatIf = !!opts.whatIf;
  const WI = whatIf ? (opts.move || S.WHAT_IF) : null;       // the one Monday move this run replays
  const exId = (s) => exampleIds(s, S.CLIENT);
  const sim = new Sim();
  const rng = new Rng(opts.seed ?? S.SEED);
  const siteById = Object.fromEntries(layout.sites.map((s) => [s.id, s]));
  const road = new Graph(layout.roads.nodes, layout.roads.edges);
  const TH = S.THRESHOLDS;
  const LOG = {
    whatIf, move: WI ? WI.id : null, trucks: [], lifts: [], stocks: {}, piles: {}, racks: {}, lines: {}, pulses: [], events: [], orders: [],
    zones: {}, files: {}, starve: {},
  };
  const ev = (t, text, kind = 'info', site = null, key = false, short = null, extra = {}) => {
    const e = { t, text, kind, site, key, short: short || text, ...extra };
    LOG.events.push(e);
    return e;
  };

  // ---------------------------------------------------------------- nodes (one per site), depots
  const N = {};
  for (const [key, def] of Object.entries(S.NODES)) {
    const site = siteById[key];
    if (!site) throw new Error('scenario node without a site in the layout: ' + key);
    const stockPiles = {}, fgPiles = {}, staging = [];
    for (const p of site.piles) {
      if (S.MATERIALS[p.material]) (stockPiles[p.material] = stockPiles[p.material] || []).push(p.id);
      else if (p.material === 'fg' && p.dest) (fgPiles[p.dest] = fgPiles[p.dest] || []).push(p.id);
      else if (p.role === 'staging') staging.push(p.id);
    }
    N[key] = { key, def, site, graph: new Graph(site.aisle.nodes, site.aisle.edges), poi: site.aisle.poi,
      stocks: {}, stockPiles, fgPiles, staging, fg: {}, lifts: [], tasks: [], taskSig: new Signal() };
  }
  for (const s of layout.sites) {
    if (s.kind !== 'supplier') continue;
    N[s.id] = { key: s.id, def: { cal: 'supplier', lifts: 1 }, site: s, graph: new Graph(s.aisle.nodes, s.aisle.edges), poi: s.aisle.poi,
      stocks: {}, stockPiles: {}, fgPiles: {}, staging: [], fg: {}, lifts: [], tasks: [], taskSig: new Signal(), ext: 'supplier' };
  }
  const ALWAYS = [[-WEEK, 2 * WEEK]];
  const calOf = (key) => S.CAL[N[key].def.cal] || ALWAYS;        // depots use CAL.supplier, else always open
  const nodeLabel = (key) => (N[key] ? N[key].site.short || N[key].site.name : (S.SUPPLIERS[key] ? S.SUPPLIERS[key].name : key));
  const depotOf = (sup) => {
    const d = S.SUPPLIERS[sup] && S.SUPPLIERS[sup].depot;
    if (!d || !N[d]) throw new Error('supplier without a depot on the board: ' + sup);
    return d;
  };

  // ---------------------------------------------------------------- pile counters (pallets drawn on the board)
  const pileDef = {};
  for (const s of layout.sites) for (const p of s.piles) pileDef[p.id] = p;
  const pileSlots = (pid) => pileDef[pid].slots.length;
  function pileCounter(pid, load, init = 0) {
    if (!LOG.piles[pid]) LOG.piles[pid] = { load, hist: [0, init], v: init };
    return LOG.piles[pid];
  }
  function pileAdd(pid, d) {
    const p = LOG.piles[pid];
    p.v += d;
    p.hist.push(sim.now, p.v);
  }

  // ---------------------------------------------------------------- stocks (levels with history)
  class Stock {
    constructor(node, material, init) {
      this.node = node; this.material = material; this.v = init; this.sig = new Signal();
      const m = S.MATERIALS[material];
      this.pp = m.perPallet; this.piles = node.stockPiles[material] || [];
      this.key = node.key + ':' + material;
      LOG.stocks[this.key] = { node: node.key, site: node.site.id, material, piles: this.piles, perPallet: m.perPallet, load: m.load, hist: [0, init], receipts: [], use: 0 };
    }
    pallets() { return this.v > 1e-6 ? Math.ceil(this.v / this.pp - 1e-9) : 0; }
    add(q) { this.v += q; LOG.stocks[this.key].hist.push(sim.now, this.v); this.sig.fire(); }
    take(q) { this.v -= q; LOG.stocks[this.key].hist.push(sim.now, this.v); }
    pickPoi(offset = 0) {
      // the pile where the top pallet sits (piles fill in order)
      if (!this.piles.length) throw new Error('no pile for ' + this.key);
      let n = Math.max(0, this.pallets() - 1 + offset), acc = 0;
      for (const pid of this.piles) {
        const slots = pileSlots(pid);
        if (n < acc + slots) return 'pile:' + pid;
        acc += slots;
      }
      return 'pile:' + this.piles[this.piles.length - 1];
    }
  }
  const stockOf = (nodeKey, mat) => {
    const st = N[nodeKey] && N[nodeKey].stocks[mat];
    if (!st) throw new Error('no stock of ' + mat + ' at ' + nodeKey + ' (add a pile for it in tools/layout.py)');
    return st;
  };

  // ---------------------------------------------------------------- forklifts: a task queue per node
  function addLifts(n) {
    const count = n.def.lifts || 1;
    const homes = Object.keys(n.poi).filter((k) => k.startsWith('dock_in:'));
    for (let i = 0; i < count; i++) {
      const home = homes[i % homes.length] || Object.keys(n.poi)[0];
      const lift = { id: n.key + '-F' + (i + 1), node: n.key, site: n.site.id, at: n.poi[home], home: n.poi[home], segs: [], tasks: [] };
      const p = n.graph.nodes[lift.at];
      lift.segs.push({ t0: -WEEK, t1: 0, at: [p[0], p[1]], yaw: 0, carry: null });
      n.lifts.push(lift);
      LOG.lifts.push(lift);
      sim.process(liftProc(n, lift), lift.id);
    }
  }
  function task(nodeKey, spec) {
    const n = N[nodeKey];
    const t = { ...spec, done: new Signal(), isDone: false, prio: spec.prio ?? 5 };
    t.seq = (n.taskSeq = (n.taskSeq || 0) + 1);
    n.tasks.push(t);
    n.taskSig.fire();
    return t;
  }
  function* liftMove(n, lift, toIdx, carry, desc) {
    const path = n.graph.path(lift.at, toIdx);
    const pts = path ? n.graph.pts(path).map((p) => [p[0], p[1]]) : [n.graph.nodes[toIdx]];
    const dt = Math.max(0.15, polyLen(pts) / LIFT_SPEED);
    if (pts.length >= 2) lift.segs.push({ t0: sim.now, t1: sim.now + dt, pts: roundCorners(pts, 1.2, 3), carry, desc });
    yield dt;
    lift.at = toIdx;
  }
  function* liftProc(n, lift) {
    const cal = calOf(n.key);
    const rr = 'lift:' + lift.id;
    for (;;) {
      if (!openAt(cal, sim.now)) {
        if (lift.at !== lift.home) yield* liftMove(n, lift, lift.home, null, 'parking');
        const t1 = nextOpen(cal, sim.now);
        if (!isFinite(t1)) return;
        yield t1 - sim.now;
        continue;
      }
      if (!n.tasks.length) {
        yield waitAny([n.taskSig], windowEnd(cal, sim.now) - sim.now);
        continue;
      }
      n.tasks.sort((a, b) => a.prio - b.prio || a.seq - b.seq);
      const tk = n.tasks.shift();
      const fromIdx = n.poi[tk.from], toIdx = n.poi[tk.to];
      if (fromIdx == null || toIdx == null) throw new Error(`task point missing at ${n.key}: ${tk.from} -> ${tk.to}`);
      const t0 = sim.now;
      yield* liftMove(n, lift, fromIdx, null, 'to ' + tk.desc);
      const h1 = LIFT_HANDLE * rng.u(rr, 0.8, 1.3);
      lift.segs.push({ t0: sim.now, t1: sim.now + h1, at: n.graph.nodes[fromIdx], carry: null, desc: 'picking ' + tk.desc, hold: true });
      yield h1;
      if (tk.onPick) tk.onPick();
      yield* liftMove(n, lift, toIdx, tk.load, tk.desc);
      const h2 = LIFT_HANDLE * rng.u(rr, 0.8, 1.3);
      lift.segs.push({ t0: sim.now, t1: sim.now + h2, at: n.graph.nodes[toIdx], carry: tk.load, desc: 'dropping ' + tk.desc, hold: true });
      yield h2;
      if (tk.onDrop) tk.onDrop();
      tk.isDone = true;
      lift.tasks.push([t0, sim.now, tk.desc]);
      tk.done.fire();
    }
  }
  function* awaitTasks(list) {
    for (const t of list) if (!t.isDone) yield t.done;
  }

  // ---------------------------------------------------------------- roads, docks, trucks
  const gateOf = (siteId, near) => {
    const s = siteById[siteId];
    let best = s.gates[0], bd = Infinity;
    for (const g of s.gates) { const d = near ? dist(g.pos, near) : 0; if (d < bd) { bd = d; best = g; } }
    return best;
  };
  const exits = Object.values(layout.roads.exits);
  const roadPts = (a, b) => {
    const p = road.path(a, b);
    if (!p) throw new Error('no road path ' + a + ' ' + b);
    return road.pts(p).map((q) => [q[0], q[1]]);
  };
  const routeLen = (a, b) => polyLen(roadPts(a, b));
  function nearestExit(nodeIdx) {
    let best = exits[0], bd = Infinity;
    for (const e of exits) { const d = routeLen(nodeIdx, e); if (d < bd) { bd = d; best = e; } }
    return best;
  }
  const driveLine = (pts) => roundCorners(offsetRight(dedupe(pts), LANE_OFF), 4.5, 4);
  const REST_SLOT = {};
  const g2p = (p) => [p[0], p[1]];

  class Truck {
    constructor(spec) {
      Object.assign(this, spec);
      this.segs = []; this.status = [];
      LOG.trucks.push(this);
    }
    say(t, text) { this.status.push([t, text]); }
    move(t0, t1, pts, rev = false, ease = false) { if (pts.length >= 2 && t1 > t0) this.segs.push({ t0, t1, pts, rev, ease }); }
    stay(t0, t1, at, yaw) { this.segs.push({ t0, t1, at: [at[0], at[1]], yaw }); }
    pose() {
      const s = this.segs[this.segs.length - 1];
      if (!s) return null;
      if (s.at) return { at: s.at, yaw: s.yaw };
      const a = s.pts[s.pts.length - 2], b = s.pts[s.pts.length - 1];
      let yaw = Math.atan2(-(b[1] - a[1]), b[0] - a[0]);
      if (s.rev) yaw += Math.PI;
      return { at: b, yaw };
    }
  }

  class DoorPool {
    constructor(nodeKey, docks) {
      this.node = nodeKey;
      this.doors = docks.map((d) => ({ ...d, busy: null }));
      this.q = [];
      const cx = this.doors.reduce((a, d) => a + d.door[0], 0) / this.doors.length;
      const cz = this.doors.reduce((a, d) => a + d.door[1], 0) / this.doors.length;
      this.center = [cx, cz];
      this.slots = N[nodeKey].site.slots.map((sl) => ({ p: sl, busy: null })).sort((a, b) => dist(a.p, this.center) - dist(b.p, this.center)).slice(0, 4);
    }
    free() { return this.doors.find((d) => !d.busy); }
    req(tr) { const self = this; return { _sub(sim2, cb) { self.q.push({ tr, cb }); self._grant(); } }; }
    _grant() {
      while (this.q.length) {
        const d = this.free();
        if (!d) return;
        const w = this.q.shift();
        d.busy = w.tr; w.cb(d);
      }
    }
    release(d) { d.busy = null; this._grant(); }
    slot(tr) { const s = this.slots.find((x) => !x.busy); if (s) s.busy = tr; return s; }
  }
  const doorsIn = {}, doorsOut = {};
  for (const [key, n] of Object.entries(N)) {
    const ds = n.site.docks;
    if (n.ext === 'supplier') { doorsOut[key] = new DoorPool(key, ds); continue; }
    const din = ds.filter((d) => d.kind === 'in'), dout = ds.filter((d) => d.kind === 'out');
    doorsIn[key] = new DoorPool(key, din.length ? din : ds);
    doorsOut[key] = new DoorPool(key, dout.length ? dout : ds);
  }

  function* yardDrive(tr, pts, rev = false) {
    const dt = Math.max(0.6, polyLen(pts) / YARD_SPEED);
    tr.move(sim.now, sim.now + dt, pts, rev, true);
    yield dt;
  }
  function* arriveAndDock(tr, nodeKey, pool, gate, label) {
    // gate check-in, wait for a door (in a yard slot), drive in and back onto the door
    const g = gate;
    const yawIn = Math.atan2(-(g.in[1] - g.out[1]), g.in[0] - g.out[0]);
    const gm = rng.u('gate:' + tr.id, GATE_MIN[0], GATE_MIN[1]);
    tr.say(sim.now, 'Checking in at the ' + label + ' gate');
    tr.stay(sim.now, sim.now + gm, g.in, yawIn);
    yield gm;
    let door = pool.free();
    if (door) door.busy = tr;
    else {
      const slot = pool.slot(tr);
      const t0 = sim.now;
      tr.say(t0, 'Waiting in the yard for a dock door at ' + label);
      if (slot) {
        yield* yardDrive(tr, [g.in, [slot.p[0] - 7 * Math.cos(slot.p[2]), slot.p[1] + 7 * Math.sin(slot.p[2])], [slot.p[0], slot.p[1]]]);
        const tw = sim.now;
        door = yield pool.req(tr);
        tr.stay(tw, sim.now, [slot.p[0], slot.p[1]], slot.p[2]);
        slot.busy = null;
      } else {
        const tw = sim.now;
        door = yield pool.req(tr);
        tr.stay(tw, sim.now, g.in, yawIn);
      }
      tr.waitLog = tr.waitLog || [];
      tr.waitLog.push([t0, sim.now, nodeKey]);
    }
    const from = tr.pose().at;
    yield* yardDrive(tr, [from, door.pullup]);
    yield* yardDrive(tr, [door.pullup, [door.pose[0], door.pose[1]]], true);
    tr.stay(sim.now, sim.now, [door.pose[0], door.pose[1]], door.pose[2]);
    return door;
  }
  function* leaveDock(tr, pool, door, gate) {
    yield* yardDrive(tr, [[door.pose[0], door.pose[1]], door.pullup, gate.in, gate.out]);
    pool.release(door);
  }
  function* drive(tr, fromSite, toSite, hours, o = {}) {
    // origin gate -> destination gate on the road graph; solo drivers on long lanes rest at a layby
    const gA = o.gateA || gateOf(fromSite, o.nearA), gB = o.gateB || gateOf(toSite, o.nearB);
    const team = hours >= S.TEAM_OVER_H || o.team;
    const rest = !team && hours >= S.REST_OVER_H && layout.roads.truckStops.length;
    const total = hours * 60;
    if (!rest) {
      const pts = driveLine([g2p(gA.out), ...roadPts(gA.roadNode, gB.roadNode), g2p(gB.out)]);
      tr.say(sim.now, `On the road to ${o.toLabel} (${hours.toFixed(0)} h, ${team ? 'team drivers' : 'solo driver'})`);
      tr.move(sim.now, sim.now + total, pts);
      yield total;
    } else {
      let best = null;
      for (const ts of layout.roads.truckStops) {
        const a = road.path(gA.roadNode, ts.entryNode), b = road.path(ts.exitNode, gB.roadNode);
        if (!a || !b) continue;
        const L = polyLen(road.pts(a)) + polyLen(road.pts(b));
        if (!best || L < best.L) best = { ts, L };
      }
      const ts = best.ts;
      const p1 = driveLine([g2p(gA.out), ...roadPts(gA.roadNode, ts.entryNode), ts.in]);
      const p2 = driveLine([ts.out, ...roadPts(ts.exitNode, gB.roadNode), g2p(gB.out)]);
      const drv = total - S.REST_H * 60;
      const L1 = polyLen(p1), L2 = polyLen(p2);
      const d1 = drv * L1 / (L1 + L2), d2 = drv - d1;
      tr.say(sim.now, `On the road to ${o.toLabel} (${hours.toFixed(0)} h incl. a ${S.REST_H} h rest, solo driver)`);
      tr.move(sim.now, sim.now + d1, p1);
      yield d1;
      REST_SLOT[ts.id] = ((REST_SLOT[ts.id] || 0) + 1) % ts.slots.length;
      const sl = ts.slots[REST_SLOT[ts.id]];
      tr.say(sim.now, `Rest stop: ${S.REST_H} h off duty (hours of service)`);
      tr.move(sim.now, sim.now + 1.5, [ts.in, [sl[0], sl[1]]], false, true);
      tr.stay(sim.now + 1.5, sim.now + S.REST_H * 60 - 1.5, [sl[0], sl[1]], sl[2]);
      tr.move(sim.now + S.REST_H * 60 - 1.5, sim.now + S.REST_H * 60, [[sl[0], sl[1]], ts.out], false, true);
      yield S.REST_H * 60;
      tr.say(sim.now, `Back on the road to ${o.toLabel}`);
      tr.move(sim.now, sim.now + d2, p2);
      yield d2;
    }
    return gB;
  }
  function* approach(tr, siteId, near, mins) {
    const g = gateOf(siteId, near);
    const ex = nearestExit(g.roadNode);
    tr.say(sim.now, 'Driving in empty');
    tr.move(sim.now, sim.now + mins, driveLine([road.nodes[ex], ...roadPts(ex, g.roadNode), g2p(g.out)]));
    yield mins;
    return g;
  }
  function* exitBoard(tr, gate, mins = 40) {
    const ex = nearestExit(gate.roadNode);
    tr.say(sim.now, 'Leaving empty for its next load');
    tr.move(sim.now, sim.now + mins, driveLine([g2p(gate.out), ...roadPts(gate.roadNode, ex), road.nodes[ex]]));
    yield mins;
    tr.gone = sim.now;
  }
  const laneH = (a, b, tripId) => {
    const base = S.LANES[a + '>' + b];
    if (base == null) throw new Error('no lane ' + a + '>' + b + ' in scenario LANES');
    return base * rng.logn('lane:' + tripId, 1, 0.05);
  };
  const evidence = (a, b) => {
    if (S.SUPPLIERS[a] || (N[a] && N[a].ext === 'supplier')) return S.LANE_EVIDENCE.supplier || { solid: false, src: 'A', note: '' };
    return S.LANE_EVIDENCE[a + '>' + b] || { solid: false, src: 'A', note: 'Lane not confirmed by the materials' };
  };

  // a truck trip: the origin loads cargo (pallet tasks), drives, the destination unloads
  let tripN = 0;
  function trip(spec) {
    const id = spec.id || 'TR-' + String(++tripN).padStart(3, '0');
    const e = evidence(spec.laneFrom || spec.from, spec.to);
    const tr = new Truck({ id, kind: spec.kind, from: spec.from, to: spec.to, laneFrom: spec.laneFrom, reefer: !!spec.reefer,
      title: spec.title, cargoText: spec.cargoText, po: spec.po, order: spec.order, solid: !!e.solid, laneSrc: e.src || 'A', laneNote: e.note,
      assumed: spec.assumed || [], callout: spec.callout || null });
    sim.process(tripProc(tr, spec), id);
    return tr;
  }
  function* tripProc(tr, sp) {
    const from = sp.from, to = sp.to;
    if (sp.startAt > sim.now) yield sp.startAt - sim.now;
    let hours = sp.hours ?? laneH(sp.laneFrom || from, to, tr.id);
    if (sp.team && hours >= S.REST_OVER_H && hours < S.TEAM_OVER_H) hours -= S.REST_H;
    tr.hours = hours;
    let gB;
    if (sp.inTransitSince != null) {
      // already on the road at Monday 00:00 (left last week)
      const remain = sp.inTransitSince + hours * 60;
      const gA = gateOf(from, doorsOut[from] && doorsOut[from].center), gb = gateOf(to, doorsIn[to] && doorsIn[to].center);
      tr.move(sp.inTransitSince, remain, driveLine([g2p(gA.out), ...roadPts(gA.roadNode, gb.roadNode), g2p(gb.out)]));
      tr.say(sp.inTransitSince, `On the road to ${nodeLabel(to)} (${hours.toFixed(0)} h, left last week)`);
      tr.loadedAt = sp.inTransitSince; tr.departed = sp.inTransitSince;
      yield Math.max(0, remain - sim.now);
      gB = gb;
    } else {
      const poolO = doorsOut[from];
      const gA0 = yield* approach(tr, from, poolO.center, sp.approachMin ?? rng.u('appr:' + tr.id, 45, 80));
      const door = yield* arriveAndDock(tr, from, poolO, gA0, nodeLabel(from));
      tr.say(sim.now, 'Loading at ' + nodeLabel(from));
      const cargo = sp.loadPlan ? sp.loadPlan(door) : [];
      const tasks = cargo.map((c) => task(from, { from: c.from, to: 'dock_in:' + door.id, load: c.load, desc: c.desc, prio: 3, onPick: c.onPick }));
      yield* awaitTasks(tasks);
      tr.loadedAt = sim.now;
      if (sp.onLoaded) sp.onLoaded(tr);
      tr.say(sim.now, 'Sealing + paperwork');
      const sm = SEAL_MIN * rng.u('seal:' + tr.id, 0.8, 1.3);
      tr.stay(sim.now, sim.now + sm, [door.pose[0], door.pose[1]], door.pose[2]);
      yield sm;
      const gOut = gateOf(from, door.door);
      yield* leaveDock(tr, poolO, door, gOut);
      tr.departed = sim.now;
      const extra = sp.extraH ? sp.extraH * 60 : 0;
      gB = yield* drive(tr, from, to, hours + (sp.extraH || 0), { gateA: gOut, nearB: doorsIn[to].center, toLabel: nodeLabel(to), team: sp.team });
      if (extra) tr.say(sim.now - 1, `Arrived ${sp.extraH.toFixed(0)} h late (${sp.lateWhy || 'delay'})`);
    }
    tr.arrived = sim.now;
    const poolD = doorsIn[to];
    const doorD = yield* arriveAndDock(tr, to, poolD, gB, nodeLabel(to));
    tr.say(sim.now, 'Unloading at ' + nodeLabel(to));
    const un = sp.unloadPlan ? sp.unloadPlan(doorD, tr) : [];
    const tasks2 = un.map((c) => task(to, { from: 'dock_in:' + doorD.id, to: c.to, load: c.load, desc: c.desc, prio: 2, onDrop: c.onDrop }));
    yield* awaitTasks(tasks2);
    tr.unloadedAt = sim.now;
    if (sp.onUnloaded) sp.onUnloaded(tr);
    const gOut2 = gateOf(to, doorD.door);
    yield* leaveDock(tr, poolD, doorD, gOut2);
    yield* exitBoard(tr, gOut2, rng.u('exit:' + tr.id, 30, 50));
  }
  const fmtQty = (q, unit) => {
    if (q >= 1e6) return (q / 1e6).toFixed(2).replace(/\.?0+$/, '') + 'M ' + unit;
    if (q >= 1e4) return Math.round(q / 1000) + 'k ' + unit;
    return Math.round(q).toLocaleString('en-US') + ' ' + unit;
  };

  // ---------------------------------------------------------------- planned use (from the weekly plan, at standard)
  const bomFor = (sku, nodeKey) => {
    const k = S.SKUS[sku];
    if (!k) throw new Error('unknown SKU ' + sku);
    return (k.bomAt && k.bomAt[nodeKey]) || k.bom || {};
  };
  const lineRate = (lid, sku) => {
    const r = S.LINES[lid].rates && S.LINES[lid].rates[sku];
    if (!r) throw new Error('no rate for ' + sku + ' on line ' + lid);
    return r;
  };
  const planned = {};
  for (const [lid, pl] of Object.entries(S.LINES)) {
    const cal = S.CAL[pl.cal || S.NODES[pl.node].cal];
    let hours = openMinutes(cal, 0, WEEK) / 60 - 1;
    for (const r of pl.runs) {
      const rate = lineRate(lid, r[0]) * S.OEE.mean;
      const cases = r[1] === 'rest' ? Math.max(0, hours * rate) : r[1];
      hours -= cases / rate + 0.8;
      planned[pl.node] = planned[pl.node] || {};
      for (const [m, q] of Object.entries(bomFor(r[0], pl.node))) planned[pl.node][m] = (planned[pl.node][m] || 0) + q * cases;
    }
  }
  LOG.planned = planned;

  // ---------------------------------------------------------------- floor stock at Monday 00:00
  for (const [key, n] of Object.entries(N)) {
    if (n.ext) continue;
    for (const mat of Object.keys(n.stockPiles)) {
      const pol = S.STOCK_POLICY[mat];
      const use = (planned[key] && planned[key][mat]) || 0;
      const wk = (S.COVER_OVERRIDE && S.COVER_OVERRIDE[key + ':' + mat]) ?? (pol ? pol.cover : 1);
      const abs = S.INIT_QTY && S.INIT_QTY[key + ':' + mat];
      n.stocks[mat] = new Stock(n, mat, Math.round(abs ?? use * wk));
      LOG.stocks[n.stocks[mat].key].use = use;
    }
  }
  // supplier depots: decorative stock piles, refilled overnight
  for (const s of layout.sites) if (s.kind === 'supplier') for (const p of s.piles) pileCounter(p.id, p.load || 'load_generic', Math.round(p.slots.length * 0.6));
  // finished goods staging at plants (pallet lists per destination)
  for (const n of Object.values(N)) for (const [dest, piles] of Object.entries(n.fgPiles)) {
    n.fg[dest] = [];
    for (const pid of piles) pileCounter(pid, 'load_cases', 0);
  }
  const fgPile = (n, dest) => { for (const pid of n.fgPiles[dest]) if (LOG.piles[pid].v < pileSlots(pid)) return pid; return n.fgPiles[dest][n.fgPiles[dest].length - 1]; };
  const fgTopPile = (n, dest) => { const ps = n.fgPiles[dest]; for (let i = ps.length - 1; i >= 0; i--) if (LOG.piles[ps[i]].v > 0) return ps[i]; return ps[0]; };

  // warehouses: SKU stock in cases; the racks hold the pallets
  const WH = {};
  for (const [w, def] of Object.entries(S.NODES)) {
    if (def.kind !== 'warehouse') continue;
    const site = siteById[w];
    WH[w] = { key: w, stock: {}, sig: new Signal(), slots: site.rackSlots || [], n: 0 };
    for (const sku of Object.keys(S.SKUS)) WH[w].stock[sku] = (S.DC_STOCK[w] && S.DC_STOCK[w][sku]) || 0;
    LOG.racks[w] = { hist: [0, 0], skuHist: {} };
    for (const sku of Object.keys(S.SKUS)) LOG.racks[w].skuHist[sku] = [0, WH[w].stock[sku]];
    let pal = 0;
    for (const [sku, q] of Object.entries(WH[w].stock)) pal += Math.ceil(q / S.SKUS[sku].perPallet);
    WH[w].n = Math.min(pal, WH[w].slots.length);
    LOG.racks[w].hist = [0, WH[w].n];
    for (const pid of N[w].staging) pileCounter(pid, 'load_cases', 0);
  }
  const whSet = (w, sku, d) => { const W = WH[w]; W.stock[sku] += d; LOG.racks[w].skuHist[sku].push(sim.now, W.stock[sku]); if (d > 0) W.sig.fire(); };
  const rackAdd = (w, d) => { const W = WH[w]; W.n = Math.max(0, Math.min(W.slots.length, W.n + d)); LOG.racks[w].hist.push(sim.now, W.n); };
  const rackPoi = (w, idx) => { const W = WH[w]; return W.slots[Math.max(0, Math.min(W.slots.length - 1, idx))].bay; };

  // ---------------------------------------------------------------- inbound POs this week
  const ordersBook = [];      // every inbound PO, for the MRP views
  let poN = 5100;
  function inboundTruck({ supplier, node, material, qty, arriveAt, po, short, why, whyKind, team, fixedShip, pastDue, dueWas, key, keyShort, sched, callout, title }) {
    const m = S.MATERIALS[material];
    const tripId = 'IN-' + po.replace(/^PO /, '');
    const hours = laneH(supplier, node, tripId);
    const ship = fixedShip != null ? fixedShip : arriveAt - hours * 60;
    const book = { po, supplier, node, material, qty, recv: 0, due: dueWas ?? arriveAt, sched: sched ?? null, shipAt: ship, pastDue: !!pastDue, short };
    ordersBook.push(book);
    const recvQty = short ? qty * short : qty;
    const recvPallets = Math.max(1, Math.round(recvQty / m.perPallet));
    const perPal = recvQty / recvPallets;
    const depot = depotOf(supplier);
    const common = {
      id: tripId, kind: 'inbound', from: depot, laneFrom: supplier, to: node, reefer: !!m.reefer, team, callout,
      title: title || `${m.name} · ${S.SUPPLIERS[supplier].name} → ${nodeLabel(node)}`,
      cargoText: `${exId(po)}: ${fmtQty(recvQty, m.unit)} on ${recvPallets} pallets${short ? ` (ordered ${fmtQty(qty, m.unit)})` : ''}`,
      po, hours, assumed: ['transit ' + Math.round(hours) + ' h', 'truck size', 'PO timing'],
      unloadPlan: () => { const st = stockOf(node, material); return Array.from({ length: recvPallets }, (_, k) => ({ to: st.pickPoi(k + 1), load: m.load, desc: m.name.toLowerCase() + ' pallet', onDrop: () => { st.add(perPal); book.recv += perPal; } })); },
      onUnloaded: (t) => {
        LOG.stocks[stockOf(node, material).key].receipts.push([t.arrived, recvQty, po]);
        if (why) ev(sim.now, why, whyKind || 'warn', node, !!key, keyShort);
      },
    };
    const tr = ship < 60
      ? trip({ ...common, inTransitSince: ship + 40 })
      : trip({ ...common, startAt: Math.max(sim.now, ship - rng.u('appr:' + tripId, 70, 110)),
        loadPlan: () => Array.from({ length: recvPallets }, () => ({ from: 'pile:' + depot + '_stock', load: m.load, desc: m.name.toLowerCase() + ' pallet', onPick: () => pileAdd(depot + '_stock', -1) })) });
    tr.material = material; tr.qty = recvQty;
    book.trip = tr.id;
    return tr;
  }
  // regular buys: each node's deliveries spread over the weekdays
  const slotsFor = (k) => {
    const days = { 1: [2], 2: [0, 3], 3: [0, 2, 4], 4: [0, 1, 3, 4], 5: [0, 1, 2, 3, 4] }[Math.min(5, k)] || [0, 1, 2, 3, 4];
    const out = [];
    if (k <= 5) for (const d of days) out.push(T(d, 9 + (out.length % 2) * 4));
    else for (let i = 0; i < k; i++) out.push(T(i % 5, i < 5 ? 7 : 15));
    return out;
  };
  const issueFor = (type, node, mat, i) => (S.ISSUES || []).find((x) => x.type === type && x.node === node && x.material === mat && x.nth === i);
  for (const [mat, pol] of Object.entries(S.STOCK_POLICY)) {
    for (const [node, k] of Object.entries(pol.perWeek)) {
      if (!k || !N[node] || !N[node].stocks[mat]) continue;
      const use = (planned[node] && planned[node][mat]) || 0;
      if (use <= 0) continue;
      slotsFor(k).forEach((at, i) => {
        const cands = pol.from.filter((x) => S.LANES[x + '>' + node]);
        if (!cands.length) throw new Error('no supplier lane for ' + mat + ' to ' + node);
        const sh = issueFor('short', node, mat, i), lt = issueFor('late', node, mat, i), wt = issueFor('watch', node, mat, i);
        // an issue's supplier, when given, makes that delivery that supplier's truck
        const forced = (sh && sh.supplier) || (lt && lt.supplier) || (wt && wt.supplier);
        if (forced && !S.LANES[forced + '>' + node]) throw new Error(`ISSUES: no lane ${forced}>${node}`);
        const sup = forced || cands[(i + node.length) % cands.length];
        let qty = Math.round((use / k) * rng.u('qty:' + node + mat + i, 0.95, 1.08));
        let arriveAt = at + rng.normal('arr:' + node + mat + i, 0, 40);
        let short = null, why = null, key = false, keyShort = null, callout = null;
        if (sh) { short = sh.fillRate; why = sh.text; key = sh.key !== false; keyShort = sh.short; callout = sh.callout ? { text: sh.callout, kind: 'bad' } : null; }
        if (lt) { arriveAt = at + lt.lateH * 60; why = lt.text; key = lt.key !== false; keyShort = lt.short; callout = lt.callout ? { text: lt.callout, kind: 'bad' } : null; }
        if (wt) { why = wt.text; key = true; keyShort = wt.short; callout = wt.callout ? { text: wt.callout, kind: wt.kind || 'info' } : null; }
        const m = S.MATERIALS[mat];
        const maxQ = pol.pallets * m.perPallet;
        const po = 'PO ' + (++poN);
        let rest = qty, part = 0;
        while (rest > 1) {
          const q = Math.min(rest, maxQ);
          inboundTruck({ supplier: sup, node, material: mat, qty: q, arriveAt: arriveAt + part * 50, sched: at + part * 50, po: part ? po + '-' + (part + 1) : po,
            short, why: part ? null : why, whyKind: wt ? 'info' : 'warn', key: part ? false : key, keyShort, callout: part ? null : callout });
          rest -= q; part++;
        }
      });
    }
  }
  // past-due POs the MRP counts as this week's supply; a what-if may expedite them
  for (const is of (S.ISSUES || []).filter((x) => x.type === 'pastDue')) {
    const ex = WI && (WI.actions || []).find((a) => a.type === 'expedite' && a.issue === is.id);
    const ship = ex ? ex.shipAt : is.shipAt;
    if (ship == null) {
      // no truck this week, but the file still counts it (re-dated into this week)
      ordersBook.push({ po: is.po, supplier: is.supplier, node: is.node, material: is.material, qty: is.qty, recv: 0, due: is.dueWasT ?? T(-14, 8), sched: null, shipAt: null, pastDue: true });
      continue;
    }
    inboundTruck({ supplier: is.supplier, node: is.node, material: is.material, qty: is.qty, po: is.po, pastDue: true, dueWas: is.dueWasT ?? T(-14, 8),
      fixedShip: ship, team: ex ? !!ex.team : false, arriveAt: 0, why: ex ? (ex.text || is.text) : is.text, whyKind: ex ? 'good' : 'warn', key: true,
      keyShort: ex ? (ex.short || is.short) : is.short, callout: { text: ex ? (ex.callout || is.callout) : is.callout, kind: ex ? 'good' : 'bad' } });
  }
  // loads already on the road at Monday 00:00
  (S.CARRY_IN && S.CARRY_IN.inbound || []).forEach(([sup, node, mat, qty, since], i) => {
    const m = S.MATERIALS[mat];
    const po = 'PO ' + (5000 + i);
    const pallets = Math.max(1, Math.ceil(qty / m.perPallet));
    const book = { po, supplier: sup, node, material: mat, qty, recv: 0, due: since + S.LANES[sup + '>' + node] * 60, shipAt: since };
    ordersBook.push(book);
    const tr = trip({ id: 'IN-' + po.slice(3), kind: 'inbound', from: depotOf(sup), laneFrom: sup, to: node, reefer: !!m.reefer,
      title: `${m.name} · ${S.SUPPLIERS[sup].name} → ${nodeLabel(node)}`, cargoText: `${exId(po)}: ${fmtQty(qty, m.unit)} on ${pallets} pallets`,
      inTransitSince: since, hours: S.LANES[sup + '>' + node], po, assumed: ['transit', 'truck size'],
      unloadPlan: () => { const st = stockOf(node, mat); return Array.from({ length: pallets }, (_, k) => ({ to: st.pickPoi(k + 1), load: m.load, desc: m.name.toLowerCase() + ' pallet', onDrop: () => { st.add(qty / pallets); book.recv += qty / pallets; } })); },
      onUnloaded: (t) => LOG.stocks[stockOf(node, mat).key].receipts.push([t.arrived, qty, po]) });
    tr.material = mat; tr.qty = qty;
    book.trip = tr.id;
  });
  (S.CARRY_IN && S.CARRY_IN.transfers || []).forEach(([from, to, lines, since]) => {
    const load = [];
    for (const [sku, q] of lines) { const pp = S.SKUS[sku].perPallet; let left = q; while (left > 0) { const c = Math.min(pp, left); load.push({ sku, cases: c }); left -= c; } }
    const id = 'TO-' + String(++tripN).padStart(3, '0');
    const tr = trip({ id, kind: 'transfer', from, to, title: `Transfer · ${nodeLabel(from)} → ${nodeLabel(to)}`, cargoText: describeLoad(load),
      inTransitSince: since, hours: S.LANES[from + '>' + to], assumed: ['transit ' + S.LANES[from + '>' + to] + ' h', 'load (last week)'],
      unloadPlan: () => unloadTransfer(to, load) });
    tr.load = load;
  });

  // ---------------------------------------------------------------- lines
  const LINES = {};
  const REPLAN = {};          // line -> { at, dest, cal } once a demand event replans it
  for (const s of layout.sites) for (const L of s.lines) {
    const pl = S.LINES[L.id];
    if (!pl) continue;
    const line = { id: L.id, label: L.label, kind: L.kind, node: pl.node, site: s.id, states: [], runs: [], lostMin: 0, lostLog: [], made: {}, splitAcc: {}, prod: [0, 0], prodTotal: 0 };
    LINES[L.id] = line;
    LOG.lines[L.id] = line;
  }
  for (const lid of Object.keys(S.LINES)) if (!LINES[lid]) throw new Error('scenario line ' + lid + ' is not in the layout');
  function setState(line, st, detail = '') {
    const last = line.states[line.states.length - 1];
    if (last && last[1] === st && last[2] === detail) return;
    line.states.push([sim.now, st, detail]);
  }
  function changeoverMin(prevSku, sku) {
    if (!prevSku || prevSku === sku) return 0;
    return S.SKUS[prevSku].family && S.SKUS[prevSku].family === S.SKUS[sku].family ? S.CHANGEOVER.family : S.CHANGEOVER.other;
  }
  function pickDest(line, split) {
    // deterministic pallet-by-pallet split that tracks the target shares
    const keys = Object.keys(split);
    if (keys.length === 1) return keys[0];
    let best = keys[0], bd = -Infinity;
    const tot = keys.reduce((a, k) => a + (line.splitAcc[k] || 0), 0) + 1;
    for (const k of keys) { const deficit = split[k] * tot - (line.splitAcc[k] || 0); if (deficit > bd) { bd = deficit; best = k; } }
    line.splitAcc[best] = (line.splitAcc[best] || 0) + 1;
    return best;
  }
  function* openWork(cal, dt) {
    while (dt > 0.01) {
      if (!openAt(cal, sim.now)) { const t1 = nextOpen(cal, sim.now); if (!isFinite(t1)) return; yield t1 - sim.now; continue; }
      const span = Math.min(dt, windowEnd(cal, sim.now) - sim.now);
      yield span; dt -= span;
    }
  }
  function* lineProc(line) {
    const n = N[line.node];
    const spec = S.LINES[line.id];
    const rr = 'line:' + line.id;
    let cal = S.CAL[spec.cal || n.def.cal];
    let prev = null, runH = 0, lastOpenEnd = -Infinity;
    let nextFail = rng.exp(rr + ':fail', S.BREAKDOWN.mtbfH);
    setState(line, 'off', 'before the week starts');
    for (const run of spec.runs) {
      let [sku, qty, split] = run;
      let remaining = qty === 'rest' ? Infinity : qty;
      const co = changeoverMin(prev, sku);
      prev = sku;
      line.runs.push([sim.now, sku]);
      if (co > 0) {
        let left = co;
        while (left > 0.01) {
          if (!openAt(cal, sim.now)) { setState(line, 'off'); yield nextOpen(cal, sim.now) - sim.now; continue; }
          setState(line, 'changeover', `${S.SKUS[sku].short}: ${co} min changeover`);
          const span = Math.min(left, windowEnd(cal, sim.now) - sim.now);
          yield span; left -= span;
        }
      }
      while (remaining > 0.5) {
        const rp = REPLAN[line.id];
        if (rp && sim.now >= rp.at) { split = rp.dest || split; if (rp.cal) cal = S.CAL[rp.cal]; }
        if (!openAt(cal, sim.now)) {
          const t1 = nextOpen(cal, sim.now);
          if (!isFinite(t1)) { setState(line, 'off', 'week done'); return; }
          setState(line, 'off');
          yield t1 - sim.now;
          if (sim.now - lastOpenEnd > 8 * 60 && S.CHANGEOVER.startup) {
            setState(line, 'changeover', 'start-up after a stop');
            yield S.CHANGEOVER.startup;
          }
          continue;
        }
        const k = S.SKUS[sku];
        const batch = Math.min(remaining, k.perPallet);
        const bom = bomFor(sku, line.node);
        let short = null;
        for (const [m, per] of Object.entries(bom)) {
          const st = n.stocks[m];
          if (!st) continue;               // not drawn at this node: treated as always available
          if (st.v + 1e-6 < per * batch) { short = m; break; }
        }
        if (short) {
          const t0 = sim.now;
          const st = n.stocks[short];
          setState(line, 'starved', `waiting for ${S.MATERIALS[short].name.toLowerCase()}`);
          const fk = line.node + ':' + short;
          if (!LOG.starve[fk]) {
            LOG.starve[fk] = { node: line.node, material: short, first: sim.now, lines: new Set(), minutes: 0 };
            ev(sim.now, `${nodeLabel(line.node)} runs out of ${S.MATERIALS[short].name.toLowerCase()}`, 'bad', line.site, false, `${nodeLabel(line.node)} out of ${S.MATERIALS[short].name.toLowerCase()}`, { starve: fk });
          }
          LOG.starve[fk].lines.add(line.id);
          yield waitAny([st.sig], windowEnd(cal, sim.now) - sim.now);
          const lost = openMinutes(cal, t0, sim.now);
          line.lostMin += lost;
          line.lostLog.push([t0, sim.now, short, lost]);
          LOG.starve[fk].minutes += lost;
          lastOpenEnd = sim.now;
          continue;
        }
        for (const [m, per] of Object.entries(bom)) {
          const st = n.stocks[m];
          if (!st) continue;
          const before = st.pallets();
          st.take(per * batch);
          const feedTo = S.MATERIALS[m].feed === 'in' || S.MATERIALS[m].load === 'load_totes' || S.MATERIALS[m].load === 'load_drums' ? 'line_in:' : 'line_pack:';
          for (let i = 0; i < before - st.pallets(); i++) task(line.node, { from: st.pickPoi(1), to: feedTo + line.id, load: S.MATERIALS[m].load, desc: S.MATERIALS[m].name.toLowerCase() + ' to ' + S.lineShort(line.id).toLowerCase(), prio: 4 });
        }
        let dt = batch / lineRate(line.id, sku) * 60 / Math.max(0.6, Math.min(1.02, rng.logn(rr + ':oee', S.OEE.mean, S.OEE.cv)));
        setState(line, 'run', k.short);
        if (runH + dt / 60 >= nextFail) {
          const before = (nextFail - runH) * 60;
          yield* openWork(cal, before);
          const rep = rng.logn(rr + ':rep', S.BREAKDOWN.repairMin, S.BREAKDOWN.cv);
          const t0 = sim.now;
          setState(line, 'down', 'breakdown: maintenance on the line');
          yield* openWork(cal, rep);
          const lost = openMinutes(cal, t0, sim.now);
          line.lostMin += lost; line.lostLog.push([t0, sim.now, 'breakdown', lost]);
          setState(line, 'run', k.short);
          dt -= before; runH = nextFail;
          nextFail = runH + rng.exp(rr + ':fail', S.BREAKDOWN.mtbfH);
        }
        yield* openWork(cal, dt);
        runH += dt / 60;
        lastOpenEnd = sim.now;
        remaining -= batch;
        // the pallet goes from the end of the line to the staging pile for its destination
        const dest = pickDest(line, split);
        if (!n.fgPiles[dest]) throw new Error(`line ${line.id} ships to ${dest} but ${line.node} has no staging pile for it`);
        const pal = { sku, cases: batch, from: line.id, t: sim.now };
        line.made[sku] = (line.made[sku] || 0) + batch;
        line.prodTotal += batch; line.prod.push(sim.now, line.prodTotal);
        const pid = fgPile(n, dest);
        task(line.node, { from: 'line_out:' + line.id, to: 'pile:' + pid, load: 'load_cases', desc: `${k.short} pallet to staging (${nodeLabel(dest)})`, prio: 4,
          onDrop: () => { n.fg[dest].push(pal); pileAdd(pid, 1); fgAdded(line.node, dest); } });
      }
    }
    setState(line, 'idle', 'plan complete for the week');
  }

  // ---------------------------------------------------------------- transfers: plant -> DC
  const DISP = {};
  const USED = new Set();
  function fgAdded(nodeKey, dest) {
    if (N[nodeKey].fg[dest].length - (DISP[nodeKey + dest] || 0) >= S.DISPATCH.fullTruck) dispatch(nodeKey, dest, S.DISPATCH.fullTruck);
  }
  function dispatch(nodeKey, dest, maxPallets) {
    const n = N[nodeKey];
    const reserved = DISP[nodeKey + dest] || 0;
    const k = Math.min(maxPallets, n.fg[dest].length - reserved);
    if (k <= 0) return null;
    DISP[nodeKey + dest] = reserved + k;
    // per-run state lives here, never on the scenario objects (both runs share them)
    const delay = (S.ISSUES || []).find((x) => x.type === 'transferDelay' && x.lane === nodeKey + '>' + dest && !USED.has(x));
    if (delay) USED.add(delay);
    const load = [];
    const tr = trip({
      id: 'TO-' + String(++tripN).padStart(3, '0'), kind: 'transfer', from: nodeKey, to: dest,
      title: `Transfer · ${nodeLabel(nodeKey)} → ${nodeLabel(dest)}`, cargoText: `${k} pallets of finished cases`,
      extraH: delay ? delay.extraH : 0, lateWhy: delay ? delay.text : null,
      assumed: ['transit ' + S.LANES[nodeKey + '>' + dest] + ' h', 'dispatch rule', 'truck size ' + S.DISPATCH.fullTruck + ' pallets'],
      startAt: sim.now + 15,
      loadPlan: () => Array.from({ length: k }, () => ({ from: 'pile:' + fgTopPile(n, dest), load: 'load_cases', desc: 'pallet onto the truck',
        onPick: () => { const p = n.fg[dest].shift(); if (p) load.push(p); DISP[nodeKey + dest]--; pileAdd(fgTopPile(n, dest), -1); } })),
      unloadPlan: () => unloadTransfer(dest, load),
      onLoaded: (trk) => { trk.cargoText = describeLoad(load); },
    });
    tr.load = load;
    return tr;
  }
  function describeLoad(load) {
    const by = {};
    for (const p of load) by[p.sku] = (by[p.sku] || 0) + p.cases;
    return Object.entries(by).map(([s, c]) => `${Math.round(c).toLocaleString('en-US')} cases ${S.SKUS[s].short}`).join(', ') || 'empty';
  }
  function unloadTransfer(dest, load) {
    if (!WH[dest]) return [];
    return load.map((p, i) => ({ to: rackPoi(dest, WH[dest].n + i), load: 'load_cases', desc: S.SKUS[p.sku].short + ' to the racks',
      onDrop: () => { whSet(dest, p.sku, p.cases); rackAdd(dest, 1); } }));
  }
  for (const nk of Object.keys(N)) {
    if (!Object.keys(N[nk].fgPiles).length) continue;
    sim.process((function* () {
      for (const t of S.DISPATCH.cutoffs) {
        yield Math.max(0, t - sim.now);
        for (const dest of Object.keys(N[nk].fgPiles)) {
          const avail = N[nk].fg[dest].length - (DISP[nk + dest] || 0);
          const pushed = Object.values(REPLAN).some((r) => sim.now >= r.at && r.site === nk && r.dest && r.dest[dest]);
          const last = t >= S.DISPATCH.cutoffs[S.DISPATCH.cutoffs.length - 2];
          if (avail >= (pushed ? 1 : S.DISPATCH.minPallets) || (last && avail > 0)) dispatch(nk, dest, S.DISPATCH.fullTruck);
        }
      }
    })(), 'cutoff:' + nk);
  }

  // ---------------------------------------------------------------- material moves between nodes (what-if 'transfer')
  function materialTransfer(a) {
    const m = S.MATERIALS[a.material];
    const pallets = Math.max(1, Math.ceil(a.qty / m.perPallet));
    const per = a.qty / pallets;
    const id = 'MV-' + String(++tripN).padStart(3, '0');
    const tr = trip({
      id, kind: 'shuttle', from: a.from, to: a.to, team: a.team,
      title: `${m.name} · ${nodeLabel(a.from)} → ${nodeLabel(a.to)}`, cargoText: `${fmtQty(a.qty, m.unit)} on ${pallets} pallets (transfer order)`,
      startAt: a.at, approachMin: 30, assumed: ['transit ' + S.LANES[a.from + '>' + a.to] + ' h', 'a free shuttle truck'],
      callout: a.callout ? { text: a.callout, kind: 'good' } : null,
      loadPlan: () => Array.from({ length: pallets }, () => ({ from: stockOf(a.from, a.material).pickPoi(0), load: m.load, desc: m.name.toLowerCase() + ' pallet for ' + nodeLabel(a.to),
        onPick: () => stockOf(a.from, a.material).take(per) })),
      unloadPlan: () => { const st = stockOf(a.to, a.material); return Array.from({ length: pallets }, (_, k) => ({ to: st.pickPoi(k + 1), load: m.load, desc: m.name.toLowerCase() + ' pallet', onDrop: () => st.add(per) })); },
      onUnloaded: (t) => {
        LOG.stocks[stockOf(a.to, a.material).key].receipts.push([t.arrived, a.qty, 'transfer order']);
        ev(sim.now, a.text || `${m.name} from ${nodeLabel(a.from)} reach ${nodeLabel(a.to)}`, 'good', a.to, true, a.short);
      },
    });
    tr.material = a.material; tr.qty = a.qty;
    return tr;
  }

  // ---------------------------------------------------------------- orders, picking, customer pickups
  const orders = S.ORDERS.map((o) => ({ ...o, known: o.known ?? T(-5, 9) }));
  for (const E of S.EVENTS || []) for (const o of E.orders || []) orders.push({ ...o, known: E.at, event: E.id });
  for (const o of orders) {
    if (!WH[o.wh]) throw new Error('order ' + o.id + ' ships from ' + o.wh + ', which is not a warehouse node');
    if (!openAt(calOf(o.wh), o.due)) throw new Error(`order ${o.id} is due at ${o.due} min when ${o.wh} is closed (check CAL and ORDERS)`);
    o.total = Object.values(o.lines).reduce((a, b) => a + b, 0);
    o.picked = 0; o.shipped = 0; o.staged = []; o.status = 'open'; o.pickedBy = {}; o.late = false;
    LOG.orders.push(o);
  }
  const stageIdx = {};
  function* pickProc(w) {
    const W = WH[w];
    for (;;) {
      const now = sim.now;
      const due = orders.filter((o) => o.wh === w && o.status === 'open' && o.due - S.PICK_LEAD_H * 60 <= now && o.known <= now).sort((a, b) => a.due - b.due);
      let did = false;
      for (const o of due) {
        for (const [sku, q] of Object.entries(o.lines)) {
          const have = o.pickedBy[sku] || 0;
          const left = q - have;
          if (left <= 0.5) continue;
          const take = Math.min(left, W.stock[sku], S.SKUS[sku].perPallet);
          if (take <= 0 || (take < Math.min(left, S.SKUS[sku].perPallet * 0.25) && take < left)) continue;
          whSet(w, sku, -take);
          o.pickedBy[sku] = have + take;
          o.picked += take;
          if (o.stageIdx == null) { stageIdx[w] = (stageIdx[w] || 0) + 1; o.stageIdx = (stageIdx[w] - 1) % N[w].staging.length; }
          const stagePile = N[w].staging[o.stageIdx];
          const pal = { sku, cases: take };
          rackAdd(w, -1);
          task(w, { from: rackPoi(w, W.n), to: 'pile:' + stagePile, load: 'load_cases', desc: `${S.SKUS[sku].short} for ${o.id}`, prio: 4,
            onDrop: () => { o.staged.push(pal); pileAdd(stagePile, 1); W.sig.fire(); } });
          did = true;
          break;
        }
        if (did) break;
      }
      if (did) { yield 0.5; continue; }
      const nextT = Math.min(...orders.filter((o) => o.wh === w && o.status === 'open').map((o) => Math.max(o.known, o.due - S.PICK_LEAD_H * 60)).filter((t) => t > now), now + 120);
      yield waitAny([W.sig], Math.max(1, nextT - now));
    }
  }
  for (const w of Object.keys(WH)) sim.process(pickProc(w), 'pick:' + w);

  // ---------------------------------------------------------------- kitting at a warehouse (optional: S.KITTING)
  // Teams build a kit SKU to order from component cases in the warehouse's own stock, at work tables.
  // Built kits become warehouse stock, so the regular picking stages them for their orders.
  LOG.kitting = { blocked: [], busy: [], built: 0 };
  if (S.KITTING) {
    const K = S.KITTING;
    const W = WH[K.wh];
    const tables = siteById[K.wh].tables;
    let wip = 0;
    const kitsWanted = () => {
      let n = 0;
      for (const o of orders) if (o.wh === K.wh && o.known <= sim.now && o.status === 'open' && o.lines[K.sku]) n += o.lines[K.sku] - (o.pickedBy[K.sku] || 0);
      return n - W.stock[K.sku] - wip;
    };
    for (let k = 1; k <= K.teams; k++) {
      const tbl = tables[(k - 1) % tables.length];
      sim.process((function* () {
        const cal = S.CAL[K.cal];
        let carried = 0, made = 0;
        for (;;) {
          if (!openAt(cal, sim.now)) { const t1 = nextOpen(cal, sim.now); if (!isFinite(t1)) return; yield t1 - sim.now; continue; }
          if (kitsWanted() <= 0) { yield waitAny([W.sig], Math.min(60, windowEnd(cal, sim.now) - sim.now)); continue; }
          const short = Object.entries(K.bom).find(([sku, q]) => W.stock[sku] < q);
          if (short) {
            const t0 = sim.now;
            yield waitAny([W.sig], Math.min(90, windowEnd(cal, sim.now) - sim.now));
            if (sim.now - t0 > 0.5) LOG.kitting.blocked.push([t0, sim.now, short[0], k]);
            continue;
          }
          wip++;
          for (const [sku, q] of Object.entries(K.bom)) { whSet(K.wh, sku, -q); carried += q; }
          if (carried >= (K.casesPerPallet || 60)) {
            carried = 0;
            rackAdd(K.wh, -1);
            task(K.wh, { from: rackPoi(K.wh, W.n), to: 'table_in:' + tbl.id, load: 'load_cases', desc: 'component cases to kit table ' + tbl.id, prio: 3 });
          }
          const t0 = sim.now;
          yield* openWork(cal, K.minutesPerKit * rng.logn('kit:' + k, 1, 0.15));
          LOG.kitting.busy.push([t0, sim.now, k]);
          wip--; made++; LOG.kitting.built++;
          whSet(K.wh, K.sku, 1);
          if (made % (S.SKUS[K.sku].perPallet || 20) === 0) task(K.wh, { from: 'table_out:' + tbl.id, to: rackPoi(K.wh, W.n), load: 'load_cases', desc: 'built kits to the racks', prio: 3, onDrop: () => rackAdd(K.wh, 1) });
        }
      })(), 'kit:' + k);
    }
  }

  const eventOrders = (eid) => orders.filter((x) => x.event === eid);
  for (const o of orders) {
    const h = S.LANES[o.wh + '>' + o.customer];
    if (h == null) throw new Error('no lane ' + o.wh + '>' + o.customer + ' for order ' + o.id);
    sim.process((function* () {
      const startAt = Math.max(o.known, o.due - h * 60 - 25);
      if (startAt > sim.now) yield startAt - sim.now;
      const cs = siteById[o.customer];
      const id = 'CU-' + o.id;
      const e = evidence(o.wh, o.customer);
      const E = o.event ? (S.EVENTS || []).find((x) => x.id === o.event) : null;
      const tr = new Truck({ id, kind: 'pickup', from: o.wh, to: o.customer, order: o.id, title: `${cs.name} pickup · ${o.id}`,
        cargoText: Object.entries(o.lines).map(([s, q]) => `${q.toLocaleString('en-US')} ${S.SKUS[s].short}`).join(', '),
        solid: !!e.solid, laneSrc: e.src || 'A', laneNote: e.note, assumed: ['appointment time', 'order size', `waits up to ${S.MAX_WAIT_H} h`],
        callout: E && E.callout !== false ? { text: `${o.id} · ${E.label || E.short}`, kind: 'info' } : null });
      o.truck = id;
      const gC = gateOf(o.customer);
      const sl = cs.slots[0];
      tr.say(sim.now, `Leaving ${cs.name} for the pickup`);
      tr.stay(sim.now, sim.now + 8, [sl[0], sl[1]], sl[2]);
      yield 8;
      yield* yardDrive(tr, [[sl[0], sl[1]], gC.in, gC.out]);
      const poolW = doorsOut[o.wh];
      const gW = yield* drive(tr, o.customer, o.wh, h, { gateA: gC, nearB: poolW.center, toLabel: nodeLabel(o.wh), team: true });
      const door = yield* arriveAndDock(tr, o.wh, poolW, gW, nodeLabel(o.wh));
      tr.say(sim.now, `Loading ${o.id} at ${nodeLabel(o.wh)}`);
      const giveUp = Math.max(o.due, sim.now) + S.MAX_WAIT_H * 60;
      for (;;) {
        const tasks = [];
        while (o.staged.length) {
          const p = o.staged.shift();
          const sp = N[o.wh].staging[o.stageIdx];
          o.shipped += p.cases;
          tasks.push(task(o.wh, { from: 'pile:' + sp, to: 'dock_in:' + door.id, load: 'load_cases', desc: `${S.SKUS[p.sku].short} for ${o.id}`, prio: 2, onPick: () => pileAdd(sp, -1) }));
        }
        yield* awaitTasks(tasks);
        if (o.shipped >= o.total - 0.5 || sim.now >= giveUp) break;
        tr.say(sim.now, `Waiting for ${Math.round(o.total - o.shipped).toLocaleString('en-US')} more cases`);
        yield waitAny([WH[o.wh].sig], Math.max(1, Math.min(20, giveUp - sim.now)));
      }
      o.shipT = sim.now;
      o.status = o.shipped >= o.total - 0.5 ? 'shipped' : 'short';
      o.shortBy = {};
      for (const [sku, q] of Object.entries(o.lines)) { const miss = q - (o.pickedBy[sku] || 0); if (miss > 0.5) o.shortBy[sku] = Math.round(miss); }
      if (o.status === 'short') {
        tr.say(sim.now, `Leaving ${Math.round(o.total - o.shipped).toLocaleString('en-US')} cases short`);
        const first = E && !USED.has(E);
        if (first) USED.add(E);
        ev(sim.now, first ? `${E.label || E.short} orders start leaving short (${o.id}: ${Math.round(o.total - o.shipped).toLocaleString('en-US')} of ${o.total.toLocaleString('en-US')} cases missing)`
          : `${o.id} (${cs.name}) left ${Math.round(o.total - o.shipped).toLocaleString('en-US')} cases short`, 'bad', o.wh, !!first, first ? `${cap(E.label || E.short)} orders leave short` : null);
      }
      if (E && o.status === 'shipped' && eventOrders(E.id).every((x) => x.status === 'shipped' && x.shipT <= x.due + S.ON_TIME_GRACE_MIN)) {
        ev(sim.now, `All ${eventOrders(E.id).length} ${E.label || E.short} orders ship on time`, 'good', o.wh, true, `All ${E.label || E.short} orders on time`);
      }
      const sm = SEAL_MIN * rng.u('seal:' + id, 0.8, 1.2);
      tr.stay(sim.now, sim.now + sm, [door.pose[0], door.pose[1]], door.pose[2]);
      yield sm;
      const gOut = gateOf(o.wh, door.door);
      yield* leaveDock(tr, poolW, door, gOut);
      const gc = yield* drive(tr, o.wh, o.customer, h, { gateA: gOut, toLabel: cs.name, team: true });
      const sl2 = cs.slots[1] || cs.slots[0];
      yield* yardDrive(tr, [gc.out, gc.in, [sl2[0] - 7, sl2[1]], [sl2[0], sl2[1]]]);
      tr.say(sim.now, `Delivered to ${cs.name}`);
      tr.stay(sim.now, sim.now + 40, [sl2[0], sl2[1]], sl2[2]);
      yield 40;
      tr.gone = sim.now;
    })(), 'order:' + o.id);
  }
  // supplier depots make more overnight
  for (const s of layout.sites) if (s.kind === 'supplier') {
    sim.process((function* () {
      for (let d = 0; d < 7; d++) {
        yield Math.max(0, T(d, 2) - sim.now);
        for (const p of s.piles) { const c = LOG.piles[p.id]; const add = Math.max(0, Math.round(p.slots.length * 0.6) - c.v); if (add) pileAdd(p.id, add); }
      }
    })(), 'sup:' + s.id);
  }

  // ---------------------------------------------------------------- planning pulses (information, not goods)
  const pulse = (t0, dur, from, to, label, kind = 'plan') => LOG.pulses.push({ t0, t1: t0 + dur, from, to, label, kind });
  for (const p of S.PLANNING || []) pulse(...p);
  if (S.PLANNING && S.PLANNING.length) ev(S.PLANNING[0][0], S.PLANNING_NOTE || 'Weekly planning run', 'plan', null);
  for (const E of S.EVENTS || []) {
    sim.process((function* () {
      yield E.at - sim.now;
      ev(sim.now, E.text, E.kind || 'bad', E.site || null, true, E.short);
      for (const p of E.pulses || []) pulse(E.at + p[0], p[1], p[2], p[3], p[4], p[5] || 'event');
      if (E.replan) {
        yield E.replan.after || 0;
        REPLAN[E.replan.line] = { at: sim.now, dest: E.replan.dest, cal: E.replan.cal, site: E.replan.site || (LINES[E.replan.line] && LINES[E.replan.line].node) };
        ev(sim.now, E.replan.text, 'plan', E.replan.site || null);
      }
    })(), 'event:' + E.id);
  }
  if (WI) {
    for (const p of WI.pulses || []) pulse(...p);
    if (WI.note) ev(WI.note.t, WI.note.text, 'good', null, true, WI.note.short);
    for (const a of WI.actions || []) if (a.type === 'transfer') materialTransfer(a);
  }

  // ---------------------------------------------------------------- run
  for (const n of Object.values(N)) addLifts(n);
  for (const line of Object.values(LINES)) sim.process(lineProc(line), 'line:' + line.id);
  sim.run(WEEK + 3 * DAY);

  LOG.week = WEEK;
  LOG.ordersBook = ordersBook;
  finishReplay(LOG, S, { N, LINES, orders, layout, planned, ordersBook });
  return LOG;
}
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);

// =====================================================================================
// replay post-processing: the MRP file view, floor runway, statuses per tick, KPIs, shifts
// =====================================================================================
function finishReplay(LOG, S, ctx) {
  const { N, LINES, orders, layout, planned, ordersBook } = ctx;
  const TH = S.THRESHOLDS;
  const nT = Math.ceil(LOG.week / TICK) + 1;
  LOG.nT = nT;

  // key events: a stock-out becomes a timeline flag only if it stopped lines for a while
  for (const e of LOG.events) if (e.starve) {
    const s = LOG.starve[e.starve];
    e.key = s.minutes >= (TH.keyStarveMin ?? 180);
    e.lines = [...s.lines];
  }
  for (const s of Object.values(LOG.starve)) s.lines = [...s.lines];

  // ---------------- the MRP file view (as of the Monday run) [W pattern]
  // on hand = every node's floor + pooled extra rows (location dropped, holds, 3PL);
  // week-1 receipts = every PO this week at its ordered quantity, plus stale open lines re-dated
  // into this week; weeks of supply = (on hand + week-1 receipts - week-1 demand) / weekly demand
  const files = {};
  for (const [fid, f] of Object.entries(S.MRP_FILES || {})) {
    const mats = new Set();
    for (const nk of f.nodes) for (const m of Object.keys(N[nk].stocks)) mats.add(m);
    for (const mat of mats) {
      if (S.MATERIALS[mat].metric !== 'wos') continue;
      let oh = 0, demand = 0;
      const rows = [];
      for (const nk of f.nodes) {
        const st = LOG.stocks[nk + ':' + mat];
        if (!st) continue;
        oh += st.hist[1];
        rows.push([N[nk].site.short + ' floor', st.hist[1]]);
        demand += (planned[nk] && planned[nk][mat]) || 0;
      }
      for (const x of (S.POOLED_EXTRA && S.POOLED_EXTRA[fid] && S.POOLED_EXTRA[fid][mat]) || []) { oh += x.qty; rows.push([x.what, x.qty]); }
      let wk1 = 0;
      const pos = [];
      for (const b of ordersBook) if (f.nodes.includes(b.node) && b.material === mat) { wk1 += b.qty; pos.push(b); }
      for (const x of (S.STALE_PO && S.STALE_PO[fid] && S.STALE_PO[fid][mat]) || []) { wk1 += x.qty; pos.push({ po: x.po, qty: x.qty, pastDue: true, stale: true, dueWas: x.dueWas, note: x.note }); }
      if (demand <= 0) continue;
      const ow = S.WOS_RULES.openWeeks || 0;
      let open = 0;
      for (const nk of f.nodes) if (S.STOCK_POLICY[mat] && S.STOCK_POLICY[mat].perWeek[nk]) open += ((planned[nk] && planned[nk][mat]) || 0) * ow;
      if (open > 0) { wk1 += open; pos.push({ po: `open POs, weeks 2-${1 + ow}`, qty: open, future: true }); }
      const end1 = oh + wk1 - demand;
      const wos = end1 <= 0 ? 0 : Math.min(S.WOS_RULES.cap, end1 / demand);
      const lt = (S.LEAD_WEEKS && S.LEAD_WEEKS[mat]) || 6;
      files[fid + ':' + mat] = { file: f.name, fid, mat, oh, rows, wk1, pos, demand, end1, wos, reorder: wos <= lt + (S.WOS_RULES.wosMin || 0) && wk1 <= 0, lt };
    }
  }
  LOG.files = files;

  // ---------------- floor runway per tick (weeks): local stock + loaded trucks + the dock schedule
  // (regular POs not loaded yet count at their ordered quantity on their due time; past-due POs
  // only once they are on a truck); later weeks assume the regular buys keep coming
  const truckById = {};
  for (const tr of LOG.trucks) truckById[tr.id] = tr;
  const schedBy = {};
  for (const b of ordersBook) if (b.sched != null) (schedBy[b.node + ':' + b.material] = schedBy[b.node + ':' + b.material] || []).push(b);
  const fileOf = (node) => Object.entries(S.MRP_FILES || {}).find(([, f]) => f.nodes.includes(node));
  const prodCal = {};
  for (const [lid, pl] of Object.entries(S.LINES)) if (!prodCal[pl.node]) prodCal[pl.node] = S.CAL[pl.cal || S.NODES[pl.node].cal];
  const runway = {};
  for (const [key, st] of Object.entries(LOG.stocks)) {
    const m = S.MATERIALS[st.material];
    if (m.metric === 'none') continue;
    const use = st.use || 0;
    if (use <= 0) continue;
    // use happens while the node's lines run: drain at the open-time rate inside this week's
    // calendar, at the weekly average after it
    const lcal = prodCal[st.node] || [[0, WEEK]];
    const openWk = Math.max(1, openMinutes(lcal, 0, WEEK));
    const rOpen = use / openWk, rAvg = use / (7 * 1440);
    const drain = (a, b) => rOpen * openMinutes(lcal, a, Math.min(b, WEEK)) + rAvg * Math.max(0, b - Math.max(a, WEEK));
    const runOutAt = (stock, a, b) => {
      // first time in [a, b] when the drain since a exceeds stock, else null
      if (drain(a, b) < stock) return null;
      let lo = a, hi = b;
      for (let k = 0; k < 30; k++) { const mid = (lo + hi) / 2; if (drain(a, mid) >= stock) hi = mid; else lo = mid; }
      return hi;
    };
    const fo = fileOf(st.node);
    st.fileKey = fo && LOG.files[fo[0] + ':' + st.material] ? fo[0] + ':' + st.material : null;
    const hasRegular = !!(S.STOCK_POLICY[st.material] && S.STOCK_POLICY[st.material].perWeek[st.node]);
    const arr = [];
    for (const tr of LOG.trucks) if ((tr.kind === 'inbound' || tr.kind === 'shuttle') && tr.to === st.node && tr.material === st.material && tr.arrived != null) arr.push([tr.loadedAt ?? -WEEK, tr.unloadedAt ?? tr.arrived, tr.qty]);
    const out = new Float32Array(nT);
    for (let i = 0; i < nT; i++) {
      const t = i * TICK;
      const v = sampleHist(st.hist, t);
      if (v <= Math.max(1e-6, use * 0.02)) { out[i] = 0; continue; }   // a few loose units cannot run a line
      const evs = arr.filter((a) => a[0] <= t && a[1] > t).map((a) => [a[1], a[2]]);
      for (const b of ordersBook) {
        const due = b.sched ?? b.due;           // the slot the floor expects, not when it really comes
        if (b.node !== st.node || b.material !== st.material || b.pastDue || due <= t) continue;
        const tr = truckById[b.trip];
        if (tr && tr.loadedAt != null && tr.loadedAt <= t) continue;
        if (due < WEEK + 6 * 60) evs.push([due, b.qty]);
      }
      if (hasRegular) for (let w = 1; w <= 5; w++) evs.push([w * 7 * 1440 + 6 * 60, use]);
      evs.sort((a, b) => a[0] - b[0]);
      let tt = t, stock = v, runOut = null;
      for (const [te, q] of evs) {
        const ro = runOutAt(stock, tt, te);
        if (ro != null) { runOut = ro; break; }
        stock -= drain(tt, te); stock += q; tt = te;
      }
      if (runOut == null) runOut = Math.min(t + 6 * 7 * 1440, runOutAt(stock, tt, t + 6 * 7 * 1440) ?? Infinity);
      out[i] = Math.max(0, (runOut - t) / (7 * 1440));
    }
    runway[key] = out;
  }
  LOG.runway = runway;

  // ---------------- line states, lost hours
  const lostEv = [];
  for (const line of Object.values(LINES)) for (const [t0, t1, why, lost] of line.lostLog) lostEv.push([t0, t1, lost, line.id, why]);
  LOG.lostEv = lostEv;
  for (const o of orders) {
    o.late = !(o.shipT != null && o.shipT <= o.due + S.ON_TIME_GRACE_MIN && o.status === 'shipped');
  }
  const lineStateAt = (line, t) => { let s = line.states[0]; for (const x of line.states) { if (x[0] <= t) s = x; else break; } return s; };

  // ---------------- zone statuses per tick (0 green, 1 amber, 2 red) with a short label
  const zones = {};
  for (const s of layout.sites) for (const z of s.zones) zones[z.id] = { def: { ...z, site: s.id }, st: new Uint8Array(nT), label: new Array(nT).fill(null), key: new Array(nT).fill(null) };
  const schedFor = (key) => schedBy[key] || [];
  for (let i = 0; i < nT; i++) {
    const t = i * TICK;
    for (const [zid, Z] of Object.entries(zones)) {
      const z = Z.def, nk = z.site;
      let worst = 0, lab = null, labKey = null, labLev = 0, labScore = -1;
      const cand = (lev, score, msg, key) => {
        if (lev > worst) worst = lev;
        if (msg && (lev > labLev || (lev === labLev && score > labScore))) { labLev = lev; labScore = score; lab = msg; labKey = key; }
      };
      if (z.kind === 'stock') {
        for (const [key, st] of Object.entries(LOG.stocks)) {
          if (st.node !== nk) continue;
          const m = S.MATERIALS[st.material];
          if (m.metric === 'hours') {
            // daily-delivered inputs run thin by design: flag them only when a scheduled truck is overdue
            const use = st.use || 0; if (!use) continue;
            let lateH = 0;
            for (const b of schedFor(key)) { const tr = truckById[b.trip]; const at = tr && tr.arrived != null ? tr.arrived : Infinity; if (b.sched < t - TH.lateTruckMin && at > t) lateH = Math.max(lateH, (t - b.sched) / 60); }
            if (!lateH) continue;
            const v = sampleHist(st.hist, t);
            const hrs = v / (use / (5 * 24));
            const s2 = v <= 1 || hrs < TH.hoursRed ? 2 : hrs < TH.hoursAmber ? 1 : 0;
            if (s2) cand(s2, 500 - hrs, `${v <= 1 ? m.name + ' out' : `${m.name}: ${hrs < 1 ? Math.round(hrs * 60) + ' min' : hrs.toFixed(0) + ' h'} left`} · truck ${Math.round(lateH)} h late`, key);
          } else if (runway[key]) {
            const w = runway[key][i];
            const s2 = w < S.WOS_RULES.red ? 2 : w < S.WOS_RULES.amber ? 1 : 0;
            if (s2 === 2) {
              const f = st.fileKey ? LOG.files[st.fileKey] : null;
              const fl = w <= 0 ? 'floor out' : `floor ${w < 1 ? Math.round(w * 7 * 24) + ' h' : w.toFixed(1) + ' wk'}`;
              cand(2, 1000 - w, f ? `${m.name}: file ${f.wos.toFixed(1)} wk · ${fl}` : `${m.name}: ${fl}`, key);
            } else cand(s2, 0, null);
          }
        }
        // an amber stock zone with no label would read as noise: weeks-of-supply amber stays green
        if (worst === 1 && labLev < 1) worst = 0;
      } else if (z.kind === 'work') {
        let longest = 0;
        for (const line of Object.values(LINES)) {
          if (line.node !== nk) continue;
          const s2 = lineStateAt(line, t);
          if (!s2 || (s2[1] !== 'starved' && s2[1] !== 'down')) continue;
          let start = s2[0];
          for (const lg of line.lostLog) if (lg[0] <= t && lg[1] >= t) start = lg[0];
          const w = t - start;
          if (w < TH.stopAmberMin) continue;                       // a stop under 30 min is routine
          const lev = w >= TH.stopRedMin ? 2 : 1;
          if (lev > worst || w > longest) {
            longest = Math.max(longest, w);
            cand(lev, w, `${S.lineShort(line.id)} ${s2[1] === 'down' ? 'down' : 'idle'} ${fmtDur(w)}: ${s2[1] === 'down' ? 'breakdown' : s2[2].replace('waiting for ', 'no ')}`);
          }
        }
      } else if (z.kind === 'kit') {
        // kit build blocked for a component: merge back-to-back blocks into one wait
        let since = null;
        for (const b of LOG.kitting.blocked) if (b[0] <= t && b[1] >= t - 1) since = since == null ? b[0] : Math.min(since, b[0]);
        if (since != null) {
          let changed = true;
          while (changed) { changed = false; for (const b of LOG.kitting.blocked) if (b[1] >= since - 2 && b[0] < since) { since = b[0]; changed = true; } }
          const w = t - since;
          const why = (LOG.kitting.blocked.find((b) => b[0] <= t && b[1] >= t - 1) || [])[2];
          if (w >= TH.stopAmberMin) cand(w >= 6 * 60 ? 2 : 1, w, `Kit build blocked ${fmtDur(w)}: no ${why ? S.SKUS[why].short : 'components'}`);
        }
        const K = S.KITTING;
        if (K) for (const o of orders) if (o.wh === nk && o.lines[K.sku] && o.known <= t && o.due + TH.dcDueAmberMin <= t && (o.shipT == null || o.shipT > t)) cand(2, 9000, `${o.id} waiting for kits`);
      } else if (z.kind === 'dc') {
        for (const o of orders) {
          if (o.wh !== nk || o.known > t) continue;
          if (o.due + TH.dcDueAmberMin <= t && (o.shipT == null || o.shipT > t)) {
            const wait = t - o.due;
            cand(wait > TH.dcDueRedMin ? 2 : 1, wait, `${o.id} truck waiting ${fmtDur(wait)} for missing cases`);
          }
          if (o.status === 'short' && o.shipT <= t && t - o.shipT < 6 * 60) cand(2, 9999, `${o.id} left ${Math.round(o.total - o.shipped).toLocaleString('en-US')} cases short`);
        }
        for (const tr of LOG.trucks) for (const wl of tr.waitLog || []) if (wl[2] === nk && wl[0] <= t && wl[1] >= t && t - wl[0] > TH.doorWaitAmberMin) {
          cand(t - wl[0] > TH.doorWaitRedMin ? 2 : 1, t - wl[0], `${tr.title.split(' · ')[0]} waiting ${fmtDur(t - wl[0])} for a door`);
        }
      }
      Z.st[i] = worst; Z.label[i] = worst ? lab : null; Z.key[i] = worst ? labKey : null;
    }
  }
  LOG.zones = zones;

  // ---------------- KPI series per tick (tiles)
  const shipped = new Float32Array(nT), due = new Float32Array(nT), late = new Uint16Array(nT), lost = new Float32Array(nT), waitH = new Float32Array(nT), waiting = new Uint16Array(nT), stockouts = new Uint16Array(nT);
  const usedStocks = Object.values(LOG.stocks).filter((st) => st.use > 0);
  const waits = [];
  for (const tr of LOG.trucks) for (const wl of tr.waitLog || []) waits.push([wl[0], wl[1]]);
  for (let i = 0; i < nT; i++) {
    const t = i * TICK;
    let sh = 0, du = 0, lt = 0;
    for (const o of orders) {
      if (o.due <= t && o.known <= t) du += o.total;
      if (o.shipT != null && o.shipT <= t) sh += o.shipped;
      if (o.late && o.due + S.ON_TIME_GRACE_MIN <= t && o.known <= t) lt++;
    }
    shipped[i] = sh; due[i] = du; late[i] = lt;
    let ls = 0;
    for (const [a, b, m] of lostEv) if (t > a) ls += t >= b ? m : m * (t - a) / Math.max(1, b - a);
    lost[i] = ls / 60;
    let wh = 0, wn = 0;
    for (const [a, b] of waits) { if (t > a) wh += Math.min(t, b) - a; if (a <= t && b > t) wn++; }
    waitH[i] = wh / 60; waiting[i] = wn;
    let so = 0;
    for (const st of usedStocks) if (sampleHist(st.hist, t) <= Math.max(1e-6, st.use * 0.02)) so++;
    stockouts[i] = so;
  }
  LOG.k = { shipped, due, late, lost, waitH, waiting, stockouts };

  // ---------------- shift strip: 21 shifts from Monday 06:00
  const shifts = [];
  for (let k = 0; k < 21; k++) {
    const a = T(0, 6) + k * 480, b = a + 480;
    let lostM = 0;
    for (const [t0, t1, l] of lostEv) lostM += Math.max(0, Math.min(t1, b) - Math.max(t0, a)) * (l / Math.max(1, t1 - t0));
    const lateN = orders.filter((o) => o.late && o.due >= a && o.due < b).length;
    let redMin = 0;
    for (const z of Object.values(zones)) for (let i = Math.floor(a / TICK); i < Math.min(nT, b / TICK); i++) if (z.st[i] === 2) redMin += TICK;
    let wM = 0;
    for (const [w0, w1] of waits) wM += Math.max(0, Math.min(w1, b) - Math.max(w0, a));
    shifts.push({ k, a, b, lostH: lostM / 60, late: lateN, redMin, waitH: wM / 60, score: lostM / 60 + lateN * 3 + redMin / 60 * 0.08 + wM / 60 * 0.3 });
  }
  LOG.shifts = shifts;
  LOG.lostByLine = {};
  for (const line of Object.values(LINES)) LOG.lostByLine[line.id] = line.lostMin / 60;
}
