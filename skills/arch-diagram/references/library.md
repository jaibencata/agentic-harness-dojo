# ddio library reference

`scripts/ddio.py` builds `.drawio` files from Python. It reads colours, fonts and sizes from `references/style.md`, so the same code draws the light or the dark skin. If a diagram needs something the library can't do, build it from `shape()`, `path()`, `text()` and `line()` in the diagram's script, and say so in the notes.

```python
import sys; sys.path.insert(0, '<skill>/scripts')
from ddio import Diagram, text_width, snap
d = Diagram('order-sync', 960, 600, page_name='Architecture: order sync')
```

## Diagram(slug, width, height, skin='light', style=None, background=True, page_name=None, updated=None)

- `slug` is the page id and the prefix of every cell id. Use the file stem, with `-dark` for a dark variant.
- `width` and `height` are the canvas. Every export keeps this size, because a locked paper rectangle fills the page.
- `skin` reads the light or dark column of the style file. A white fill in a node treatment becomes `paper-2` in dark.
- `style` is a path to another style file. Leave it out: the skill's own `references/style.md` applies.
- `page_name` is the name draw.io shows on the page tab. Give type and scope: `'Sequence: order SO-1042 sync'`. The checker fails `Page-1`, and a page left named after the slug (no `page_name`).
- `updated` is the date stamped top right as `UPDATED 2026-12-02`. `None` means today; pass `'YYYY-MM-DD'` to fix it, or `False` for no stamp (the checker then fails, unless another text carries a date). Keep the top-right 200 x 16 px free for it.

## Colour specs

Every `fill`, `stroke`, `color` and `kind` argument takes a colour spec:

| Spec | Meaning |
|---|---|
| `'ink'`, `'muted'`, `'soft'`, `'accent'`, `'link'`, `'paper'`, `'paper-2'`, `'rule'`, `'rule-solid'`, `'accent-tint'`, `'ink-strong'` | A role from the style file |
| `'ink@0.10'` | A role at an opacity: `fillOpacity` or `strokeOpacity` on shapes, `textOpacity` on text |
| `'#ffffff'` | White, the one literal the checker accepts. Any other hex fails the checker. |
| `'none'` / `None` | No paint |

## Methods

### title(text, eyebrow=None, x=40, y=24, size=None, subtitle=None)
Page title in the `title` role (Geist), with an eyebrow above it that names the type and scope: `'Architecture · production'`. Leave about 80 px at the top. `subtitle` adds a 14 px muted line under the title.

### node(id, x, y, w, h, name, sub=None, kind='backend', tag=None, fill=None, stroke=None, dashed=None, name_color=None, sub_color=None, shape='rect', rx=6, align='center', stroke_width=1, tag_color=None, name_top=None, pad=8, sub_gap=4, extra=None) -> id
A component box. The name uses `node-name`; each sublabel line uses `sublabel`. Sublabels and the tag are child cells, so they move with the box.
- `kind` is a node treatment: `focal`, `backend`, `store`, `external`, `input`, `optional`, `security`.
- `sub` is a string or a list of lines: technology, port, path, or one short responsibility.
- `tag` is a short type tag drawn top left, in capitals: `'API'`, `'QUEUE'`, `'CDN'`. Spell it out when a reader might not know it; never leave a tag the legend or the reader can't decode.
- `shape` is `rect`, `ellipse`, `rhombus`, `hexagon`, `cylinder`, `parallelogram` or `doubleEllipse`.
- `fill`, `stroke` and `dashed` override the treatment. `stroke_width` 1.2–1.4 for a focal box.

### edge(src, dst, label=None, points=(), exit=None, entry=None, kind='default', dashed=False, both=False, arrow=True, label_pos=0.0, label_offset=(0, -12), id=None, hop=True, width=1.2, src_point=None, dst_point=None, curved=False, label_color=None, label_upper=None, label_size=None, end='block', start_end=None, rounded=True, straight=False, exit_d=(0, 0), entry_d=(0, 0), extra=None) -> id
A connected orthogonal edge with rounded bends.
- `label` is a verb phrase in sentence case, protocol in brackets: `'Sends order events (HTTPS, mTLS)'`. It is written as given, on a paper mask. `label_upper=True` forces capitals. `label_pos` runs from -1 to 1 along the edge, and `label_offset` moves the label off the stroke (a 6–10 px gap).
- `points` are explicit bend points in page coordinates. Give them so routes are exact and don't depend on draw.io's router.
- `exit` and `entry` are ports, `(fx, fy)` from 0 to 1. Fan them whenever two edges share a box edge (`L*k/(N+1)`).
- `kind` is `'default'` (muted), `'accent'`, `'link'`, or any colour spec.
- `dashed=True` gives `5 4`, or pass a pattern such as `'4 3'`.
- `src_point` / `dst_point` with `src=None` and `dst=None` make a free line, for sequence messages and legend samples. Never attach one end only: the checker fails it.
- `both=True` draws arrowheads at both ends. Avoid it; draw request and response as two arrows.
- `hop` draws an arc where this edge crosses another. Set `hop=False` on the more important edge.
- `mark=True` marks a legend sample you build by hand, so the checker leaves it out of the accent count. `legend()` marks its own samples.
- `curved=True` only for loops and annotation leaders. `straight=True` for a connected straight edge.

