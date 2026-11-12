// Audit the week before anyone watches it: the story numbers, the Monday moves compared,
// determinism, badge noise and the scenario's own expectations (S.EXPECT). Exit code 1 when a check fails.
// Usage: node tools/audit.mjs
import fs from 'fs';
import { runWeek, movesOf, sampleHist, TICK } from '../web/src/model.js';
import { fmtClock, T } from '../web/src/core.js';
import * as S from '../web/src/scenario.js';

const layout = JSON.parse(fs.readFileSync(new URL('../build/layout.json', import.meta.url)));
let fail = 0;
const check = (ok, msg) => { console.log((ok ? '  ok   ' : '  FAIL ') + msg); if (!ok) fail++; };
const sig = (L) => JSON.stringify([L.orders.map((o) => [o.id, o.shipT, o.shipped]), L.trucks.map((t) => [t.id, t.arrived]), Object.values(L.lines).map((l) => l.lostMin)]);

const MOVES = movesOf(S);
const B = runWeek(layout, { whatIf: false });
const ML = Object.fromEntries(MOVES.map((mv) => [mv.id, runWeek(layout, { whatIf: true, move: mv })]));
const W = MOVES.length ? ML[MOVES[0].id] : null;        // the default what-if
const B2 = runWeek(layout, { whatIf: false });
const W2 = W ? runWeek(layout, { whatIf: true }) : null;
const lost = (L) => Object.values(L.lines).reduce((a, l) => a + l.lostMin, 0) / 60;
const lateList = (L) => L.orders.filter((o) => o.late).map((o) => o.id + (Object.keys(o.shortBy || {}).length ? '(' + Object.keys(o.shortBy).map((s) => S.SKUS[s].short).join('+') + ')' : ''));

console.log('\n== the week');
for (const [name, L] of [['baseline', B], ['what-if', W]]) {
  if (!L) continue;
  console.log(`${name.padEnd(8)} late ${L.orders.filter((o) => o.late).length}/${L.orders.length} · line h lost ${lost(L).toFixed(0)} · truck h waiting ${L.k.waitH[L.nT - 1].toFixed(0)} · trucks ${L.trucks.length}`);
  console.log('         late: ' + (lateList(L).join(' ') || 'none'));
  console.log('         key moments: ' + L.events.filter((e) => e.key).sort((a, b) => a.t - b.t).map((e) => `${fmtClock(e.t)} ${e.short}`).join(' | '));
}

console.log('\n== Monday moves compared (one move each on top of the baseline; costs assumed)');
const usd = (x) => (x == null ? '-' : '$' + Math.round(x).toLocaleString('en-US'));
console.log(`  ${'baseline'.padEnd(26)} late ${String(lateList(B).length).padStart(2)} · line h lost ${lost(B).toFixed(0).padStart(4)} · cost -`);
for (const mv of MOVES) {
  const L = ML[mv.id];
  console.log(`  ${(mv.id + (mv === S.WHAT_IF ? ' *' : '')).padEnd(26)} late ${String(lateList(L).length).padStart(2)} · line h lost ${lost(L).toFixed(0).padStart(4)} · cost ${usd(mv.costUsd)}`);
}
for (const c of (S.WHAT_IF && S.WHAT_IF.considered) || []) console.log(`  not replayed: ${c.title}`);
if (MOVES.length) console.log('  * the default what-if');

console.log('\n== file says fine, floor runs out (these become ① ② tags)');
const i0 = Math.floor(T(0, 6) / TICK);
for (const [key, st] of Object.entries(B.stocks)) {
  if (!st.fileKey || !B.runway[key]) continue;
  const f = B.files[st.fileKey];
  const rw = B.runway[key];
  let n = 0, first = null;
  for (let i = i0; i < rw.length; i++) if (f.wos >= S.WOS_RULES.red && rw[i] < S.WOS_RULES.red) { n++; if (first == null) first = i; }
  if (n) console.log(`  ${key.padEnd(26)} file ${f.wos.toFixed(1)} wk · floor under ${S.WOS_RULES.red} wk for ${(n * TICK / 60).toFixed(0)} h from ${fmtClock(first * TICK)}`);
}

