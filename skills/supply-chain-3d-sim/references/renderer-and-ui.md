# Renderer and UI

`web/src/app.js` renders the 3D replay and `web/src/ui.js` lays out the 2D panels. Both are generic: client content comes from `scenario.js` and `client.json`. Change them only to add a new kind of thing on screen.

## three.js structure (app.js)

- **Libraries.** three.js r170 is bundled into the page by `tools/build_web.py` (installed once into the scaffold's `node_modules/`), so nothing loads from a CDN and the page works offline. It comes with `three/addons/` for MapControls, GLTFLoader, EffectComposer, RenderPass, GTAOPass, OutputPass and Line2. Pin the version in `tools/build_web.py`; the addons must match the core.
- **Boot.** The baseline week runs first, then the GLB is parsed from base64, then the scene is built, the crews, the UI, the camera fit, and the first frame. The what-if runs 400 ms later. Each step yields with `setTimeout`, because `requestAnimationFrame` stalls in hidden tabs.
- **Static meshes** are the GLB's `W_*` objects, with ground, roads and pads on a matte material. Glass, roof glass, zone decals, glows, rings and lanes live on **layer 1**, which the AO pass skips (a patch on `gtao._renderOverride`).
- **Instancing.** One `InstancedMesh` per prototype, for everything repeated: trees, racks, lines, booths. Moving things (trucks, forklifts, people, cars, one mesh per load prototype) are instanced too; their matrices are written directly each frame (`setTRS`), with counts reset per frame. `userData.map[i]` points back to the log entry, which is how picking works.
- **Motion.** A segment is either a move `{t0, t1, pts, rev, ease}` along a polyline (cumulative lengths are cached) or a stay `{t0, t1, at, yaw}`. Each entity's current segment is cached and found by binary search after a jump. Yaw is smoothed.
- **Lights.** A hemisphere light plus a sun with soft shadows (4096 desktop, 2048 touch) that arcs from 06:24 to 19:36, and a moon at night. Neutral tone mapping, with exposure +0.18 at night.
  - Nights stay readable: the hemisphere light never drops below about half.
  - Lamp glow and building glow fade in at night.
- **Post-processing.** GTAO ambient occlusion on desktop (`ST.ao`), off on touch devices.
- **Camera.**
  - Perspective 34°, with MapControls: drag pans, right-drag or two fingers rotate.
  - `maxDistance` is 2600. A lower value silently caps the wide fit.
  - `setViewOffset` centres the board in the free area between the side panels.
  - `resetCamera` fits the board width, or on a portrait phone the middle columns.
- **Lanes.** Bezier arcs between site centres, drawn as screen-space `Line2` (solid = confirmed, dashed = not). Confirmed lanes always draw, thin and faint (1.3 px). The selected site's or truck's lanes and Legend → "Show every lane" (which adds the dashed ones) draw at 2.2 px, and while one of those is on, a lane with a truck on it draws at 3.2 px.
- **Picking.** A raycast against instanced meshes and statics. On the ground, `hitTest(x, z)` finds the pile, then the line, zone or site under the point.

## The page layout (ui.js + index.html)

```
┌ HUD: client · tagline, clock (day + time), shift, scenario chip, ticker (last event) ┐  ┌ 4 tiles ┐
├ Planning files (2D): cards in FILES order, connectors lit by pulses, status lines,  │  ├ What matters now (≤ 3) ┤
│   file-vs-floor rows with ① marks on MRP cards; hover → leader line to the pile     │  └ card (on selection) ┘
└──────────────────────────────────────────────────────────────────────────────────────┘
          3D board in the free area (badges, tags, callouts, site labels anchored in 3D)
┌ controls · timeline (nights, days, flags, playhead) · shift strip (21 shifts) · key-moment chips · buttons ┐
```

| Element | Rule |
|---|---|
| Tiles | Cases shipped vs due, orders late, line hours lost, and a fourth for the client's own constraint (here, stock-outs now: the materials a line needs that are at zero, named under the number). In the what-if each tile shows the baseline value under it. To change the fourth: compute a per-tick array into `LOG.k` in `finishReplay`, call `setTile` in `updHud`, and rename the tile's label and id in `web/index.html`, where the labels are written. A tile that reads 0 says why; notes clamp to two lines. |
| What matters now | The top 3 zones by level, then `ZONE_PRIORITY` (default: line zones, stock zones, warehouses, in board order). Clicking one flies there and opens its card. |
| Badges | The step number on the zone edge. Green is a dot; amber and red show the number plus a label. Labels come from the model's zone label (thresholds in `THRESHOLDS`). |
| Label placement | Pass 1 places every number pill. Pass 2 places labels in priority order: right of the pill, else left, else below, else above. A label is dropped if no free spot exists inside the free area. Other pills and placed labels are hard obstacles; site names are soft ones (avoided if possible). |
| Site names | Plants always; suppliers and customers always on desktop, near-only on phones. Tags go first, then a name steps above or below badge labels and other names; a supplier or customer name with no free spot hides until the label goes. Callouts step up past names and are dropped when no spot is free. |
| Result card | `#result`: opens first with the replay paused, built from the run's numbers via `S.RESULT`; the end of the week reopens it with every late order; the HUD's Result button toggles it. |
| Banner | `#simnote` in the HUD ("Simulated week · events assumed · logic from your files"); `#simpill` takes over when the panels are hidden. |
| Phones | Only red badges get labels; long labels wrap to two lines. The files panel and cards become sheets above the bar, with a Files button. "What matters now" shows one item. |
| Tags (①) | Shown only while a file-says-fine gap is open, and not when the zone's badge label already carries the mark. Mini (mark only) at wide zoom. |
| Callouts | Trucks the model marks with `tr.callout` (`{text, kind}`): the past-due or expedited PO, the move's shuttle, event pickups. At most 6. |
| Timeline | Night bands, day labels, 6-hour ticks, and flags for key events. Click or drag to seek. |
| Chips row | One chip per key event, auto-scrolling so the latest past chip stays in view. Edge fades show more; the mouse wheel scrolls sideways. The worst-shift note gives way when the chips need the room. |
| Shift strip | 21 shifts from Monday 06:00, scored by lost hours, late orders, red zone time and truck waits. The tooltip compares against the baseline in the what-if. |
| Cards | Truck, forklift, person, stock (with the file arithmetic), pile, rack, line, zone (with thresholds), site (facts + lanes), plan (a file's facts), layby. Every fact carries its source tag. |
| Popovers | What-if (the chosen move's texts, the moves compared with a Replay button each, the still-late summary, the toggle), legend (with the lanes toggle), assumptions (by process step, with the engine note). Switching runs goes through `api.scenario()`, which calls the UI's `scenarioChanged()`: flags, chips, scenario chip, strip and files redraw. |
| Keyboard | Space plays or pauses, 1-3 set the speed, arrows step an hour, H hides the panels (for screen recordings), R restarts, W opens the what-if, Esc closes. |

## Theming

`index.html` defines every colour as a CSS token:
- the light palette on `:root`;
- dark values under `@media (prefers-color-scheme: dark)` guarded by `:root:not([data-theme="light"])`, and again under `:root[data-theme="dark"]`.

Rules:
- `--brand`, `--brand-ink` and the dark variant come from `client.json` at build time.
- Status colours (green, amber, red) are reserved for status. Info blue (`--info`) is reserved for the planning files and pulses.
- The brand colour is only for the client's own sites and the clock.

## Changing the UI safely

- Overlays update every frame. HUD, tiles, files, strip and focus update every 120 ms.
- Keep per-frame work cheap: no layout reads inside loops, except where cached (`it.nW`, `it.w`).
- New panels must stay inside the column variables (`--colL`, `--colR`). At 1320 px or less, the columns narrow (226 / 244).
- Test at 1440×900, 1024×768 and 375×812 after any change (`verification.md`).
