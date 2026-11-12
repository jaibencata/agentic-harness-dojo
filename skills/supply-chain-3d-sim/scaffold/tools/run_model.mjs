// Headless run of the week: prints lines, stocks, orders, the MRP view and the key events.
// Usage: node tools/run_model.mjs [--whatif]
import fs from 'fs';
import { runWeek, sampleHist, TICK } from '../web/src/model.js';
import { fmtClock, WEEK, T } from '../web/src/core.js';
import * as S from '../web/src/scenario.js';
const layout = JSON.parse(fs.readFileSync(new URL('../build/layout.json', import.meta.url)));
const whatIf = process.argv.includes('--whatif');
const t0 = Date.now();
const L = runWeek(layout, { whatIf });
console.log(`${whatIf ? 'WHAT-IF' : 'BASELINE'} ran in ${Date.now() - t0} ms · trucks ${L.trucks.length} · lifts ${L.lifts.length} · lift moves ${L.lifts.reduce((a, l) => a + l.segs.length, 0)}`);
console.log('\n== lines (made, lost h)');
for (const line of Object.values(L.lines)) {
  const made = Object.entries(line.made).map(([k, v]) => `${k} ${Math.round(v)}`).join(', ');
  const starve = line.lostLog.filter((x) => x[2] !== 'breakdown').map((x) => `${x[2]} ${fmtClock(x[0])}->${fmtClock(x[1])} (${(x[3] / 60).toFixed(1)}h)`).join('; ');
  console.log(`${line.id.padEnd(3)} lost ${(line.lostMin / 60).toFixed(1).padStart(5)} h | ${made}${starve ? ' | STARVED ' + starve : ''}`);
}
console.log('\n== stocks: pallets at start / min (when) / end, weekly use');
for (const [k, st] of Object.entries(L.stocks)) {
  let mn = Infinity, tmin = 0;
  for (let i = 0; i < st.hist.length; i += 2) if (st.hist[i] <= WEEK && st.hist[i + 1] < mn) { mn = st.hist[i + 1]; tmin = st.hist[i]; }
  const pp = st.perPallet;
  console.log(`${k.padEnd(24)} start ${(st.hist[1] / pp).toFixed(1).padStart(6)} min ${(mn / pp).toFixed(1).padStart(6)} @${fmtClock(tmin)} end ${(sampleHist(st.hist, WEEK) / pp).toFixed(1).padStart(6)} use/wk ${(st.use / pp).toFixed(1)}`);
}
console.log('\n== orders');
for (const o of L.orders) console.log(`${o.id.padEnd(5)} ${o.wh.padEnd(8)} due ${fmtClock(o.due)} ${o.status.padEnd(8)} ship ${o.shipT != null ? fmtClock(o.shipT) : '--'} ${Math.round(o.shipped)}/${o.total} ${o.late ? 'LATE' : ''} ${Object.keys(o.shortBy || {}).length ? JSON.stringify(o.shortBy) : ''}`);
console.log('late', L.orders.filter((o) => o.late).length, 'of', L.orders.length);
console.log('\n== files (MRP view, weeks of supply) vs floor runway at Mon 12:00');
for (const [k, st] of Object.entries(L.stocks)) if (st.fileKey) { const f = L.files[st.fileKey]; const r = L.runway[k]; console.log(`${k.padEnd(24)} file ${f.wos.toFixed(1).padStart(5)} wk · floor ${r ? r[Math.floor(T(0, 12) / TICK)].toFixed(2) : '-'} wk`); }
console.log('\n== key events');
for (const e of L.events) if (e.key) console.log(fmtClock(e.t), e.kind.padEnd(5), e.short, '|', e.text);
console.log('\nline hours lost', (Object.values(L.lines).reduce((a, l) => a + l.lostMin, 0) / 60).toFixed(1), '· truck hours waiting', L.k.waitH[L.nT - 1].toFixed(1));
