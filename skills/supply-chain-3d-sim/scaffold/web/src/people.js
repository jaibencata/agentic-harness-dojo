// Shift crews. People are scheduled from the shift calendars: each crew walks in from the parking
// lot 15 minutes before its shift, works at its station, and walks out after. Their cars come and
// go with them. Purely visual: the model does not depend on people.
import { WEEK, Graph, polyLen, roundCorners, dedupe, dist } from './core.js';
import * as S from './scenario.js';

const WALK_IN = 15, WALK_OUT = 12;

function shiftsFrom(cal, len = 480) {
  // split calendar windows into 8 h shifts aligned to 06:00 / 14:00 / 22:00
  const out = [];
  for (const [a, b] of cal) {
    let t = a;
    while (t < b - 1) {
      const rel = ((t - 360) % 480 + 480) % 480;
      const end = Math.min(b, t + (len - rel));
      out.push([t, end]);
      t = end;
    }
  }
  return out;
}

export function buildPeople(layout) {
  const people = [];
  const cars = [];
  let rnd = 12345;
  const r = () => { rnd = (rnd * 1103515245 + 12345) & 0x7fffffff; return rnd / 0x7fffffff; };
  const replanCal = {};
  for (const E of S.EVENTS || []) if (E.replan && E.replan.cal) replanCal[E.replan.line] = E.replan.cal;

  function crew(site, stations, windows, role, variant, lineOf) {
    if (!site.aisle || !site.doors.length || !site.parking.length) return;
    const g = new Graph(site.aisle.nodes, site.aisle.edges);
    const door = site.doors[0];
    const pk = site.parking[0];
    const doorNode = site.aisle.poi['door:' + door.id];
    windows.forEach(([a, b], wi) => {
      const set = (Math.round((a - 360) / 480) % 3 + 3) % 3 === 1 ? 1 : 0;   // swing crews park on odd stalls
      stations.forEach((st, i) => {
        const gp = g.path(doorNode, site.aisle.poi[st.poi]);
        const inner = gp ? g.pts(gp).map((p) => [p[0], p[1]]) : [door.in, st.pos];
        const spots = pk.spots.filter((_, k) => k % 2 === set);
        const hasCar = spots.length && (i % 5 !== 4);
        const spot = hasCar ? spots[(i + wi * 3) % spots.length] : pk.spots[(i * 7) % pk.spots.length];
        const pts = roundCorners(dedupe([[spot[0], spot[1]], pk.door, door.out, door.in, ...inner, st.pos]), 0.8, 2);
        people.push({
          id: `${site.id}-${role.replace(/\W+/g, '')}-${wi}-${i}`, site: site.id, role, variant: variant(i),
          station: st.pos, face: st.face ?? 0, line: lineOf ? lineOf(i) : null, t0: a, t1: b, pts, len: polyLen(pts), stationName: st.name,
        });
        if (hasCar) cars.push({ x: spot[0], z: spot[1], yaw: spot[2], t0: a - WALK_IN - 6, t1: b + WALK_OUT + 4, c: Math.floor(r() * 8) });
      });
    });
  }

  for (const s of layout.sites) {
    const node = S.NODES[s.id];
    if (!node) continue;
    if (node.kind === 'plant' || node.kind === 'comanufacturer') {
      for (const L of s.lines) {
        const spec = S.LINES[L.id];
        if (!spec) continue;
        const cal = S.CAL[replanCal[L.id] || spec.cal || node.cal];
        const sts = L.stations.map((p, i) => ({ pos: p, poi: `st:${L.id}:${i}`, face: p[1] > L.from[1] ? Math.PI / 2 : -Math.PI / 2, name: L.label }));
        crew(s, sts, shiftsFrom(cal), 'Line operator', (i) => (i % 2 ? 'person_plant2' : 'person_plant'), () => L.id);
      }
    }
    if (node.kind === 'warehouse') {
      const outs = s.piles.filter((p) => p.role === 'staging').slice(0, (S.CREW && S.CREW.checkersPerDC) || 2);
      const sts = outs.map((p) => ({ pos: [p.pick[0] - 0.6, p.pick[1] + 1.2], poi: 'pile:' + p.id, face: 0, name: 'Shipping checker' }));
      crew(s, sts, shiftsFrom(S.CAL[node.cal]), 'Shipping checker', () => 'person_wh');
      const K = S.KITTING;
      if (K && K.wh === s.id) {
        // one kitting team per table, at the table's stations
        const per = K.crewPerTable || 2;
        const kts = [];
        s.tables.slice(0, K.teams).forEach((t) => t.stations.slice(0, per).forEach((p, i) => kts.push({ pos: p, poi: `st:${t.id}:${i}`, face: p[1] > (t.rect[1] + t.rect[3]) / 2 ? Math.PI / 2 : -Math.PI / 2, name: 'Kitting table ' + t.id })));
        crew(s, kts, shiftsFrom(S.CAL[K.cal], 510), 'Kitting crew', () => 'person_wh');
      }
    }
  }
  // static cars for office staff at warehouses
  for (const s of layout.sites) {
    if (!S.NODES[s.id] || S.NODES[s.id].kind !== 'warehouse') continue;
    for (const pk of s.parking) pk.spots.forEach((sp, k) => { if (k % 3 === 1) cars.push({ x: sp[0], z: sp[1], yaw: sp[2], t0: -WEEK, t1: 2 * WEEK, c: (k * 5) % 8 }); });
  }
  people.sort((a, b) => a.t0 - b.t0);
  return { people, cars, WALK_IN, WALK_OUT };
}

export function personAt(p, t, out) {
  // false when not on site; else fills out {x, z, yaw, state: 'walk' | 'work'}
  const a = p.t0 - WALK_IN, b = p.t1 + WALK_OUT;
  if (t < a || t > b) return false;
  let f, rev = false;
  if (t < p.t0) { f = (t - a) / WALK_IN; out.state = 'walk'; }
  else if (t <= p.t1) { out.x = p.station[0]; out.z = p.station[1]; out.yaw = p.face; out.state = 'work'; return true; }
  else { f = 1 - (t - p.t1) / WALK_OUT; rev = true; out.state = 'walk'; }
  // a pause in the locker room in the middle of the walk
  const g = f < 0.4 ? f / 0.4 * 0.55 : f < 0.6 ? 0.55 : 0.55 + (f - 0.6) / 0.4 * 0.45;
  const L = p.len * Math.max(0, Math.min(1, g));
  let acc = 0;
  const pts = p.pts;
  for (let i = 1; i < pts.length; i++) {
    const d = dist(pts[i - 1], pts[i]);
    if (acc + d >= L || i === pts.length - 1) {
      const u = d > 0 ? Math.min(1, (L - acc) / d) : 0;
      out.x = pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * u;
      out.z = pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * u;
      const dx = (pts[i][0] - pts[i - 1][0]) * (rev ? -1 : 1), dz = (pts[i][1] - pts[i - 1][1]) * (rev ? -1 : 1);
      out.yaw = Math.atan2(-dz, dx);
      return true;
    }
    acc += d;
  }
  return true;
}
