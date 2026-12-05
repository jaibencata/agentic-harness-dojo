# Engine reference

The engine is the `engine/` folder that `tools/new_deck.py` copies into each deck. Don't change it while making a deck: put deck styles in `deck.css` and custom motion in `deck.js`, and report an engine bug with the fix you propose (`SKILL.md` rule 6). An engine fix is a task of its own, made with the user's yes:

1. Make it in a clone or worktree of the skill's repository, on a branch, never in the installed skill folder (`<skill>`). Call that copy `<copy>`.
2. Run the gallery check from it: `python3 <copy>/tools/shoot.py <copy> --page patterns/index.html --check`. If you changed a tool, also run `python3 <copy>/tools/test_tools.py`.
3. Refresh a deck from it: `python3 <copy>/tools/new_deck.py <deck> --update-engine`. The deck then runs an engine fix that isn't merged yet: say so in its report, and refresh it from `<skill>` again once the fix is installed.

A refreshed engine can expect markup an older deck lacks. One case: the `.pron` label now needs a space before its `<b>` (`/HAR-nis/ <b>noun</b>`); without it the gap shrinks from 18 px to 6 px.

## Files and load order

`index.html` loads, in this order:

1. the fonts (fontsource 5.3.0) and `engine/deck.css`, then `deck.css`;
2. the import map for three.js 0.187.0. It also redirects `three.core.js` to the minified file, and carries integrity hashes;
3. GSAP 3.15.1 with SplitText, DrawSVGPlugin, MotionPathPlugin and CustomEase, then lucide 1.76.0, all pinned with SRI;
4. `engine/motion.js`, `engine/widgets.js`, `engine/deck.js`, then the deck's `deck.js`;
5. `engine/bg-polyhedra.js` as a module.

These keep their own licenses: three.js (MIT), lucide (ISC), the Geist fonts (OFL-1.1), and GSAP under GSAP's standard no-charge license (https://gsap.com/standard-license), which is free but not open source. This repo ships none of their files; `tools/vendor.py` copies them into a deck for offline use, so a shared deck carries them under those licenses.

To add a library, pin an exact version on jsDelivr and add its SRI hash:

```
curl -s URL | openssl dgst -sha384 -binary | openssl base64 -A
```

## Slide attributes (`<section class="slide">`)

| Attribute | Meaning |
| --- | --- |
| `id` | the slide's name, used by hooks, `?capture=` and the report |
| `data-section` | act number such as `"02"`. Shown in the chrome; a change triggers the cube transition |
| `data-kicker`, `data-label` | chrome text top left and top right |
| `data-world` | `paper`, `night`, `blueprint` or `sunrise` |
| `data-transition` | force the transition into this slide |
| `data-bg` | `polyhedra`, `dots` or `off` for this slide |
| `data-chrome="off"` | hide the chrome (full-bleed slides) |
| `data-steps` | the minimum number of steps (widgets and hooks add their own) |
| `class="l-…"` | the layout: `l-title`, `l-statement`, `l-section`, `l-head`, `l-feature`, `split`, `split-wide`, `l-closing` |

## Element attributes

| Attribute | Meaning |
| --- | --- |
| `data-anim` | an animation from `motion.md` |
| `data-step="n"` | appears on click n; inherited by children; 0 means with the slide |
| `data-at`, `data-gap` | seconds into its step; gap to the next element in the same step |
| `data-duration`, `data-stagger` | override the animation's length and stagger |
| `data-from` | `rise` only: `up` (default), `down`, `left` or `right` |
| `data-rot` | `stamp` only: the starting angle in degrees (default -4) |
| `data-to`, `data-from-value`, `data-decimals`, `data-prefix`, `data-suffix`, `data-format="plain"` | `count` only: the target, the start (default 0), decimals, text before and after, and no thousands separator |
| `data-swap` | on a container: each child replaces the one before it on the child's step. The engine adds the class `swap`, which stacks the children in one cell |
| `data-widget` | `ring` (`data-items`, `data-center`, `data-sub`, `data-close`), `pipeline` (`data-items`, `data-notes`) or `waffle` (`data-groups`, `data-cols`, `data-step-from`); see `patterns.md` |
| `data-avoid` | the background keeps clear of it (text elements are avoided already) |
| `data-bleed` | decoration allowed to leave the safe area |
| `<aside class="notes">` | speaker notes, shown in the presenter window |

