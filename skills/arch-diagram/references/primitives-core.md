# Core primitives in draw.io

The draw.io forms of the core primitives. Build them with `scripts/ddio.py` (see [library.md](library.md)). The six connector rules come first.

## The six connector rules

`scripts/check_drawio.py` checks what it can (orthogonal routes, diagonals, shared ports); the render-and-look step checks the rest.

1. **Orthogonal only.** Every connector uses `edgeStyle=orthogonalEdgeStyle` with rounded bends. Give explicit `points` for every bend, so the route is yours, not the router's. Diagonals fail.
2. **Label gap.** Arrow labels sit on a paper mask with a visible 6–10px gap from the stroke. Use `label_offset`, and put labels beside vertical segments, never on them.
3. **No overlaps.** No shared or stacked strokes. Offset parallel routes by 12px or more. At a single crossing, let the less important edge hop (`hop=True`, the default; `hop=False` on the important one).
4. **Fan attach points.** Edges on one box edge each get their own port at `L*k/(N+1)`, 12px or more apart, through `exit` and `entry`. The checker fails shared ports.
5. **No transit behind a box that isn't an endpoint.** Reroute with `points`. Only when the box is unavoidable: dashed `4 3`, label at the visible end.
6. **Masks never cover nodes.** An edge-label or text mask must not overlap a box. Check it in the render.

## Background

The library adds a locked `paper` rect the size of the page, so exports keep the canvas margins and nobody drags the background by accident. The dotted-paper variant has no draw.io equivalent that survives export cleanly. Use plain paper. For an editorial hero, a draw.io page grid (`grid=1`) is a viewer aid only and does not export.

## Arrows

| Arrow | Call | When |
|---|---|---|
| Default | `d.edge(a, b)` (muted) | Internal, generic |
| Accent | `d.edge(a, b, kind='accent')` | Primary, headline path |
| Link | `d.edge(a, b, kind='link')` | HTTP/API calls, external systems |
| Dashed | `dashed=True` (`5 4`) or `dashed='4 3'` | Optional, passive, return, async |

Arrowheads are draw.io `block` markers at size 6. Edges sit behind nodes because the library writes all edges before all nodes.

### Exact routes

draw.io re-routes an orthogonal edge when someone moves a box, which is what makes the file editable. For the first render, give every bend as an explicit point so the route is the one you designed:

```python
d.edge(src, dst, points=[(700, 260)], exit=(1, 0.3125), entry=(0.5, 1))   # one bend: right, then up into the bottom
d.edge(src, dst, points=[(236, 76), (236, 144)], exit=(1, 0.5), entry=(0, 1/6))   # two bends
```

`exit` and `entry` are ports as fractions of the box (0..1). A connector leaves and enters perpendicular to the edge it touches, at least 8px from a corner.

### Crossings

`hop=True` (the default) sets `jumpStyle=arc;jumpSize=16`, so draw.io draws an arc where the edge crosses an earlier one. Set `hop=False` on the more important edge so only the less important one hops.

### Labels

Edge labels use the `arrow-label` role (Geist, sentence case) with `labelBackgroundColor` set to `paper`: that is the mask. `label_pos` (-1..1) moves the label along the edge, and `label_offset=(dx, dy)` moves it off the stroke. Keep a visible 6-10px gap, and put labels beside vertical segments. Keep labels to a short verb phrase, about 32 characters at most; measure the room they need with `text_width(label, d.skin.sizes['arrow-label'])`.

## Node box

`d.node(id, x, y, w, h, name, sub=..., kind=..., tag=...)` draws:
1. the box with the treatment's fill and stroke, at radius 6;
2. the name in `node-name`, as the box's own label, so it moves and edits with the box;
3. each sublabel line as a child text cell;
4. the type tag as a child rect at radius 2 (not a pill), with 7px mono text.

Draw.io has no mask under the box, because the fill is opaque or a tint over the locked paper. Edges never show through a filled box, because edges are drawn first.

## Arrow labels on free lines

Sequence messages and legend samples are free edges: `d.edge(None, None, label, src_point=(x1, y), dst_point=(x2, y))`.

## Legend

A sample you build by hand (an arrow next to its text) takes `mark=True` on `edge()` and `shape()`, or an id that starts with `legend`, so the checker doesn't count it as an accent element.

`d.legend([(swatch, text), ...], y=...)`: a hairline, a `LEGEND` eyebrow, and a horizontal row of swatches. It is never inside the diagram area. Add about 60px of canvas for it.

## Zones and bands

`d.zone(...)` draws a container behind edges and nodes, with an uppercase eyebrow label on a paper mask across its top border. Leave 16px or more between the label and the first node. `d.band(...)` draws a full-width administrative band with a header strip, for architecture containment. A draw.io zone is a plain rect, not a container, so moving a zone does not move its nodes. Select them together to move a group.

## Accessibility

There is no `<title>`/`<desc>` contract in draw.io. The page name states the subject, and alt text travels with each exported image (see SKILL.md).
