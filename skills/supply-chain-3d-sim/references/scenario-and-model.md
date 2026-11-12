# Scenario and model

`web/src/scenario.js` holds every number and every sentence about the client. `web/src/model.js` is a generic discrete-event model that plays the week from it. Call it as `runWeek(layout, { whatIf, scenario, seed })`; the call returns a log, and the renderer only reads that log.

Time is in minutes from Monday 00:00 (`T(d, h, m)` from `core.js`). Material quantities are in the material's unit; finished goods are in cases.

## How the scenario and the layout connect

The scenario never names piles directly. It couples to the layout through four kinds of id:

| Scenario id | Must match in the layout |
|---|---|
| A node id (`NODES` key) | A `Plant` or `Warehouse` site id |
| A material id (`MATERIALS` key) | The `material` of a stock pile at each node that uses or receives it |
| A destination (`LINES[...].runs` split, `fg` piles) | A finished-goods pile with that `dest` at the shipping plant |
| A line id (`LINES` key) | A line in the layout |

Supplier depots and customer end points are sites but not nodes.

`validate(S, layout)` runs first in every `runWeek` and throws `scenario/layout mismatch: ...` with the bad id. It checks:
- every node has a non-compact site, and every pile's material is known;
- every finished-goods pile's destination is a node, every line's node is known, and every SKU it runs has a rate;
- every BOM material has a pile at the line's node (or use `bomAt.<node>` to drop it there);
- every split destination has a staging pile;
- every `STOCK_POLICY.perWeek` node has a pile for that material;
- every supplier's depot exists, and every node an MRP file nets exists;
- every issue's node, material and supplier exist;
- event replans name a real line and calendar;
- every order's customer is an end point, its warehouse is a node, and its SKUs are known;
- the kitting configuration is complete.

These are exactly the typos that used to fail silently. A misspelled pile material simply removed a shortage from the story.

## Scenario fields