### step(id, cx, cy, n, owner=True) -> id
A numbered 16 px badge centred on `(cx, cy)`; both must be multiples of 4. `owner=True` is filled ink, for a step a person runs or approves; `owner=False` is an outline, for an automated step. Put it beside the arrow it numbers, and pair the numbers with a numbered list: under the diagram with `text()`, or in the doc. Legend swatches: `'step-owner'` and `'step'`.

### line(x1, y1, x2, y2, color='rule-solid', width=1, dashed=None, arrow=False, id=None, layer='zones', extra=None)
A plain line: lifelines, baselines, separators.

### shape(id, x, y, w, h, shape='rect', fill='ink@0.05', stroke='muted', dashed=None, rx=0, value='', role='node-name', color='ink', stroke_width=1, extra=None, layer='nodes', parent=None, size=None, mark=False) -> id
Any built-in draw.io shape: `rect`, `ellipse`, `rhombus`, `triangle`, `hexagon`, `cylinder3`, `process`, `document`. Use it for activation bars, dots and cells. `parent` makes a child that drags with its node (coordinates relative to it). `mark=True` exempts a small mark from the 4 px grid.

### path(id, x, y, w, h, cmds, fill='accent@0.30', stroke='none', stroke_width=1, layer='nodes', parent=None, dashed=None, mark=False, extra=None) -> id
A custom vector shape from SVG-like commands in local coordinates (0..w, 0..h): `('M',x,y)`, `('L',x,y)`, `('Q',x1,y1,x,y)`, `('C',x1,y1,x2,y2,x,y)`, `('A',rx,ry,rot,large,sweep,x,y)`, `('Z',)`. It exports as a real `<path>`.

### text(x, y, w, h, value, role='sublabel', color='muted', align='left', valign='middle', size=None, bold=None, italic=False, upper=False, id=None, parent=None, mask=False, extra=None) -> id
Free text. `role` sets family, size and weight. `mask=True` puts a paper background behind it, for labels on lines and zone borders (`mask='paper-2'` for another role). Break lines with `\n`; never rely on wrapping.

### label(cx, baseline, value, role='sublabel', color='muted', size=None, align='center', w=None) -> id
Text placed by its baseline, with the width measured for you.

### zone(id, x, y, w, h, label=None, fill='ink@0.02', stroke='ink@0.10', dashed=False, rx=8, label_color='soft', stroke_width=0.8, label_at='border') -> id
A grouping container behind edges and nodes: a network, trust boundary, account or machine. The label is an eyebrow on a paper mask: `label_at='border'` across the top border, `'inside'` in the top-left corner, `'center'` centred inside the top edge. Leave 16 px between the label and the first node. Draw a box inside a zone only when it really runs there.

### band(id, x, y, w, h, label=None, fill='ink@0.03', stroke='ink@0.10', header=24) -> id
A full-width band with a header strip (architecture containment).

### legend(items, y=None, x=40, gap=24, title='LEGEND')
The legend strip at the bottom, with a hairline above it. `items` is `[(swatch, text)]`. A swatch is a node kind, `'arrow'`, `'arrow-accent'`, `'arrow-link'`, `'arrow-dashed'`, `'step-owner'`, `'step'`, `'line'`, `'line-dashed'`, or a dict `{'fill','stroke','dashed','shape','w','h','rx'}`. List every encoding the diagram uses and nothing else.

### card(id, x, y, w, h, heading, body_lines=(), dot='accent') -> id
A summary card: white fill, hairline border, radius 6, no shadow. Vary card widths; never three identical cards.

### save(path)
Writes uncompressed XML and adds the date stamp. Z-order is fixed: zones, then edges, then nodes, then top (titles, legend, free text).

## Helpers

- `text_width(text, size, mono=False)` is the width budget (0.60 em sans, 0.62 em mono). Use it to size boxes and masks.
- `snap(v)` rounds up to the 4 px grid.

## draw.io facts that shape the library

- There is no letter-spacing, so size masks without tracking.
- `html=1` or `whiteSpace=wrap` labels export as images or foreignObject. The library always writes `html=0` and `nowrap`.
- A text cell is placed by its box: `y` is the top of the box, not the baseline.
- Arrowheads are draw.io `block` markers at size 6; `end='open'` gives an open chevron for async messages.
- Sequence messages are free lines: dragging a lifeline in draw.io leaves its messages in place. That is normal for draw.io sequence diagrams.

Adapted from drawio-design's library reference (Mitchell Stares, MIT).
