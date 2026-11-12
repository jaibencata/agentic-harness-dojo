# Verification checklist

Don't describe the page to the user until this list is green. Collect evidence for every claim (numbers from the audit, screenshots from the browser), and report what you could not check.

## 1. Headless (minutes)

- [ ] `python3 tools/layout.py`: every site builds (an aisle error stops the build) and `build/layout_top.svg` reads left to right.
- [ ] `node tools/audit.mjs` exits 0. Then read each section:
  - **the week:** every late order has a reason you can say in one sentence;
  - **gaps:** each file-says-fine gap traces to a mechanism in the client's files;
  - **badges:** no zone is non-green for most of the week, and no label shows trivial durations ("3 min");
  - **checks:** determinism, the what-if changes the week, 2-8 key moments, no order stuck open, `EXPECT` met.
- [ ] `node tools/run_model.mjs --whatif`: the move shows up (the truck, the key moment) and its effect matches the `WHAT_IF` text.
- [ ] Optional: two other seeds give the same story with somewhat different numbers.

## 2. Assets

- [ ] The Blender build prints the GLB size (under about 5 MB) and triangle count.
- [ ] You looked at all four previews (`assets-blender.md` lists what to check in each).

## 3. Build

- [ ] `python3 tools/build_web.py` prints the page size (under 15 MB) and reports no unfilled placeholders.

## 4. Browser (serve over HTTP; use `dist/dev.html`)

Set the window size, reload, wait for `SIM_STATE.ui`, then `SIM_API.play(false); SIM_API.seek(SIM_API.T(1, 10))` to a story moment (the first red badge, the event, the what-if's success).

- [ ] **1440×900:**
  - the board fits between the panels; site names are readable;
  - badges don't overlap; the red labels carry their ① marks;
  - "What matters now" has 3 items or fewer; the files rows show the gaps;
  - the tiles make sense for that moment; the chips row scrolls to the latest chip.
- [ ] **1024×768:** the columns narrow, the board still fits, and labels don't collide.
- [ ] **375×812 (phone):**
  - `document.documentElement.scrollWidth === innerWidth` (no sideways scroll);
  - tiles four across, one focus item, red labels only (wrapped);
  - the Files button opens the sheet; the chips scroll.
- [ ] **Night** (for example Tue 02:00): readable, with lamps and building glow on.
- [ ] **What-if:**
  - open the popover and press "Replay the week with this move" (or `SIM_API.scenario('whatif')`, which refreshes the panels the same way);
  - the scenario chip changes, and the flags and chips switch to the what-if's key moments;
  - the tiles show the baseline under each value;
  - the popover's numbers equal the audit's.
- [ ] **Interactions:**
  - click a site: its card opens and its lanes draw;
  - click a truck (card and ring), a stock pile (card with the file arithmetic), a line, a badge;
  - hover a files row: the dashed leader line reaches the pile;
  - legend → "Show every lane"; Escape closes; H hides the panels.
- [ ] **Console:** no errors. `SIM_STATE.perf` (update + render + ui) stays under about 16 ms per frame on a desktop.
- [ ] **`dist/csp_test.html`:** it loads, both weeks run (`SIM_STATE.logs.whatif` exists), and there are no CSP violations in the console.

### Browser-check gotchas
- **Screenshots of a hidden or background pane can be stale** (`requestAnimationFrame` is throttled). Confirm state with `SIM_STATE` and the DOM, not only the picture. `SIM_STATE.ui.frame(SIM_STATE.t)` forces one UI redraw before you read the DOM.
- **The pane may reset an emulated viewport** when its width changes. Set the size again before each screenshot.
- **Region zoom may not be available.** Read overlay text from the DOM (`#ov .badge`) instead.

## 5. Client-value checks (what costs client trust; see `client-value.md`)

Run these on `dist/dev.html` at 1440×900 unless a size is given.
- [ ] **No build words in client text.** Open the result card, the what-if, the legend and the assumptions in turn. `document.body.innerText` must not match `/\bseed\b/i`. Also read the files-panel status lines for wording that reads as blame next to people.
- [ ] **Simulated, on every main view.** `#simnote` reads "Simulated week · events assumed · logic from your files" at open and in a main-view screenshot; with the panels hidden (H), `#simpill` shows instead.
- [ ] **Open on the result.** At open the result card shows and the replay is paused. Its numbers equal the audit's (late, total orders, line hours lost, the default move's result), and its cause sentence names the file's weeks and the floor's hours at the same moment. × closes it, "Result" in the HUD reopens it.
- [ ] **Every late order listed.** Seek to the end (or let it play): the card opens with one row per late order (order, customer, due, short of). The row count equals the audit's late list, in both the baseline and each move.
- [ ] **Zeros say why.** At open every tile that reads 0 has a reason under it (first pickup, nothing due yet, the week's start). No tile note ends in an ellipsis at 1440×900.
- [ ] **Every end point named.** In the wide view, `document.querySelectorAll('#ov .lbl.site')` are all visible (count them against `SIM_STATE.layout.sites`). No site name overlaps a badge label, a tag or a callout (compare their `getBoundingClientRect()`s at a few story moments). Confirmed lanes show thin without selecting anything.
- [ ] **One unit for cover.** The same pile reads the same cover on its badge, its files row and its stock card: hours under a week, weeks above.
- [ ] **Tags.** W sits only on mechanisms, and quantities carry A. Every PO number a viewer can read says "(example)", unless the IDs are the client's own (`CLIENT.idsAreExamples: false`).
- [ ] **Moves compared.** The what-if lists the default move, each alternative and the considered moves, with costs marked assumed. The late counts and hours equal the audit's comparison lines. Each Replay button switches the chip and the week to that move.
- [ ] **Offline.** Block every host (DevTools request blocking `*`, or the CDP call `Network.setBlockedURLs(['http://*', 'https://*'])`) and open `dist/dev.html` from `file://`: it loads, both weeks run, and the only console error is the blocked font request (the fonts fall back, and the font stylesheet doesn't block the page).
- [ ] **The loading guard.** In a copy of `dev.html`, change `<script type="module">` to `<script type="text/plain">`. After 20 s, "Loading…" becomes the plain explanation.
- [ ] **The still image.** `node tools/snapshot.mjs` saves `dist/week_result.png` (end of week, result card open) and prints "no console errors". Look at it before you send it.

## 6. Anonymity and hygiene (before publishing or reusing)

- [ ] `grep -ri` the build for other clients' names. If you started from an earlier client build, grep for that client's site, product and people names.
- [ ] Nothing of the fictional example is left: `grep -c -i "Example Co\|Plant A\|can lid" web/src/scenario.js config/client.json build/layout.json` (grep the inputs, not the page: the page also bundles three.js) finds nothing (no forgotten `client.json`, files panel or assumption).
- [ ] No absolute home paths in files that leave the machine.
- [ ] The page is private, and the user knows it.

## 7. What to report

Use `templates/report.md`:
- the week in a few lines (baseline vs what-if, with audit numbers);
- the next constraint;
- the assumptions by process step (C, W, A);
- what you verified (sizes, scenarios, CSP);
- what you could not verify.
