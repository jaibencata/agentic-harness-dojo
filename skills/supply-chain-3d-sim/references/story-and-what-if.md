# The story and the what-if

A simulated week is only worth watching if something specific happens, for a reason the client recognises. After that, one Monday move should change the outcome. The engine is generic; the story is designed, then tuned with the audit until it holds.

## What a good week has

- **One main bottleneck rooted in the materials.** Use a pain the client described, placed where their file says "fine" (see `plan-vs-floor.md`). It must be visible in 3D: a line's stack light goes red, a pile empties, trucks wait.
- **One midweek surprise that makes the bottleneck bite.** Use something they told you happens, such as orders confirmed late, a promo or a program. Tuesday to Wednesday is the right time, so the consequences land Thursday to Saturday.
- **Two or three imperfect inbounds:** a short truck, a late truck, a past-due PO. They make the week realistic and give the next constraint.
- **A quiet rest.** Most lines run and most orders ship. Without that contrast, nothing stands out. Use `tools/audit.mjs` to find a zone that is never green; it is wrong, not dramatic.

Timeline shape: the replay opens Monday 06:00 in daylight. The first problem shows Monday night or Tuesday. The surprise comes Wednesday, the consequences follow, and nothing important happens after Saturday noon.

Size that reads well:
- 20-40 orders and 100-300 trucks;
- warehouse stock covering 1-3 days;
- orders at about 80-95% of what production plus stock can cover;
- 2-8 key moments on the timeline.

## Building blocks in the scenario

| Want | Use |
|---|---|
| A stock that runs out Monday night | `COVER_OVERRIDE['node:material']` (weeks of plan); check the next regular delivery slot in `STOCK_POLICY.perWeek` |
| The file to say "fine" about it | `MRP_FILES` pooling, `POOLED_EXTRA` rows, `STALE_PO`, `WOS_RULES.openWeeks` |
| A truck that comes short or late | `ISSUES` `short` (`fillRate`) or `late` (`lateH`), on the nth delivery |
| A past-due PO that finally lands | `ISSUES` `pastDue` with `shipAt` (or `null` = not this week) |
| A late transfer | `ISSUES` `transferDelay` |
| A regular truck the story needs to point at | `ISSUES` `watch` (key moment + callout) |
| Midweek orders | `EVENTS[].orders` (known at `at`), plus `pulses` through the files panel. Event pulse times are offsets in minutes after `at`, unlike `PLANNING` and `WHAT_IF.pulses`, which are absolute |
| The plan reacting | `EVENTS[].replan: {after, line, dest, cal, site, text}`: `after` minutes later, one line's output goes to `dest` and/or gets an overtime calendar (one line per event) |

## The what-if: Monday moves, compared; one replays

Rules:
- **Each move is one move**, made by a planner or buyer on Monday morning (after the weekly MRP run), with information they had. That means the floor, not hindsight.
- **It must be allowed:**
  - nothing already on a truck changes (an in-transit PO is locked);
  - nothing inside the plant's frozen window changes, if the client has one;
  - stock already on an own floor can move between own sites;
  - a PO not yet loaded can be expedited, at a stated cost.
- **Compare two or three.** `WHAT_IF` is the default move, which the replay plays first. `WHAT_IF.alternatives` lists other moves the model plays (the same fields, each with its own `id`, `chip` and `actions`). `WHAT_IF.considered` lists moves it can't play, each `{title, cost, why}`, where `why` says why it wasn't replayed. Give every move a `cost` in words and, when you have a rate, `costUsd`; both show as assumed. The audit prints one line per move and checks that each is allowed and changes the week.
- **Write `move`, `why`, `lock` and `cost` in plain words, after verifying the result.** `next` names the next constraint.

Implemented action types:
- `transfer`: `{type: 'transfer', from, to, material, qty, at, text, short, callout}`. A shuttle loads from the origin's floor and unloads into the destination's; its arrival is a key moment.
- `expedite`: `{type: 'expedite', issue, shipAt, team, text, short, callout}`. A `pastDue` issue ships earlier; team drivers skip the rest stop.

Others, such as re-sequencing a line, splitting a PO or moving production to another plant, are a few lines each in `model.js`. They should go behind `whatIf &&` so the baseline is untouched.

`watch: {line, event, eventLabel}` puts the main line's lost hours and the event's on-time count side by side in the what-if popover. The popover also computes "Still late with the move: N orders, short on X". If that matches `next`, the story is consistent.

`RESULT: {stock, line, at, move}` feeds the result card: the stock and line the story turns on, the moment the file is read (the MRP run), and the default move in plain words ("Move 144,000 can lids from Plant B on Monday"). Without it, the card falls back to `EXPECT.tags[0]`, `WHAT_IF.watch.line` and `WHAT_IF.title`.

## Tuning loop

1. Run `node tools/audit.mjs`, then read the late list, the key moments, the gaps and the badge shares.
2. Change one knob: the bottleneck cover, an issue's `fillRate` or `lateH`, the warehouse stock, an event order's size or due time, a line's destination split.
3. Repeat until:
   - the baseline has 5-10 late orders, at least half of them because of the main bottleneck;
   - the what-if fixes most of those;
   - what is still late has a different cause (the next constraint).
4. Write `EXPECT` (late ranges, key moments, tags) so later edits can't silently break the story.

For quick sweeps, run variants without touching the file. Save this as `sweep.mjs` in the sim folder and run it with `node sweep.mjs`:
```js
import fs from 'fs';
import { runWeek } from './web/src/model.js';
import * as S0 from './web/src/scenario.js';
const layout = JSON.parse(fs.readFileSync('build/layout.json'));
const S = { ...S0, COVER_OVERRIDE: { ...S0.COVER_OVERRIDE, 'copack:tray': 0.35 },
            DC_STOCK: { ...S0.DC_STOCK, dc_east: { ...S0.DC_STOCK.dc_east, CITRUS12: 2600 } } };
for (const whatIf of [false, true]) {
  const L = runWeek(layout, { whatIf, scenario: S });
  const lost = Object.values(L.lines).reduce((a, l) => a + l.lostMin, 0) / 60;
  console.log(whatIf ? 'what-if' : 'baseline', L.orders.filter((o) => o.late).map((o) => o.id).join(' '), lost.toFixed(0) + ' h lost');
}
```

Check robustness on two or three other seeds (`runWeek(layout, { seed: 12 })`). The story should survive a different seed with somewhat different numbers. If it doesn't, the bottleneck sits on noise, not on a mechanism.

## Anti-patterns

- **Coincidences:** three unrelated suppliers failing on the same day, unless the client said so.
- **A what-if that changes several things,** or one that uses information no one had on Monday.
- **Stating outcomes before the model shows them,** or rounding them up ("fixes everything"). Quote the audit's numbers.
- **Hiding a weak story behind visual noise.** If a zone is red 80% of the week, raise its threshold or fix its numbers instead of letting it shout.
