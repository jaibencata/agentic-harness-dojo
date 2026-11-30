# Patterns: which slide shape for which content

Every pattern is a working slide in `patterns/index.html`, between `<!-- PATTERN: name -->` comments. To use one:

1. Read that block.
2. Copy it into your deck.
3. Change the `id`, the `data-*` chrome attributes and the text.
4. Keep the classes and the `data-anim` choices unless you have a reason to change them.

Everything a pattern needs is in its markup and the engine. The gallery has no styles of its own.

- **Built-in positions:** up to four stacked windows, three stickers and ten burst tiles, set with `nth-child`.
- **Moving one:** set `left` and `top` in the deck's `deck.css`, by class, or in a `style` attribute.
- **Don't style by `id`:** the grid view's thumbnails drop ids.

`--check` flags windows, stickers or tiles piled on one spot.

To see them move, serve the skill folder and open `/patterns/`:

```
python3 <skill>/tools/serve.py <skill> --port 8601
```

| Pattern (gallery id) | Use when the content is… | Key markup |
| --- | --- | --- |
| `title` | the opening: the talk's claim | `l-title`, `.tag`, `.display` (one accent word at most), `.sub` (one plain sentence of fact), `.meta`, `svg.rule` |
| `statement` | one sentence to remember; the turn of the story | `l-statement` (blur transition); `.u` with `svg.scribble`, a straight underline that draws itself under the key word |
| `section` | the start of an act | `l-section`, `.kicker`, a short `.display` title with `chars`; new `data-section` (cube transition), maybe a new world |
| `big-number` | one figure that carries the slide | `.big-num` with `data-anim="count"`, `.lead`, `.src` |
| `stat-grid` | three or four figures from one source | `.grid-4` with `cascade`; `.card.stat` with `.num[data-anim=count]`, `.what` and `.src` |
| `cards` | three parallel ideas | `.grid-3` with `stagger`; `.card` with `.icon-tile` and a lucide icon (a card that leads with an icon stacks with even gaps) |
| `ring` | a process that repeats (a loop, a cycle) | `svg.ring[data-widget=ring]` with `data-items="A|B|C"`, `data-center`, `data-sub` (`data-close="false"` stops at the last stage); a `data-swap` panel with one `<article data-step="k">` per stage |
| `pipeline` | a process that ends (stages in order) | `div.pipeline[data-widget=pipeline]` with `data-items` and `data-notes` |
| `waffle` | a count you want people to see (one tile per item), split into groups | `div.waffle[data-widget=waffle]` with `data-groups="Passed:600|Failed:40"`, `data-cols`, `data-step-from` |
| `feature` | one item of a series, with the proof as a pile of windows | `l-feature`, `.kicker`, `.chips` with `wall`; `.stack-windows` (up to four `.window`s, placed for you) with `cascade` |
| `file` | the exact lines of a real file that matter | `.window` with `.ln` spans; `.ln.mark` with `data-anim="mark"` and `data-step` |
| `terminal` | a command and its result | `.window` with `.ln.prompt[data-anim=type]` and output lines `fade`d in on the same step |
| `bars` | a few values compared | `.bars[data-anim=bars]` with `.bar` (`--v` from 0 to 1) and `<b>value</b><i></i><span>label</span>` |
| `dot-table` | options compared on criteria | `table.dot-table`, rows `data-step` with `fade`, cells `.dot.full`, `.dot.half` or `.dot` |
| `stage` | several beats sharing one picture | `split` with a `data-swap` panel, and a `.stickers` pile of up to three `.sticker`s that `stamp` in on the steps |
| `quote` | someone else's words | `.quote` with `words`, `.cite` |
| `definition` | a term the talk depends on | `.definition` with `pop` |
| `timeline` | dated milestones | `.timeline` with `stagger`; `.when`, `.what`, `.more` |
| `bullets` | three to five points with one proof beside them | `split-wide`; `ul.bullets` with `li[data-step][data-anim=rise][data-from=left]`; a `.window` that `tilt`s in |
| `burst` | everything this touches, round one idea | `l-statement` with `.burst[data-anim=burst]` of up to ten `.icon-tile`s, placed for you |
| `closing` | the ask | `l-closing`, `.display`, `.ask` with `stagger` |

## Choosing

- **Match the pattern to the content's shape.** A loop gets a ring, an ordered process a pipeline, an option comparison a dot table, a value comparison bars, a pile of proof windows.
- **Use the same pattern twice in a row only for a series:** consecutive `feature` slides with `data-transition="card"` read as items of one set.
- **Each act needs one signature slide:** a widget, a `feature` cascade, a `big-number`, or a `stage`. The rest of the act can be `l-head` plus a simple component.
- **Copy the gallery's markup, not its text.** The gallery's sentences describe the patterns; your deck says your claims.
