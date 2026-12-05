# Style

The one source of colours, type and node treatments. `scripts/ddio.py` reads three tables from this file:

- `### Semantic roles`: light and dark columns;
- `## Typography`: family, size and weight;
- `## Node type → treatment`.

Keep those headings and column orders. Type references and scripts name roles (`accent`, `ink@0.05`), never hex values. The checker fails any colour that is not a role below.

The look: off-white paper, slate ink, hairline boxes with a small type tag, Geist names, Geist Mono for technical details, and one rust accent for the one or two things the reader must find. Flat: no shadows, gradients, glow, rotation or hand-drawn style.

## Tokens

### Semantic roles

| Role | Purpose | Default (light) | Default (dark) |
|---|---|---|---|
| `paper` | Page background, default node fill | `#f5f5f5` | `#2d3142` |
| `paper-2` | Container background, secondary fill | `#ececec` | `#393e53` |
| `ink` | Primary text, primary stroke | `#2d3142` | `#f5f5f5` |
| `ink-strong` | Text on accent fills | `#111111` | `#111111` |
| `muted` | Secondary text, default arrow stroke | `#4f5d75` | `#bfc0c0` |
| `soft` | Sublabels, zone labels, arrow labels | `#5a6580` | `#949eb2` |
| `rule` | Hairline borders | `rgba(45,49,66,0.12)` | `rgba(245,245,245,0.12)` |
| `rule-solid` | Stronger borders, baselines, lifelines | `#bfc0c0` | `rgba(191,192,192,0.25)` |
| `accent` | Focal: 1–2 elements per diagram | `#bf4520` | `#f08a59` |
| `accent-tint` | Fill of accent-bordered boxes | `rgba(191,69,32,0.08)` | `rgba(240,138,89,0.10)` |
| `link` | HTTP and API calls, external arrows | `#2e5aa8` | `#739fdf` |

### Contrast

Text, including `soft`, `link` and `accent` used as text, clears 4.5:1 on `paper` in both skins: light `accent` 4.71:1, `soft` 5.34:1, `link` 6.13:1, `muted` 6.11:1 on `#f5f5f5`; dark `accent` 5.21:1, `soft` 4.78:1, `link` 4.76:1 on `#2d3142`. Inside an `accent-tint` box or on `paper-2` every ratio drops, so keep small text off tinted fills. Tints and `rule` lines are decoration: never the only carrier of meaning.

## Typography

| Role | Family | Size | Weight | Usage |
|---|---|---|---|---|
| `title` | Geist | 1.75rem | 400 | Page title |
| `node-name` | Geist | 12px | 600 | Component names |
| `sublabel` | Geist Mono | 9px | 400 | Technology, port, path, protocol, one short responsibility line |
| `eyebrow` | Geist Mono | 8px | 500 | Type tags, zone labels, the date; written in capitals |
| `arrow-label` | Geist | 9px | 400 | Arrow labels: a verb phrase in sentence case, protocol in brackets |
| `callout` | Geist | 14px | 400 | Rare editorial asides |

Fonts must be installed: draw.io and its CLI draw installed fonts only, and the files carry no web-font links. `python3 <skill>/scripts/export.py --check` reports whether draw.io desktop and both fonts are there. On macOS, install them with Homebrew:

```bash
brew install --cask drawio font-geist font-geist-mono
```

Elsewhere: draw.io desktop from github.com/jgraph/drawio-desktop/releases, and the fonts from github.com/vercel/geist-font/releases.

## Stroke, radius, spacing

| Token | Value | Use |
|---|---|---|
| `stroke-thin` | `0.8` | Tag outlines, zone borders |
| `stroke-default` | `1` | Most strokes |
| `stroke-strong` | `1.2` | Arrows, emphasis |
| `radius-sm` | `2` | Type tags |
| `radius-md` | `6` | Node boxes |
| `radius-lg` | `8` | Zones |
| `grid` | `4` | Every top-level coordinate, size and gap divides by 4 (checked) |

## Node type → treatment

| Type | Fill | Stroke |
|---|---|---|
| `focal` (1–2 max) | `accent-tint` | `accent` |
| `backend` | `#ffffff` (white) | `ink` |
| `store` | `ink @ 0.05` | `muted` |
| `external` | `ink @ 0.03` | `ink @ 0.30` |
| `input` | `muted @ 0.10` | `soft` |
| `optional` | `ink @ 0.02` | `ink @ 0.20` dashed `4,3` |
| `security` | `accent @ 0.05` | `accent @ 0.50` dashed `4,4` |

`security` uses the accent too: count a security box toward the 1–2 accent elements.

## Changing the look

Edit the hex values above. Then, as a maintainer step that rewrites the shipped examples, rebuild them (`python3 <skill>/examples/src/<type>.py`) and run the checker and the tests. Keep `paper`, `ink`, `muted` and `accent`: the library refuses a style without them.
