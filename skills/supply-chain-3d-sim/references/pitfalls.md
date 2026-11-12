# Pitfalls: symptom → cause → fix

Known failure modes. Most are already handled in the scaffold. The note in each entry says what to keep, or what to do when it comes back.

## Layout and assets

| Symptom | Cause | Fix |
|---|---|---|
| `aisle: no reachable aisle for site:poi` | A pile face, line end, station or dock inside can't see an aisle line without crossing an obstacle | Move the pile or line, or add `ai.v(x)` / `ai.h(z)`; check `layout_top.svg` |
| `aisle graph ... disconnected` | An aisle segment is cut by an obstacle (piles touching, a line over an aisle) | Open the SVG at the listed points; keep pile rows on the template pitch |
| Flickering stripes on the ground | Two flat faces at the same height (z-fighting) | Keep the layer table in `board-and-layout.md`; give a new flat its own height |
| Lines or props poke through walls | Line length too long for the building, or a hand-placed prop | Use the `Plant` template's `line_len`; it sizes the building |
| The SVG thumbnail is cut off | macOS `qlmanage` makes square thumbnails | Open the SVG in a browser |
| The EEVEE engine name fails | It differs between Blender versions | The script detects it; keep that check |
| A plant's lines vanish on the page but look fine in the Blender previews | Python and JavaScript round line lengths differently (28.5 → 28 vs 29), so the page asks for a prototype Blender never built | One key, `L.proto`, computed in `layout_lib.line()` and used by both |
| A line draws as a row of benches | Its `kind` has no Blender recipe (falls back to `assembly`) | Add a `LINE_RECIPES` entry; the build prints a WARNING |
| "site X needs a road on its W side" | A `Plant` or `Warehouse` in the first or last column, or a `Depot` last, or an `Endpoint` first | Move it; those templates gate on both sides, east or west |
| The client's page shows the example's buildings | The Blender step was skipped, so an old `world.glb` was bundled | `build_web.py` refuses a GLB older than `layout.json` (keep it); don't copy `build/` with the scaffold |

## Model

| Symptom | Cause | Fix |
|---|---|---|
| The story changes after a rename and nothing errors (an older build) | A typo in a pile's material, a BOM material without a pile, or a delivery to a node without that pile silently made the material "always available" or removed its deliveries | `validate()` now throws a named error for each; never catch and ignore it |
| A past-due PO changes the file between the baseline and the what-if | With `shipAt: null` it was left out of the file in the baseline only | It is booked in the file in both runs (keep it) |
| An order stays `open` forever and its truck never leaves | It was due when its warehouse was closed, so the forklifts never load it | The model now refuses such orders; fix `ORDERS` or `CAL` (Saturday DCs often close at 14:00) |
| A stock-out that the badge never shows | The floor runway drained at the 7-day average hides weekday stock-outs at 2-shift sites | The runway drains on the production calendar (keep it) |
| Daily-delivered inputs amber all week | Thin cover is normal for daily deliveries | `metric: 'hours'`: flag only when a scheduled truck is overdue |
| A twice-weekly material tagged as a gap between its trucks | The runway ignored the dock schedule | Count regular POs at their scheduled slot until it passes (keep it) |
| The late truck is "known" in advance | The book's due date was the actual (late) arrival | The runway uses `sched` (the slot), not `due` |
| The baseline changes after running the what-if | Run state was written onto shared scenario or layout objects (`x._used = true`, `ts.k++`) | Keep per-run state in local `Set`s and `Map`s; `audit.mjs` checks determinism |
| A key moment taken by a 10-minute blip | Every first stock-out was flagged as key | Starvations are key only if they cost ≥ `keyStarveMin` (180) line-minutes |
| On-time rates that look absurdly low | "Late" meant a minute past the appointment | `ON_TIME_GRACE_MIN` (90) |
| Labels like "blocked 4 min" | No minimum duration on a status | `THRESHOLDS.stopAmberMin` (30), and the same for other waits; a stop under 30 min is routine |
| A what-if that fixes almost nothing | A secondary constraint (often a co-packer or kitting step) dominates both runs | Tune the secondary issue down until the main bottleneck owns most of the late orders, and let the secondary one be the next constraint |
| A promo can't be met even with the move | The event is bigger than what can reach the warehouse in time (transit plus dispatch cutoffs) | Size the event against inflow: warehouse stock + production × share − regular orders, before tuning anything else |

## Renderer and UI

