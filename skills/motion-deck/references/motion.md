# Motion: what each animation is for

Motion is how the slide explains itself. Each animation has a job, so pick it from what the content does, not from variety.

## The vocabulary (`data-anim`)

| Name | What it does | Use it for | Avoid |
| --- | --- | --- | --- |
| `lines` | each line rises out of a mask | headlines, statements | body text |
| `words` | words resolve from a blur | subtitles, quotes | long paragraphs |
| `chars` | letters flip up | one short word or name | anything long |
| `type` | text types itself (plain text: markup inside is flattened) | terminal commands, a file line | more than one line at once |
| `rise` | slides up and fades in; `data-from="left"` and so on change the direction | body, kickers, single cards | everything on a slide |
| `fade` | fades in | quiet supporting elements, table rows | the main point |
| `pop` | scales up with a bounce | a definition card, one icon | serious or sad content |
| `blur` / `focus` | comes into focus | a reveal, the answer to a question | |
| `stamp` | slams in, tilted (`data-rot` sets the angle) | stickers, a verdict, a headline from the press | more than three a slide |
| `tilt` | swings in from a 3D angle | a window or screenshot | text blocks |
| `mark` | a highlighter sweeps under it | the line in a file that matters, a key phrase | whole paragraphs |
| `draw` | an SVG stroke draws itself | underlines (`.scribble`), arrows, rules, chart lines | filled shapes |
| `count` | the number counts up | every number that matters: `data-to`, `data-from-value`, `data-decimals`, `data-prefix`, `data-suffix`, `data-format="plain"` | years, IDs |
| `stagger` | children rise one after another | lists, card rows, chips, meta | |
| `cascade` | children fly in diagonally, as a pile | stacked windows, stat cards | text lists |
| `wall` | children pop from the centre outwards | mosaics, many small items | fewer than 12 items |
| `bars` | bar fills grow, then values appear | `.bars` charts | |
| `burst` | children fly out from the centre to their places | icon tiles round a headline | content people must read |

Steps for widgets (`ring`, `pipeline`, `waffle`) are built in; see `patterns.md`.

## Timing

- **The entry runs when the slide arrives:** elements with no `data-step` animate in document order, 0.13 s apart.
- **`data-at="0.8"`** pins an element to 0.8 s into its step; `data-gap` changes the gap to the next one. Pin anything that should wait for something else, for example a count after its card lands.
- **Keep an entry under about 2.5 s.** The speaker shouldn't wait for the slide.
- **Order:** kicker, then headline (`lines`), then lead (`rise`), then content (`stagger` or `cascade`), then sources (`fade`).

## Steps: what the speaker clicks through

- **`data-step="1"`** makes an element wait for the first click. A container's step applies to everything inside it.
- **Use steps when the speaker talks to each item in turn:** stages of a loop, rows of a comparison, bullets, terminal commands, waffle groups.
- **`data-swap` on a container:** each child replaces the one before it on its own step (the first child has no step). The engine stacks the children in one cell. Use it for a persistent stage whose explanation changes, like the ring's side panel.
- **Number steps 1, 2, 3 with no gaps.** The engine grows a slide's steps to the highest `data-step` it finds, so a typo (`9` meant as `2`) adds empty clicks; `--check` warns "click k shows nothing".
- **Back (`←`)** reverses one step. Arriving from the next slide shows every step done.

## Transitions between slides

`T` cycles the mode live. `auto` picks one per slide:

| Into a slide that… | Auto picks | Why |
| --- | --- | --- |
| starts a new act (its `data-section` differs) | `cube` | the deck turns, so the audience feels the change of act |
| is an `l-statement` | `blur` | a focus pull for the sentence that matters |
| anything else | `rise` | quiet and quick |

Force one with `data-transition`:

- `card`: the slide flies in as a card, for the next item in a series;
- `push`: a hard cut sideways, for before and after;
- `zoom`: diving into a detail;
- `fade`;
- `none`.

## The motion budget

- **One signature moment per act:** a widget walked step by step, a cascade of real windows, a big count-up, a burst. That is what people remember.
- **Quiet slides between:** `lines` plus `rise` is enough.
- **Vary the headline entry.** `lines` suits most headlines. Use `chars` for a short section title, `words` for a quote-like claim, and `blur` or `focus` for a reveal. Three slides in a row with the same entry read as a template, and `--check` warns about it.
- **No motion for decoration only.** If it doesn't reveal, compare, count, connect or emphasise, cut it.
- **Reduced motion is automatic:** `prefers-reduced-motion` turns transitions into fades and stills the background.

## Custom motion

For a slide that needs more, add a hook in the deck's `deck.js` that adds tweens to that slide's timelines:

```js
DECK.hook('slide-id', ({ el, tls }) => {
  tls[2].to(el.querySelector('.arrow'), { x: 300, duration: 0.8, ease: 'power2.inOut' });
});
```

Rules for hooks, so steps reverse and stills can seek:

- **Add tweens to a timeline:** `tls[k].from`, `tls[k].to`, `tls[k].fromTo` and `tls[k].set(el, { attr: {...} })`.
- **Never a bare `gsap.from`:** it plays once at build time and never reverses.
- **Never `call()`.**
- **Hide with `opacity`,** as `data-swap` does, not with `autoAlpha`, `visibility` or `display`. The check reads the slide's words once every step is done, and text hidden those ways drops out of the word count and the writing lint.
- **New clicks:** asking for `tls[k]` past the slide's last step adds the steps up to `k`, so a hook can add its own.

To add a vocabulary word, write `MOTION.name = el => gsap.from(el, {...})` in `deck.js`. The engine adds what it returns to the element's step.
