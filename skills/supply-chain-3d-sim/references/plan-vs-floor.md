# Plan vs floor: the file view and the floor runway

The most useful thing the page shows is where the client's own planning file says "fine" while a floor runs out. The model computes both views for every stock, and the page shows the disagreement only where it misleads. That happens when the file is at or above the red threshold and the floor is below it.

## Why the file and the floor disagree (look for these in the client's files)

| Mechanism | What the file does | Scenario lever |
|---|---|---|
| Location dropped | Nets every site's stock as one pool, so plant B's stock reads as available to plant A | `MRP_FILES.nodes` with several nodes |
| Holds | Counts QA-hold, quarantined or expired lots as on hand | `POOLED_EXTRA` row "QA hold lot" |
| Off-site stock | Counts 3PL overflow, consignment or supplier-held (vendor-managed) stock | `POOLED_EXTRA` rows |
| Past-due POs | Re-dates them into the current week, as if they will arrive now | `ISSUES` `pastDue`: a truck that comes late, or `shipAt: null` for no truck this week. Either way the file counts it, in both runs. Or `STALE_PO` (an open line, no truck) |
| Short shipments | Keeps the balance open, so it still looks inbound | `STALE_PO` with a note |
| Silenced re-order | Turns RE-ORDER off while any receipt is due in the file | `LEAD_WEEKS`, `WOS_RULES.wosMin`; the stock card shows RE-ORDER on or off |
| Flags only | Shows colours but no quantities, so buyers decide off-file | The `FILES` card facts, buyer pulses |

Use only mechanisms you can point to in the client's files (`W`). If their file doesn't pool, don't pool.

## The file view (`finishReplay`, `files[fid:material]`)

```
on hand     = Σ (floor stock at Monday 00:00 over the file's nodes) + Σ POOLED_EXTRA rows
receipts    = Σ this week's POs at their ordered qty (short and past-due ones included)
              + Σ STALE_PO rows (re-dated into this week)
              + openWeeks × weekly regular buys (later weeks' POs already open in the ERP)
week demand = Σ planned use over the file's nodes (from LINES at standard)
WOS         = max(0, on hand + receipts − week demand) / week demand, capped at WOS_RULES.cap
```

The stock card shows this arithmetic row by row ("How the file gets to 6.9 weeks"), so a viewer can audit it.

## The floor runway (`runway[node:material]`, weeks, per 10-minute tick)

```
start     = this node's stock now (a few loose units count as zero)
receipts  = trucks already loaded and on the road (real quantity, real arrival)
          + the dock schedule: regular POs not loaded yet, at ordered qty, on their scheduled slot
            (once the slot passes without a truck, the floor stops counting it)
          + past-due POs only once they are on a truck
          + later weeks' regular buys (assumed to keep coming)
drain     = the node's weekly use spread over its production calendar (zero when lines are off),
            then the weekly average after this week
runway    = time until stock runs out, in weeks, capped at 6
```

Two rules make it honest:
- **Drain on the calendar, not on a 7-day average.** A 2-shift plant uses its week's materials in 80 hours, and averaging over 168 hours hides a Wednesday stock-out.
- **Count the dock schedule.** A twice-weekly delivery otherwise looks like a stock-out between trucks.

## Colours and thresholds

- Use the file's own colours (`WOS_RULES.amber`, `WOS_RULES.red`), tagged `W` when the client's files define them. Otherwise tag them `A` and say so in the legend.
- Stock zones show red only when some stock's floor runway is under `red`. Weeks-of-supply amber stays green on the board, because an unlabelled amber is noise.
- Materials delivered every day (fresh inputs) use `metric: 'hours'`. They flag only when a scheduled truck is more than `lateTruckMin` overdue: amber under `hoursAmber` hours of cover, red under `hoursRed`.

## Tags, marks and the files panel

- **Marks.** A stock gets a mark (①, ②, ...) if, at any tick of the baseline, its file is at or above `red` while its floor is below `red`. Marks are numbered in node order.
- **One number, three places.** The mark leads the stock zone's badge label ("2.1 ① Can lids: file 6.9 wk · floor out"), the row in the files panel, and the "What matters now" item. Hovering the row draws a dashed leader line to the pile.
- **The tag on the pile appears only while the gap is open**, and only when the badge isn't already carrying the mark. At wide zoom it shrinks to the mark alone.
- **The files panel lists only the gaps.** The other items are summarised as "+ N items with no file-says-fine gap". When the floor is fine and the file looks bad (frequent deliveries), that's not a misleading gap, so it isn't flagged.

## Checking

`node tools/audit.mjs` prints every file-says-fine gap with its start time and duration. Then:
- Each gap must trace to a mechanism in the table above.
- `EXPECT.tags` lists the gaps the story depends on.
- A gap you didn't intend is either a real finding worth keeping (say so) or a sign of a scenario mistake. A common mistake is a cover too low for the delivery cadence.
