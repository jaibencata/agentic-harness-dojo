# The board and its layout

`tools/layout.py` declares the client's network; `tools/layout_lib.py` turns it into geometry. The geometry covers buildings, docks, yards, piles, lines, aisle graphs, zones, roads, laybys and scenery. One file, `build/layout.json`, feeds both Blender (static world) and three.js (motion), so they can never disagree.

## Board grammar

- **x is the flow, left to right**, in the client's process order. **z stacks the sites** of one step. One map unit is about one metre.
- **One column per physical step:** Procure, Make, optional Pack or Repack, Distribute, Sell. The Plan step is the 2D files panel, so it gets no column. The column titles are 3D text in the band under the board, numbered with the client's step numbers.
- **Only problems get words.** Site names are labels; everything else is quiet until it turns amber or red.

## Templates (tools/layout_lib.py)

```python
b = Board(seed=7)
c = b.column('3', 'MAKE', gap=26.0, spread=False)   # step number, title; spread=True spaces small sites evenly
c.add(Plant(...)); c.add(Warehouse(...)); c.add(Depot(...)); c.add(Endpoint(...))
b.build(OUT)
```

| Template | Parameters | Notes |
|---|---|---|
| `Depot(sid, name, role, members, load)` | `members`: supplier ids sharing it; `load`: the pallet prototype on its stock pile | Compact supplier depot, gate east. Merge minor suppliers into one depot; each truck still carries its own supplier name and PO. |
| `Plant(sid, name, lines, materials, fg, short, kind, owner, docks_in, docks_out, steps, line_len, tanks, parking_rows, h)` | `lines`: `[(id, kind, label)]`, where `kind` picks the Blender line recipe. `materials`: `[(pile_id, material_id, label)]`, split over two columns. `fg`: `[(pile_id, dest_node, label)]`, the staging piles per destination. `steps`: `(stock_step, line_step)`. | Interior from west to east: docks in, material piles, lines, finished-goods staging, docks out. Parking is to the south. `kind='comanufacturer'` with `owner='partner'` gets neutral colours. |
| `Warehouse(sid, name, step, short, owner, rack_rows, staging, h, work_tables, kit_step)` | `rack_rows`: back-to-back pairs; `staging`: piles where orders wait for their trucks; `work_tables` (0-3): kitting tables in a band along the south wall, with a `kit` zone numbered `kit_step` | Docks in on the west, out on the east; a `dc` zone. |
| `Endpoint(sid, name, role)` | — | Compact customer, gate west. Its trucks start and finish here; the inside is out of scope. |

Ids matter, but the scenario never names a pile. It couples through:
- site ids (= scenario node ids);
- each stock pile's **material id** (= a `MATERIALS` key);
- each finished-goods pile's **`dest`** (= a node id);
- line ids.

`validate()` in `model.js` names any mismatch before the week runs.

Where a template can stand:
- `Plant` and `Warehouse` have gates on both sides, so they need a road on each side. They can't be in the first or last column.
- A `Depot` gates east, so it can't be in the last column. An `Endpoint` gates west, so it can't be in the first.

The library stops with "site X needs a road on its W side" otherwise.

Line prototypes are keyed once in `line()` as `line_<kind>_<rounded length>` (`L.proto`). Blender builds that name, and the page asks for the same one.

Zones are made for you: `<id>_mat` (stock, step `steps[0]`), `<id>_lines` (work, step `steps[1]`) and `<id>_zone` (warehouse, `step`). Their badges sit at the zone edge.

## What to show and what to leave out

Show what moves goods and where the story lives: plants with their real line count, the materials the BOM uses, docks, yards, staging, racks.

Leave out or compress the rest:
- **Suppliers:** compact depots, with minor ones merged.
- **Customers:** end points.
- **Long-haul rest:** laybys on the shoulder, not truck-stop buildings.
- **Planning:** cards in the 2D panel, not offices on the board.
- **Scenery:** trees and lamps only.

If a viewer asks "what is that?" about something that never changes during the week, cut it.

## Sizes and spacing (from the templates)

- A plant building is `line_len + 38` wide. Lines run 30 units by default and sit on a 5.5 pitch; pile rows sit on a 7.4 pitch. The building is 34-unit yards on each side, with parking to the south.
- A warehouse is 56 wide and 124 with its yards. Depots are 38 × 22, end points 44 × 20.
- Between columns there are 26 units of road gap. Stacked sites with roads on both sides get an east-west connector when the gap is 16 units or more.
- Laybys sit on the top and bottom highways over the middle columns. Exits are at the four corners.

## Work tables (kitting, repack, inspection)

`table(s, tid, kind, x0, z0, x1, z1, aisles, crew_side='both', n_each=2)` adds a work table with crew stations on its long sides, and `table_in:<tid>` / `table_out:<tid>` points for forklifts. Call it inside a template's `build()` before `ai.build()`; `Warehouse(work_tables=n)` is the worked example. Tables render as the `table_work` prototype, scaled to their length.

## Sites with two buildings

The model assumes **one node per site and one aisle graph per node**. A plant with its own warehouse, or a repack hall on the same campus, becomes two sites side by side (adjacent columns, or stacked in one column). Alternatively, extend a template with a second building and a second aisle graph. Then key the model's nodes by building instead of by site: `N[key].graph` and `poi` from that building's aisle graph.

## Checking the layout

- `python3 tools/layout.py` prints one line per site: aisle nodes, edges, points of interest, piles, lines and docks.
- Open `build/layout_top.svg` in a browser to check it. The colours are:

| Element | Colour |
|---|---|
| Aisle edges | red lines |
| Inbound docks | red bars |
| Outbound docks | blue bars |
| Yard waiting slots | orange |
| Gates | magenta |
| Zones | green outlines |

  macOS `qlmanage` thumbnails crop the SVG to a square, so don't use them for this.
- **`aisle: no reachable aisle for site:poi`** means a point of interest (pile face, line end, station, dock inside) can't see an aisle line without crossing an obstacle. Move the pile or line, or add an aisle with `ai.v(x)` / `ai.h(z)`. Aisles are drawn inside the templates, so that edit goes in `layout_lib.py` (or a subclass of the template), not in `layout.py`.
- **`aisle graph ... disconnected`** means an aisle segment is cut by an obstacle. Usually two piles touch or a line overlaps an aisle. Check the SVG around the listed points.

## Z-layers (Blender reads them, three.js matches them)

| Layer | Height |
|---|---|
| Grass | 0 |
| Campus | 0.08 |
| Roads | 0.12 |
| Laybys | 0.13 |
| Access roads | 0.15 |
| Yards | 0.16 |
| Parking | 0.18 |
| Markings | 0.20-0.26 |
| Building slab | 0.30 (= `FLOOR` in app.js) |
| Aisle marks | 0.34 |

Two flat faces at the same height flicker as stripes, so keep new flats on their own layer.
