# Design rules: what makes a replay worth sharing, and what costs trust

Design rules for the people a replay is built for: ops or supply-chain leaders, and planners or buyers. Treat them as strong defaults, not measured behaviour, and check them with your own audience.

## What makes it valuable

- **The file-vs-floor contrast.** "The file says weeks, the floor says hours" is the idea people get first and remember longest. Keep it the centre of every build.
- **The card that shows how the file reaches its number.** It adds up the pooled locations, holds, 3PL rows and re-dated past-due POs line by line. That card is the insight people value most.
- **The before/after.** "N late → M late with one Monday move." It is the part people forward, usually as a screenshot.
- **The information flow as 2D cards with run times.** Plan, MRP, buyers and ERP, each with what it hands to the next.
- **The 3D for time, cause and effect, and memory.** The 3D is best at showing what went wrong and why, and at being remembered. A 2D diagram is best at showing who supplies, makes, stores and buys. Keep the 3D for what only it does.

## What costs trust

Small slips cost the most: a planner who spots one mismatch distrusts the rest. Each slip below has a fix in the scaffold and a check in `verification.md` §5.

| Slip | Why it costs trust | The rule now |
|---|---|---|
| A runway badge that disagrees with the stock-out it predicts | The number the story rests on looks wrong | Drain on the production calendar, so the badge, the card and the result agree |
| A workbook tag over assumed quantities | The method came from the files, the numbers didn't | `W` on the method sentence, `A` on the quantities |
| Invented PO numbers that look real | A planner looks one up and finds nothing | Invented IDs read "(example)"; real IDs come only from the client's files |
| Words copied verbatim from the client's source documents (column headers, file codes) or from the engine ("seed") in client text | It reads as raw input or an engine detail, not as their operation | Grep the visible text before publishing |
| Status text next to a named person that reads as blame | People defend themselves instead of reading on | Describe the system: "no alert fires, so nothing prompts a chase" |
| The same cover in hours on the board and in weeks in a panel | The reader converts and doubts | One rule: hours under a week, weeks above |
| Events that look measured | Nothing on the main view says "simulated" | A permanent banner: "Simulated week · events assumed · logic from your files" |

## What makes it hard to understand

- **Opening on an empty scoreboard, with the result only at the end.** Open on a result card built from the run's own numbers. A tile that reads zero says why.
- **Unnamed ends.** Suppliers and customers go unnamed at common desktop sizes, and the lanes are off. Name every end point on desktop and draw the confirmed lanes thin.
- **No list of late orders.** People should be able to name every late order. The end of the week lists them: order, customer, due time, and what each was short of.
- **Too much on one screen:** many regions, step codes, product jargon and scenery. The scaffold doesn't fix this yet. Use the client's own words, and keep labels for problems only (non-negotiable 4).

## How it gets shared

- **A live screen-share works best.** You narrate, so jargon and missing context stop mattering.
- **A still of the result** for email or slides. `tools/snapshot.mjs` saves one PNG of the end-of-week board with the result card.
- **The link only after the client agrees** that their data can sit on the host. Expect a security review. The decision belongs to whoever owns the relationship with the client, not to the build.
- **The file must open offline and behind firewalls.** three.js is bundled, and a 20-second guard explains a stall.
- **Not tested yet:** corporate mail filters (they often quarantine HTML attachments), older Windows laptops, locked-down browsers and iPhone Safari.

## What people ask for next

1. **A real past week from their own data**, ending in dollars.
2. **The moves a planner would compare**, each priced. The what-if compares 2–3 allowed moves with assumed costs, and replays one.
3. **Their own network shape.** A plant board doesn't fit every client; see the roadmap.

## Roadmap (not built)

- **New templates for other network shapes:**
  - multi-site retail: many small sites and a site × day heat grid, where a failure is an item that is unavailable or substituted;
  - a cold-chain network: temperature-controlled stock per site over several weeks, expiry and lots, and cut-off → pack → carrier;
  - an import business on a longer clock: the ocean leg, 3PL and marketplace stock, a longer replay, and air vs ocean moves.
- **Build on a real past week or peak from the client's data,** instead of invented events. That needs data access and a confidentiality decision first (`intake-and-fact-ledger.md`).