| Field | Shape | Notes |
|---|---|---|
| `CLIENT` | from `config/client.json` | name, short, title, tagline, brand colours, source-tag labels and notes |
| `SEED` | int | Change it to test robustness, not to rescue a broken story |
| `STEPS` | `['1 Procure', '2 Plan', ...]` | The client's process steps; `STEPS[1]` names the files panel |
| `SKUS` | `{id: {name, short, perPallet, family, color, bom: {material: perCase}, bomAt?: {node: bom}}}` | `family` drives changeover length; `color` is the product on the belts. A kit SKU needs no `bom` (see `KITTING`) |
| `MATERIALS` | `{id: {name, unit, perPallet, load, metric, feed?, reefer?}}` | `load` = Blender prototype; `metric`: `'wos'`, `'hours'` (daily-delivered: flags only when a truck is overdue), `'none'`; `feed: 'in'` delivers to the line start (totes and drums do that by default); `reefer: true` draws a refrigerated trailer |
| `NODES` | `{siteId: {kind, cal, lifts}}` | One node per `Plant` or `Warehouse` site. `kind`: `plant`, `comanufacturer`, `warehouse`; `cal`: when its docks and forklifts work |
| `SUPPLIERS` | `{id: {name, depot}}` | Several suppliers can share a depot site |
| `CAL` | `{name: [[start, end], ...]}` | Shift calendars. `CAL.supplier` (depot loading hours) is optional; depots default to always open |
| `LINES` | `{lineId: {node, cal, rates: {sku: casesPerHour}, runs: [[sku, qty or 'rest', {dest: share}]]}}` | Runs execute in order; the destination shares split pallets deterministically |
| `OEE`, `BREAKDOWN`, `CHANGEOVER` | `{mean, cv}`, `{mtbfH, repairMin, cv}`, `{family, other, startup}` | Global: one value for every line, applied per line with its own random stream |
| `lineShort(id)` | function | How a line is named on badges ("Line 3") |
| `LANES` | `{'from>to': hours}` | Door to door; supplier ids for inbound lanes, node ids otherwise; every truck needs one |
| `TEAM_OVER_H`, `REST_OVER_H`, `REST_H` | hours | Solo drivers on middle-length lanes rest at a layby; long lanes run teams |
| `LANE_EVIDENCE` | `{'from>to' or 'supplier': {solid, src, note}}` | Solid lanes are confirmed by the materials; dashed ones are not |
| `STOCK_POLICY` | `{material: {cover, perWeek: {node: n}, from: [supplierIds], pallets}}` | Monday floor stock (weeks of that node's plan) and regular deliveries (slots below) |
| `COVER_OVERRIDE`, `INIT_QTY` | `{'node:material': weeks}`, `{'node:material': qty}` | Where the story starts |
| `LEAD_WEEKS` | `{material: weeks}` | Drives the file's RE-ORDER flag, shown on the stock card |
| `ISSUES` | list (see below) | Imperfect inbounds |
| `CARRY_IN` | `{inbound: [[sup, node, mat, qty, leftAt]], transfers: [[from, to, [[sku, cases]], leftAt]]}` | Loads already on the road at Monday 00:00, so the roads aren't empty at the start |
| `MRP_FILES` | `{fid: {name, nodes}}` | Which nodes each planning file nets together |
| `POOLED_EXTRA`, `STALE_PO` | `{fid: {material: [{what, qty}]}}`, `{fid: {material: [{po, qty, dueWas, note}]}}` | What the file counts that the floor can't use |
| `WOS_RULES` | `{amber, red, cap, wosMin, openWeeks}` | The files' own colours. `openWeeks` = later weeks' regular POs already open, which the file counts too |
| `DC_STOCK` | `{dc: {sku: cases}}` | Warehouse stock at Monday 00:00 |
| `ORDERS` | `[{id, customer, wh, due, lines: {sku: cases}, known?}]` | Customer pickups. An order due while its warehouse is closed is refused |
| `PICK_LEAD_H`, `MAX_WAIT_H`, `ON_TIME_GRACE_MIN` | numbers | Staging lead; how long a truck waits before leaving short; the late definition |
| `EVENTS` | see below | Midweek demand events |
| `PLANNING`, `PLANNING_NOTE` | `[[t, minutes, from, to, label, kind]]` | The regular planning cycle as pulses, with **absolute** times. `to: 'site:<id>'` rings a site on the board; `kind`: `plan`, `to` (transfer orders), `event`, `move` |
| `DISPATCH` | `{fullTruck, cutoffs, minPallets}` | A plant ships a destination's pallets when `fullTruck` wait. At each cutoff it ships them if at least `minPallets` wait, or any amount at the last two cutoffs or once a replan pushes that destination |
| `WHAT_IF` | `{id, title, move, why, lock, cost, actions, pulses, note, watch, next, chip}` | One planner move (see `story-and-what-if.md`). Its `pulses` use absolute times |
| `KITTING` (optional) | `{wh, sku, bom: {componentSku: cases}, teams, cal, minutesPerKit, crewPerTable?, casesPerPallet?}` | Built-in kitting at a warehouse (see below) |
| `EXPECT` | `{baselineLate, whatIfLateMax, whatIfLostBelow, baselineKeys, whatIfKeys, tags}` | `tools/audit.mjs` fails when the story breaks |
| `FILES` | `[{id, fid?, title, role, idle, input?, facts}]` | The 2D panel, in display order; `fid` cards show file-vs-floor rows |
| `SITE_FACTS`, `LINE_FACTS` | `{id: {role, facts: [[tag, text]], tag?}}`, `{lineId: [[tag, text]]}` | Card text with source tags; `tag` overrides the site label's subtitle |
| `THRESHOLDS` | `{stopAmberMin, stopRedMin, dcDueAmberMin, dcDueRedMin, doorWaitAmberMin, doorWaitRedMin, hoursAmber, hoursRed, lateTruckMin, keyStarveMin?}` | Badge thresholds. `keyStarveMin` (default 180) is the line-minutes a stock-out must cost to become a timeline key moment |
| `CREW`, `ASSUMPTIONS`, `ZONE_PRIORITY?` | — | Checkers per DC; the assumptions panel by step; tie-break order for badges |

### When regular deliveries arrive

`perWeek` delivery slots per node and material:

| perWeek | Slots |
|---|---|
| 1 | Wed 09:00 |
| 2 | Mon 09:00, Thu 13:00 |
| 3 | Mon 09:00, Wed 13:00, Fri 09:00 |
| 4 | Mon 09:00, Tue 13:00, Thu 09:00, Fri 13:00 |
| 5 | Mon-Fri, alternating 09:00 and 13:00 |
| more | 07:00 and 15:00 slots across the weekdays |

Each delivery is the week's planned use divided by `perWeek`, times a random 0.95-1.08. It arrives at its slot with ±40 minutes of noise, split into trucks of `pallets` that come 50 minutes apart. With several suppliers in `from`, the deliveries rotate between them. An issue's `supplier` forces that supplier for its delivery.

### ISSUES

| `type` | Fields | Effect |
|---|---|---|
| `short` | `supplier?, node, material, nth, fillRate, text, short, callout?, key?` | The nth regular delivery (0-based, in the slot order above) arrives at `fillRate` |
| `late` | `... nth, lateH` | It arrives `lateH` after its slot. Once the slot passes, the floor stops counting it |
| `pastDue` | `id, supplier, node, material, qty, po, shipAt, text, short, callout` | An extra PO the file counts as this week's supply (re-dated) in both runs. `shipAt: null` means no truck this week. A `WHAT_IF` action `{type: 'expedite', issue, shipAt, team}` can ship it earlier |
| `transferDelay` | `lane: 'plant>dc', extraH, text` | The first transfer on that lane arrives late |
| `watch` | `node, material, nth, text, short, callout` | No change: marks a regular truck as a key moment with a callout |

### EVENTS

```js
{ id, label, at, kind, site, text, short,
  orders: [{ id, customer, wh, due, lines }],          // known at `at`
  replan: { after, line, dest, cal, site, text },       // `after` minutes later: one line's output to `dest`, optional calendar
  pulses: [[offset, minutes, from, to, label, kind]] }  // offsets in minutes AFTER `at` (not absolute times)
```

`label` names the event's orders in texts ("promo orders leave short", "All 3 promo orders ship on time").

## The process library (model.js)

- **Forklifts.** Each node has a task queue. A task is `{from: poi, to: poi, load, desc, prio, onPick, onDrop}`. Lifts work the node's calendar, take tasks by priority, then by age, and drive on the aisle graph. Everything that touches a pallet goes through `task()`: unloading, line feeding, staging, loading.
- **Trucks.** `trip(spec)` approaches, docks (a gate check-in, then a yard slot while all doors are busy), loads with tasks, seals, drives (rest or team rules), docks, unloads, and exits the board. `spec.loadPlan` and `unloadPlan` return pallet tasks; their callbacks move stock. Customer pickups are a separate generator per order.
- **Regular buys.** The slots above. Each delivery is a PO in `ordersBook`, which the file view reads.
- **Lines.** For each pallet-sized batch:
  1. check the BOM against the node's stock;
  2. if a material is short, set `starved` and wait on that stock's signal (the lost minutes are logged);
  3. otherwise take the materials, feed them with forklift tasks, run at rate × OEE, roll for breakdowns, and send the pallet to the staging pile for its destination.
  Changeovers and start-ups use open calendar time.
- **Dispatch.** The `DISPATCH` rules above.
- **Warehouses** pick by due time `PICK_LEAD_H` ahead into staging piles. The pickup truck loads what is staged, waits up to `MAX_WAIT_H` for the rest, then leaves (complete or short).
- **Kitting** (optional). `KITTING` teams build `sku` at the warehouse's work tables from component cases in the warehouse's stock, only as many as open orders still need. Built kits become stock that the normal picking stages. A blocked build is logged and drives a `kit` zone ("Kit build blocked 2.5 h: no citrus cans", "CL-1 waiting for kits"). Requirements:
  - the layout gives that warehouse tables: `Warehouse(..., work_tables=n, kit_step='4.3')`;
  - `people.js` puts `crewPerTable` people at each table during `cal`.
- **Information.** Pulses are timed messages between file cards and sites. Events add orders, a replan and pulses.
- **What-if actions:** `transfer` (a material moves between nodes on a shuttle, and its arrival is a key moment) and `expedite` (a past-due PO ships earlier, optionally with team drivers).

## Adding a process the client has (repack, QA hold, rework, cross-dock)

Use the kitting module in `model.js` as the worked example. It touches every layer:

1. **Layout.** Give the work a place.
   - Tables come from the `table(s, tid, kind, x0, z0, x1, z1, aisles, crew_side, n_each)` helper in `layout_lib.py`, which adds stations and `table_in` / `table_out` points.
   - Call it inside a template's `build()` before `ai.build()`. `Warehouse` does this for `work_tables`; for a plant, subclass `Plant` or add a parameter.
   - Add a zone with a new kind so the badge has a home.
2. **Scenario.** Add the materials and SKUs, a calendar, a crew size and the rates. Tag them all.
3. **Model.** Write one generator per station, in the style of the kitting loop:
   1. wait for the calendar;
   2. find work, and if there is none, wait on a signal;
   3. check the inputs, and if one is short, wait on its signal and log the blocked span;
   4. take the inputs and create forklift tasks to the station;
   5. `yield* openWork(cal, minutes × rng.logn('<name>:' + k, 1, cv))`;
   6. put the output into a stock, a warehouse or a pile counter, then fire signals.
4. **Replay.** In `finishReplay`, add the zone kind's status and label rule (copy the `kit` branch). Add a KPI array to `LOG.k` if it deserves a tile.
5. **People.** Add crews for the stations in `people.js` (copy the kitting block).
6. **UI.** Add help text for the zone kind (`ZONE_HELP` in `ui.js`), and card text if the station can be selected.

Keep each new process honest: it waits on signals rather than polling every minute, it logs its blocked spans, and it draws from its own named random stream.

## The log contract (what the renderer reads)

| Key | Contents |
|---|---|
| `trucks[]` | `id, kind (inbound, transfer, shuttle, pickup), from, to, reefer, title, cargoText, segs [{t0, t1, pts, rev, ease}` or `{t0, t1, at, yaw}], status [[t, text]], loadedAt, departed, arrived, unloadedAt, gone, waitLog, callout, solid, laneNote` |
| `lifts[]` | `id, node, segs (with carry = load prototype), tasks [[t0, t1, desc]]` |
| `stocks{node:mat}` | `hist [t, v, ...], piles, perPallet, load, receipts, use, fileKey` |
| `piles{id}` / `racks{site}` | Pallet counters with `hist`; racks also have `skuHist` |
| `lines{id}` | `states [[t, state, detail]], runs [[t, sku]], lostLog [[t0, t1, why, minutes]], prod [t, total, ...]` |
| `pulses[]`, `events[]` | Information messages; events have `key` and `short` for the timeline |
| `orders[]` | `due, known, status, shipT, shipped, total, shortBy, pickedBy, late, event` |
| `zones{id}` | Per 10-minute tick: `st` (0, 1, 2), `label`, `key` (the stock a label is about) |
| `files`, `runway` | The file view per `fid:material` (with `reorder`); floor weeks per tick per `node:material` |
| `k` | KPI arrays per tick: `shipped, due, late, lost, waitH, waiting, stockouts` |
| `kitting`, `shifts`, `nT` | Kitting `blocked` and `busy` spans and `built`; 21 shift summaries; the tick count |

## Determinism (the audit checks the result)

- **Every random draw names its stream:** `rng.u('qty:' + node + mat + i, a, b)`, `rng.logn('line:' + id + ':oee', ...)`. Never call `Math.random` in the model. A new process gets new names, so it doesn't shift other processes' draws.
- **Per-run state lives in local variables** (`USED`, `REST_SLOT`, `DISP`), never on `S.*` or `layout.*` objects. Both runs share those objects; a flag left on them leaks from the baseline into the what-if.
- **Same seed, same result:** the baseline run twice gives identical trucks, orders and losses.

## Performance

The example has about 115 trucks, 21 forklifts and 13,000 pallet moves, and runs in about 0.25 s, in Node or the browser. Keep a week under about 1.5 s: the baseline runs before first paint, and the what-if runs 400 ms after. A profile usually points at `filter()` or `find()` calls inside per-tick loops in `finishReplay`; index those by node first.