console.log('\n== badges: share of the week each zone is amber / red, and its labels');
const nT = B.nT - i0;
for (const [zid, z] of Object.entries(B.zones)) {
  let a = 0, r = 0;
  const labs = {};
  for (let i = i0; i < B.nT; i++) {
    if (z.st[i] === 1) a++; else if (z.st[i] === 2) r++;
    if (z.label[i]) { const k = z.st[i] + ' ' + z.label[i].replace(/[\d,.]+ ?(h|min|wk|cases)?/g, '#'); labs[k] = (labs[k] || 0) + 1; }
  }
  const share = (a + r) / nT;
  const top = Object.entries(labs).sort((x, y) => y[1] - x[1]).slice(0, 3).map(([k, v]) => `${k} (${(v * TICK / 60).toFixed(0)} h)`).join('; ');
  console.log(`  ${(z.def.step + ' ' + zid).padEnd(22)} amber ${(a / nT * 100).toFixed(0).padStart(3)}% red ${(r / nT * 100).toFixed(0).padStart(3)}%  ${top}`);
  if (share > 0.6) console.log(`         ^ non-green ${Math.round(share * 100)}% of the week: chronic, so it stops meaning anything. Raise its threshold or fix the scenario.`);
}

console.log('\n== checks');
check(sig(B) === sig(B2), 'same seed, same week: the baseline is identical when run twice (no state leaks between runs)');
if (W) check(sig(W) === sig(W2), 'the default what-if is identical when run twice');
const outcome = (L) => JSON.stringify([L.orders.map((o) => [o.id, o.shipT, o.shipped]), Object.values(L.lines).map((l) => l.lostMin)]);
for (const mv of MOVES) {
  check(outcome(B) !== outcome(ML[mv.id]), `move ${mv.id} changes an order or a line (a new truck alone doesn't count)`);
  // each move must be one a planner could make on Monday: a past-due PO with no truck gone yet, or stock that is there
  const moveT = mv.note.t;      // when the planner decides (validate() requires it)
  for (const a of mv.actions || []) {
    if (a.type === 'expedite') {
      const is = S.ISSUES.find((x) => x.id === a.issue);
      const at = moveT;
      const tr = ML[mv.id].trucks.find((x) => x.po === is.po);
      const start = tr ? (tr.status && tr.status.length ? tr.status[0][0] : tr.departed) : null;     // the truck's first move toward it
      const gone = B.trucks.some((tr) => tr.po === is.po && tr.departed != null && tr.departed < at);
      check(is.type === 'pastDue' && (is.shipAt == null || is.shipAt >= at) && !gone && a.shipAt >= at && (start == null || start >= at), `move ${mv.id}: ${is.po} is past due, and no truck leaves or starts for it before the decision at ${fmtClock(at)}`);
    } else if (a.type === 'transfer') {
      const st = B.stocks[a.from + ':' + a.material];
      const have = st ? sampleHist(st.hist, a.at) : 0;
      check(have >= a.qty && a.at >= moveT, `move ${mv.id}: ${a.from} holds ${Math.round(have)} ${a.material} at ${fmtClock(a.at)}, at least the ${a.qty} moved, after the decision at ${fmtClock(moveT)}`);
    }
  }
}
const keyN = B.events.filter((e) => e.key).length;
check(keyN >= 2 && keyN <= 8, `timeline key moments: ${keyN} in the baseline (2-8 reads well)`);
for (const L of [B, ...Object.values(ML)]) for (const o of L.orders) if (o.status === 'open') check(false, `${o.id} never shipped: its pickup could not finish (calendar or stock)`);
const X = S.EXPECT || {};
if (X.baselineLate) check(lateList(B).length >= X.baselineLate[0] && lateList(B).length <= X.baselineLate[1], `baseline late orders ${lateList(B).length} within ${X.baselineLate.join('-')}`);
if (W && X.whatIfLateMax != null) check(lateList(W).length <= X.whatIfLateMax, `what-if late orders ${lateList(W).length} <= ${X.whatIfLateMax}`);
if (W && X.whatIfLostBelow != null) check(lost(W) < X.whatIfLostBelow, `what-if line hours lost ${lost(W).toFixed(0)} < ${X.whatIfLostBelow}`);
for (const k of X.baselineKeys || []) check(B.events.some((e) => e.key && e.short === k), `baseline shows the key moment "${k}"`);
for (const k of X.whatIfKeys || []) check(W && W.events.some((e) => e.key && e.short === k), `what-if shows the key moment "${k}"`);
for (const k of X.tags || []) {
  const st = B.stocks[k], f = st && st.fileKey && B.files[st.fileKey], rw = B.runway[k];
  check(!!(f && rw && f.wos >= S.WOS_RULES.red && [...rw].slice(i0).some((v) => v < S.WOS_RULES.red)), `${k} shows a file-says-fine gap`);
}
console.log(fail ? `\n${fail} check(s) failed` : '\nall checks passed');
process.exit(fail ? 1 : 0);
