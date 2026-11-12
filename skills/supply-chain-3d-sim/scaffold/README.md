# Week replay starter kit

A working 3D week simulation of a fictional client (Example Co., canned and bottled drinks).
Copy this folder into a client's project folder, then replace the example piece by piece; it runs
at every step. The skill's `SKILL.md` describes the whole workflow; this file is the quick start.

## Build and check

```
python3 tools/layout.py                                        # board -> build/layout.json + layout_top.svg
node tools/audit.mjs                                           # story, determinism, badge noise, EXPECT checks
blender -b --factory-startup --python blender/build_world.py   # assets -> build/world.glb + preview/*.png
python3 tools/build_web.py                                     # page -> dist/week_replay.html, dev.html, csp_test.html
node tools/snapshot.mjs                                        # still image -> dist/week_result.png (result card open)
python3 -m http.server 8791 --bind 127.0.0.1                   # then open http://127.0.0.1:8791/dist/dev.html
```

Needs Python 3, Node 20.10+ or 18.20+ (if an older node comes first on PATH, run the tools as
`PATH="$NODE_DIR:$PATH" node ...` and set `NODE_DIR` for `build_web.py`),
Blender 4.2 or newer, and network access on the first build only: `npx esbuild`, and three.js
0.170.0, which `build_web.py` installs into this folder's gitignored `node_modules/` and bundles into
the page (no CDN, so the page also works offline and behind company firewalls).
`tools/snapshot.mjs` needs Node 22+ and Chrome (set `CHROME`, or it uses a Playwright headless shell). `node tools/run_model.mjs [--whatif]` prints every line, stock and order.

## What to edit, in order

| File | Holds | Example content to replace |
|---|---|---|
| `config/client.json` | name, title, brand colours, source-tag labels | Example Co., teal |
| `tools/layout.py` | the board: columns and site templates (ids, lines, piles, docks) | 4 depots, 2 plants + co-packer, 2 DCs, 5 customers |
| `web/src/scenario.js` | every number, tagged C / W / A; files panel; facts; story; what-if; EXPECT | can lids short at Plant A, a promo, a reallocation move |
| `blender/build_world.py` | only to add a load or a line recipe the client needs | can and bottle filling lines, totes, containers |

`web/src/model.js`, `app.js`, `ui.js`, `people.js` and `core.js` are generic. Change them only to
add a process the client has and the model lacks (see the skill's `references/scenario-and-model.md`).

## The example's week (seed 11)

- Baseline: Plant A's two can lines run out of can lids Monday night and wait until Wednesday's
  truck, while the planning file shows about 7 weeks (it pools Plant B, a QA-hold lot and 3PL
  overflow). Wednesday's promo on citrus soda then leaves short: 6 of 26 orders late, 109 line
  hours lost.
- What-if: on Monday a planner moves 144,000 can lids from Plant B to Plant A. Late orders fall
  to 2, line hours lost to 34, and all three promo orders ship on time. The 2 still late both wait on
  juice boxes at DC West: the co-packer's short-shipped trays are the next constraint.
- Moves compared: expediting the past-due lid PO (made, no pickup booked) with a team truck
  lands it late Monday evening: 3 late, 39 line hours lost, at a higher assumed cost. Two more
  moves are listed with the reason they are not simulated. Only the chosen move replays.
