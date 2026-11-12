# Assets: headless Blender

`blender/build_world.py` builds every mesh procedurally from `build/layout.json`. It needs no modelling by hand and no textures, so a new client's world is one command:

```
blender -b --factory-startup --python blender/build_world.py          # + renders previews
blender -b --factory-startup --python blender/build_world.py -- --no-render
```

It writes `build/world.glb` and four previews in `preview/`. It reads brand colours from `config/client.json`. It has been tested with Blender 5.2; anything from 4.2 on should work, because the EEVEE engine id is detected.

## Coordinates and export

- Map `(x, y, z)` (x east, y up, z south) becomes Blender `(x, -z, y)`. The glTF export (`export_yup=True`) returns it to map coordinates for three.js.
- One colour per face, stored as a `FLOAT_COLOR` `CORNER` attribute.
- Export flags: `export_vertex_color='ACTIVE'`, `export_normals=False` (three.js computes flat normals), `export_texcoords=False`, `export_materials='EXPORT'`.
- Three materials: vertex colour (most things), glass (walls) and roof glass. three.js replaces the materials and keeps the geometry.
- Objects named `W_*` are the static world. Objects named `P_*` are prototypes that three.js instances (trucks, forklifts, people, loads, racks, lines, trees).

## The mesh builder (`MB`)

`box(x0, y0, z0, x1, y1, z1, color, bevel)` (chamfered when `bevel > 0`), `cyl(cx, y0, cz, r, h, color, n, axis, r2)` (cone when `r2 = 0`), `sphere`, `flat` (a horizontal quad at height y), and `merge_from` (combine a sub-mesh with an offset and yaw). Faces are oriented outward automatically.

## Prototypes and what to add for a new client

- **Loads**, one per kind of pallet: `load_cases` (finished goods, branded band), `load_totes` (IBC), `load_drums`, `load_bottles`, `load_closures`, `load_rolls` (labels, film), `load_corrugate`, `load_sacks`, `load_generic`.
  - A material picks its prototype with `MATERIALS[m].load`. A depot's pile uses `Depot(load=...)`.
  - To add one, write a `@proto('load_x')` function: `pallet(mb)` plus a few boxes or cylinders, inside a 1.2 × 1.0 footprint and about 1 m high.
- **Lines.** A line is a recipe of modules along its length, with conveyors filling the gaps. The modules are `tank, filler, capper, labeler, casepacker, pouch, kettle, oven, wrapper, bagger, bench`. The recipes are `fill_can`, `fill_bottle`, `fill_pouch` (pouches or cartons), `process_pack` (an oven of length 0 fills the rest) and `assembly`.
  - For a new kind, add a module function `m_x(mb, x0, L)` and a `LINE_RECIPES` entry, then use that kind in `layout.py`.
  - The prototype is built per (kind, length), so lines of the same kind and length share one mesh.
- **Fixed props:** tractor, dry and reefer trailers, forklift (with a seated driver), three people variants, rack bay, work table, gate booth, lamp, two trees, car.

## The world

The script builds, in order:
1. the board slab and a grass grid with colour noise;
2. roads with lane and edge markings, intersection patches, access roads, exit portals at the board edge, and laybys with slot marks;
3. per site: campus pad, yards, parking with stalls, yard slots, dock guide lines, fences with gate gaps (compact sites get a low kerb instead), and buildings;
4. building details: a low solid wall with glass above (see-through), columns, a roof beam, dock frames and roll-up doors, roof glass, and a brand trim band on the client's own buildings;
5. rooms, tanks, faint aisle marks on the floor, and the column titles as 3D text.

Keep the layer heights in `board-and-layout.md`: two coplanar faces flicker.

## Look at the previews (every time)

| File | Check |
|---|---|
| `world_overview.png` | Columns read left to right; roads connect; no site overlaps a road; the brand colour is only on client sites |
| `world_closeup.png` | The first plant: lines inside the walls, piles on the floor (not floating), docks on the walls, people at stations |
| `assets_sheet.png` | Every small prototype exists and looks like what it is; nothing is black (missing colour) |
| `assets_lines.png` | Each line recipe at each length; modules don't overlap; the stack-light pole is at the end |

The previews draw stock piles with `p.load`, or a generic box when a pile has none. The page uses the scenario's `MATERIALS[m].load`, so a generic box in the close-up isn't a bug.

## Budget

- The example GLB is 1.2 MB (about 1.6 MB as base64 in the page). Stay under about 5 MB: the page limit is 16 MB, and base64 adds a third.
- Count triangles with the printout (`EXPORT objects ... triangles`). A few hundred thousand renders fine with instancing.
- Keep cylinders at 8-16 sides and spheres at one subdivision. The toy style doesn't need more.
