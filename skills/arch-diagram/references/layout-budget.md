# Layout grid and complexity budget

## 4 px grid

Structural geometry divides by 4: node origins, widths, heights, gaps and padding. The checker fails any top-level box off the grid. Off-grid by design: type sizes, radii, text cells, child cells, arrow markers, stroke widths, and small marks drawn with `mark=True`.

| Category | Allowed values |
|---|---|
| Node width / height | 80, 96, 112, 120, 128, 140, 144, 160, 180, 200, 240, 320 |
| Gap between nodes | 20, 24, 32, 40, 48; wider (96–136) where an arrow carries a sentence-case label |
| Padding inside boxes | 8, 12, 16 |
| Border radius | 2 (tags), 6 (nodes), 8 (zones) |

## Complexity budget

Every diagram, every type:

| Limit | Rule |
|---|---|
| Nodes | 9 at most |
| Arrows | 12 at most |
| Accent elements | 2 at most: focal boxes, security boxes and accent arrows together |
| Annotation callouts | 2 at most |

Per type, on top of those:

| Limit | Rule |
|---|---|
| Lifelines (sequence) | 5 |
| Combined fragments (sequence) | 1 by default; 2 only if each is a single-region `opt` or `loop` |
| `alt` regions (sequence) | 2 |
| Fragment nesting (sequence) | 1 |
| Lanes (swimlane) | 5 |
| Layers (layer stack) | 6 |

**Over budget, split.** Draw an overview and a detail diagram as two files: ddio writes one page per file, and each gets its own `.drawio.png`. (The checker checks every page of a hand-made multi-page file; export a page other than the first with `--page N`.) A diagram that fits only at 8 px text is two diagrams. If you keep one over the budget, say why in the notes; the checker warns above 9 boxes and 12 connectors.

## Page layout

1. **Header:** the eyebrow (type and scope) and the title, top left; the `UPDATED` stamp, top right. Leave about 80 px.
2. **Diagram:** directly on the paper, no frame.
3. **Optional cards or a numbered list** under the diagram (`card()`, `text()`): vary card widths; never three identical cards.
4. **Legend strip** at the bottom (`legend()`), with a hairline above it.

Adapted from drawio-design's layout-budget reference (Mitchell Stares, MIT).