## Keys

| Key | Action |
| --- | --- |
| `→` Space PageDown Enter, a click, or a swipe | next step, then the next slide |
| `←` PageUp | back one step |
| `Home` `End` | first and last slide |
| `G` | grid of every slide: arrows and Enter to jump |
| `P` | presenter window: notes, the next step's preview, a timer (`R` resets it), Back and Next buttons. It stays in sync through a BroadcastChannel |
| `B` | background: polyhedra, dots, off |
| `T` | transition: auto, rise, card, cube, blur, push, zoom, fade, none |
| `A` | accent on paper slides: cobalt, vermilion, forest |
| `F` | full screen |
| `H` | hide the chrome |
| `?` | help |
| `Esc` | close |

The bottom bar shows the audience's keys, B, T, G, `?` and the arrows, and they are clickable. A and P are for the speaker and are listed in the help. Remote clickers send PageUp and PageDown, which work in the deck and in the presenter window. The presenter's previews take no clicks, so a stray click can't steal the clicker's focus.

## URL

| URL | What it shows |
| --- | --- |
| `#/7/2` | slide 7 at step 2; it survives a reload |
| `?presenter` | the presenter window (`P` opens it) |
| `?follow=1&chrome=0` | a mirror of the live deck, used inside the presenter window |
| `?print` | every slide finished, one per 1920×1080 page; used by `shoot.py --pdf` |
| `?capture=7.2@0.4` | a still of slide 7, step 2, 0.4 s in. `7.2` means the step finished; `7` means the last step |
| `?capture=…&from=6` | a frame of the transition from slide 6 |
| `&chrome=0` | hide the chrome in stills |
| `&report=1` | write the JSON report that `shoot.py` reads |
| `?selftest=1` | the controls self-test that `shoot.py --check` runs (every step forward and back, grid, B/T/A, help, presenter sync and its → key) |
| `?t=cube`, `?bg=dots`, `?accent=vermilion` | start with that transition, background or accent |

## JavaScript

| Call | What it does |
| --- | --- |
| `DECK.hook(id, ({ el, tls, steps }) => …)` | add tweens to a slide's step timelines; `tls[0]` is the entry, and asking for `tls[k]` past the last step adds the steps up to `k` |
| `DECK.atFinished(i, fn)` | run `fn` with slide `i` shown finished, then put it back exactly as it was (the background measures slides this way) |
| `MOTION.name = el => gsap.from(...)` | a new `data-anim` word |
| `WIDGETS.name = (el, { entry }) => ({ steps, animate(tls) {…} })` | a new widget |
| `DECK.next()`, `DECK.prev()`, `DECK.go(i, step)` | navigate; `i` counts from 0 |
| `DECK.on('slide' or 'step' or 'theme' or 'bg' or 'capture' or 'print', fn)` | events |
| `DECK.errors` | page errors |
| `DECK.background.layout(i)` | where the polyhedra go on slide `i` |
| `html[data-ready]`, `[data-bg-ready]`, `[data-bg-pixels]` | flags the tools read |

## How it works, briefly

- **Stage:** a fixed 1920×1080 stage, scaled to the window.
- **Steps:** each slide's steps are paused GSAP timelines built from the attributes. `from` tweens hide elements until their step, so stepping back reverses exactly and a still can seek any moment.
- **Transitions:** timelines on the two slides (`cube` and `card` treat the whole slide as a 3D object).
- **The background:** drawn in three.js, laid out per slide away from the content and the chrome. Each slide is measured once, as it looks finished, so the shapes sit in the same places live, in stills and in print.
- **Worlds:** each slide carries its own `data-world` (the page's default when it has none), so a slide keeps its colours while the deck turns between acts.
- **Stills:** in capture and print modes it is drawn once into a 2D canvas, because headless Chrome doesn't show WebGL canvases.