| Symptom | Cause | Fix |
|---|---|---|
| The loading overlay never hides | A `display` rule beats the `hidden` attribute | `[hidden]{display:none!important}` (in the template) |
| Boot hangs in a background tab | `requestAnimationFrame` is throttled | Yield with `setTimeout` during boot (in `app.js`) |
| The board spills under the side panels | `controls.maxDistance` capped the computed fit distance | `maxDistance` 2600; fit to the free area with `setViewOffset` |
| The phone view zooms to the wrong place | Phone framing was chosen from the free-area aspect | Choose it from the window (portrait and ≤ 860 px) |
| Badge labels overlap | One placement side; badges centred on their anchor | Number pill on the anchor, four-way placement, site names as soft obstacles |
| The same fact twice (badge text and pile tag) | Tags and labels were independent | The mark leads the badge label; the pile tag hides while the badge carries it |
| Clicking the board does nothing (console TypeError) | `hitTest` read a removed layout feature (`planning.rect` = null) | Guard optional layout parts; test a click after layout changes |
| Lanes invisible | 1 px WebGL lines at overview distance | `Line2` + `LineMaterial` at 2-3 px |
| Key-moment chips cut off | More chips than the row fits | Auto-scroll to the latest chip, edge fades, the wheel scrolls; the worst-shift note hides when the chips need the room |
| Night too dark to read | Hemisphere light at 0 | Floor it around 0.5, lamp and building glow, exposure +0.18 |

## Client trust and sharing (`client-value.md`)

| Symptom | Cause | Fix |
|---|---|---|
| A badge's hours to stock-out disagree with when the line actually stops | The runway drained at the 7-day average | Drain on the production calendar (the scaffold does); the result card's floor hours should match the line's first stop |
| Raw wording (column headers, file codes, "seed") in the what-if or the assumptions | Wording copied verbatim from the client's source documents or from the engine | Write for the client; grep the visible text (verification §5) |
| A WORKBOOKS tag sits over numbers that are assumed | The header carried the mechanism's tag | `src('W')` on the method sentence, `src('A')` on the quantities |
| A planner looks up a PO number and finds nothing | Invented IDs that look real | They read "(example)". Set `CLIENT.idsAreExamples: false` only when the IDs come from the client's files. Keep IDs out of chips and callouts |
| A status line reads as blame | It names a person and what they didn't do | Describe the system: "no alert fires, so nothing prompts a chase" |
| Viewers see an empty scoreboard and miss the point | The result showed only at the end; most tiles read 0 | The result card opens first; a zero tile says why |
| A forwarded screenshot reads as measured data | Nothing on the main view said "simulated" | `#simnote` in the HUD, `#simpill` when the panels are hidden |
| Suppliers and customers unnamed in a 1440-wide screenshot | Minor labels needed camera distance < 1000 | Desktop always names end points; phones keep the red-only rule |
| A badge label covers a supplier's name | Names were only soft obstacles, and new names weren't placed around labels | Tags go first, then names step above or below labels and each other; a name with no free spot hides until the label goes |
| Several callouts pile up at one warehouse | One callout per truck | Callouts step up past names and each other and are dropped when no spot is free. The scaffold doesn't merge them; if trucks of one kind often leave together, merging their callouts into one that lists the orders is a few lines in `ui.js` |
| "Loading…" forever on a firewalled laptop or offline | three.js came from a CDN | `build_web.py` bundles it; the 20 s guard explains a stall |
| The same cover reads in hours on the board and in weeks in the panel | Two formatters with different cut-offs | One rule: hours under a week, weeks above (`fmtWk` and the badge label) |
| Tile notes cut off with an ellipsis | One line only | A two-line clamp and short notes |
| "Why not the other move?" | One move, no cost | `WHAT_IF.alternatives` (simulated) and `considered` (with the reason), costs marked assumed; the replay plays one |
| Nobody can name every late order | Counts only, and the tile stopped naming orders | The result card lists every late order at the end of the week |

## Tooling and environment

| Symptom | Cause | Fix |
|---|---|---|
| `npx esbuild` fails with odd syntax errors | An old node earlier on PATH | `build_web.py` looks for node ≥ 18; set `NODE_DIR` if needed |
| `node tools/audit.mjs` fails with a SyntaxError at `with { type: 'json' }` | Import attributes need Node 20.10+ (or 18.20+) | Run it as `PATH="$NODE_DIR:$PATH" node tools/audit.mjs` |
| `ERR_IMPORT_ATTRIBUTE_MISSING` in Node | A JSON import in ESM needs an attribute | `import x from './a.json' with { type: 'json' }` (esbuild accepts it too) |
| zsh: `echo ====` errors | `=word` expansion in zsh | Quote it: `echo '----'` |
| A backgrounded `cat > file` never finishes | It waits on stdin | Use a heredoc or the Write tool |
| The Write tool refuses an edit | The file changed since it was read | Read it again, then write |
| A published page can't load data | Artifact CSP blocks fetch | Inline the layout and GLB (`build_web.py` does) |
