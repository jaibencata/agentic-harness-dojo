# Pitfalls: symptom → cause → fix

| Symptom | Cause | Fix |
| --- | --- | --- |
| Animations don't move in the browser pane, and screenshots show slides half-built | a hidden pane or background tab pauses `requestAnimationFrame` | judge motion from `shoot.py` stills and films; open the deck in a visible Chrome window to watch it |
| The background is blank in screenshots or the PDF | headless Chrome and print don't present WebGL canvases | the engine copies stills to a 2D canvas in capture and print modes; keep `bg-polyhedra.js` unchanged |
| The polyhedra never show, only the dots background, and `--check` warns that Chrome has no WebGL (`shots/report.json` has `"bgReady": "no-webgl"`) | no WebGL in that browser (a remote desktop, or a blocklisted GPU) | the engine falls back to the dots background by itself; nothing to fix in the deck. Present from a browser with WebGL to get the polyhedra |
| A headline breaks into lines in odd places | SplitText measured before the fonts loaded | the engine waits for every family in the `--font-*` variables; a new font goes into those variables, not straight into a rule |
| An element appears clicks late, or a click shows nothing | a `data-step` typo: the engine grows the slide's steps to the highest number it finds, so `9` meant as `2` adds seven empty clicks | `--check` warns "click k shows nothing"; fix the number |
| An element never appears | it sits inside a swap child that is already gone, or inside an element of a later step | stills of every step (`--steps`) show it |
| A film looks frozen on one frame | image viewers, and the Read tool, show only an animated PNG's first frame | read `film-…-strip.png`: every frame on one sheet, with its time |
| Windows, stickers or burst tiles pile up on one spot | the positions came from a stylesheet that wasn't copied | the engine places up to four windows, three stickers and ten tiles; `--check` flags a pile |
| `unknown data-anim` in the report | a typo, or a custom word defined after the build | define `MOTION.x` at the top level of `deck.js`, which loads before any slide is built |
| Clicking back leaves an element visible | a hook used `call()` or set state outside a timeline | use `tls[k].set(el, { attr: {...} })` and `to`/`from` tweens; they reverse |
| Content flagged OUTSIDE | it runs into the chrome bands (top 96px, bottom 80px) or the 40px side margins | shorten the text, use a smaller role (`.h3` and not `.h2`), or move it up; mark real decorations `data-bleed` |
| The cube or card turn shows a blank face | the slide has no background of its own during the turn | handled: `.is-face` and `.is-card` paint the world's background; for a custom background, also set it on `.slide.is-face` |
| A count-up shows "0" in the PDF | `data-to` is missing and the text isn't a number | always set `data-to` (and `data-decimals` or `data-suffix`) |
| The pipeline line draws in dashes | a stretched SVG (`preserveAspectRatio="none"`) combined with `vector-effect: non-scaling-stroke`, so DrawSVG measures the wrong length (fixed in the widget) | a stretched SVG is fine for a `.scribble`; don't add `non-scaling-stroke` to a path you `draw` |
| The ring's labels clip at the edges | long stage names on the left and right nodes | keep stage names to about 10 characters, or give the ring column more room |
| A three.js error about `three.core.js` | the import map is missing the redirect or the integrity entry | copy the scaffold's import map exactly; add-ons must use the same three version |
| A library loads but its plugin is undefined | the plugin script didn't load, or it wasn't registered | GSAP plugins load after `gsap.min.js` and register in `engine/motion.js`; keep the order |
| A recording or still run prints "Chrome hung on …" | headless Chrome now and then stalls on one page, more often under heavy load | handled: `shoot.py` kills a still or a frame after 87 s (the report, the self-test and the PDF after 240 s) and tries once more; one that hangs twice is reported as missing, never replaced by an older file, and the run then makes no sheet, film or reel. Rerun the same command, ideally with nothing else heavy running |
| `--check` warns that `remote` or the presenter window "failed on the first run and passed on the second" | those two wait on ticks of headless Chrome's virtual clock, which runs on while real work is slow: a busy machine, or a cold network right after a pause | handled: `shoot.py` runs the self-test once more and keeps the first failure as a warning. A failure in both runs is a problem, and real; the other controls are never retried |
| `--check` warns that the display font didn't load, and a rerun is clean | every check loads the fonts, GSAP and three.js from jsDelivr into a fresh Chrome profile, so a network blip can lose one file | rerun; only a warning that repeats is about the deck. A copy that needs no network: `vendor.py`, then `--page index.offline.html --check --offline` |
| An old version shows after an edit | the browser cached it | serve with `tools/serve.py`, which turns caching off; `python3 -m http.server` caches |
| Fonts missing offline | `vendor.py` wasn't run, or the deck uses a font outside the scaffold's list | run `vendor.py` again after adding fonts; check with `--offline` |
| Venue Wi-Fi fails | the CDN can't be reached | present from `index.offline.html`; keep `deck.pdf` as the last resort |
| The talk runs long | too many slides or steps for the slot | the time table in `story.md` §2; cut slides, not speaking speed |
