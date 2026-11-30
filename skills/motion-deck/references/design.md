# Design: worlds, type, layout, evidence

The look is a system: the same chrome, type roles and spacing on every slide. Variety comes from a change of world per act, and from the content itself.

## Worlds

Set `data-world` on a slide; the stage follows the current slide. Use one world per act. Two or three worlds in a talk is plenty.

| World | Mood | Good for | Background |
| --- | --- | --- | --- |
| `paper` (default) | editorial, calm, precise | the main story, numbers, closing | polyhedra in ink with accent vertices |
| `night` | focused, technical, dramatic | the system at work, loops, live runs, big reveals | polyhedra in light lines |
| `blueprint` | engineering, schematic | architecture, terminals, comparisons, how-it-works | grid plus light polyhedra |
| `sunrise` | warm, human, playful | stories, quotes, history, the people involved | soft gradient |

`html[data-accent]` sets the paper world's accent: `cobalt` (default), `vermilion` or `forest`. `A` cycles it live. Other worlds have their own accent.

To add a world, copy one `[data-world]` block from `engine/deck.css` into the deck's own `deck.css`, rename it, and change the tokens. Keep `--ink` against `--bg` at a contrast of 7:1 or more, and `--accent` and `--ink-2` at 4.5:1 or more on every background the world uses (gradient stops included). Source lines use `--ink-2`, so they stay readable on a projector.

## Type roles

One type system:

- **Geist** (a neo-grotesque sans) for everything people read: semibold 600 for headings with tight tracking, regular 400 for text.
- **Geist Mono** for labels, data and code.

No serif, no italics for effect, and no second display face. Headings balance their lines (`text-wrap: balance`).

| Role | Class | Size on the 1920×1080 stage | Use |
| --- | --- | --- | --- |
| Display | `.display` | 156px, 600, -0.05em | title, section opener, closing |
| Headline | `.h2` | 96px, 600, -0.045em | the claim on most slides |
| Sub-head | `.h3` / `.h4` | 54 / 38px, 600 | inside panels and cards |
| Lead | `.lead` | 34px, 400, `--ink-2` | one sentence of fact under the headline |
| Body | `p` | 29px | support; never smaller than 22px |
| Label | `.kicker`, `.tag`, `.meta`, `.mono` | 15–17px mono, uppercase, `--ink-2` | section labels, numbering, metadata: one voice |
| Source | `.src` | 16px mono, `--ink-2` | the source line under every number |
| Quote | `.quote` | 64px, 500 | someone else's words, in the same sans |

**Headlines are one colour.** Put `<span class="accent">` on the one phrase that matters, such as a number or a verdict, and on about a third of the slides at most.

## Layout

- **Stage:** 1920×1080 with padding 150px top, 140px sides, 130px bottom. The chrome sits in the top 96px and the bottom 80px. Keep content out of both; the check enforces it.
- **Layouts** (put the class on the `<section>`):
  - `l-title`;
  - `l-statement`, which is centred and gets the blur transition;
  - `l-section`;
  - `l-head`: headline, then lead, then content;
  - `l-feature`: left column 680px plus a right visual;
  - `split`: 760px plus the rest;
  - `split-wide`: halves;
  - `l-closing`.
- **Grids:** `.grid-2`, `.grid-3`, `.grid-4`, with gap 30px. Use `.stack` and `.row` for flex.
- **Positions** for one slide (window stacks, burst icons, stickers) go in the deck's `deck.css`, in px on the stage.

## Colour

- The accent is a highlight. Keep it to roughly 10% of a slide: one headline span, the numbers, the active state.
- `--accent-2` is for a second category only, such as a waffle group or a contrasting sticker.
- Status colours `--good`, `--warn` and `--bad` are for states only: passed, waiting, failed.

## Evidence

Real artefacts make the talk credible. Frame them, don't paste them.

- **`.window` with `.bar` and `.body`:** real file excerpts, logs and configs. Lines are `<span class="ln">`; mark lines with `.mark` and `data-anim="mark"`, colour with `.dim`, `.acc`, `.ok` and `.prompt`. Quote files exactly; shorten with an ellipsis line, never rewrite.
- **A terminal:** a `.window` with `.prompt` lines and `data-anim="type"`.
- **Cards and stats:** `.card`, and `.stat` with `.num`, `.what` and `.src`.
- **Stickers and bubbles:** `.sticker` (barely tilted, stamps in), `.bubble` (a small note).
- **Images:** use real screenshots the user gives you. Never use stock photos or emoji. Don't draw fake UI that pretends to be a product screenshot.
- **Icons:** lucide names in `<i data-lucide="name">` (https://lucide.dev/icons). Use them inside `.icon-tile` or inline, and pick the icon from the meaning.

## Not the generic AI look

The bar is a professional, tech-forward deck that is minimal and doesn't read as generated. Anthropic's frontend-design skill names the defaults to avoid, and a test run of this skill added more:

- the same fade-up on every element;
- a gradient wash behind everything;
- emoji bullets;
- four identical cards on every slide;
- grey text on grey;
- an italic serif for subtitles or "voice";
- a two-colour headline on every slide;
- giant outlined numbers behind slides (`.ghost-num` stays in the engine for old decks; leave it out);
- hand-drawn scribbles (the underline is a straight line that draws itself);
- tilted stickers everywhere;
- three label styles on one slide;
- slogan copy (see `story.md` §5).

Use the vocabulary with intent: one signature moment per act, quiet slides between, and a different pattern where the content is different. Restraint is the look: a calm type system, generous space, and motion that explains.
