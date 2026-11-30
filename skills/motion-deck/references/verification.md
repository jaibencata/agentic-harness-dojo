# Verification: prove the deck works before you say it does

You can't watch the deck play: a hidden browser pane pauses animation, and a terminal has no screen. `tools/shoot.py` gives you exact stills of any step or moment, short films, a reel of the whole deck, and a check report. It drives the Chrome already installed, in headless mode, with nothing to install. It serves a deck folder itself on a free localhost port.

## The loop

```bash
python3 <skill>/tools/shoot.py <deck> --check        # 1. must end "summary: OK"
python3 <skill>/tools/shoot.py <deck> --steps        # 2. a still of every step, plus shots/contact.png
```

**1. The check** prints one line per slide: world, steps, transition in, animations used. It measures every step as it looks once that click is done, every box and every line of text. It fails on:

- page errors, including late ones;
- content outside the safe area at any step, or cut off by its box;
- windows, stickers or burst tiles piled on one spot;
- a blank polyhedra background;
- `TODO`s left in the page (outside its comments), `facts.json`, `deck.css` or `deck.js`.

It warns on:

- missing notes, or notes under 25 words;
- more than 70 words on a slide, read as the browser lays the text out. Words set apart only by layout count as one: a margin, two inline-blocks such as `.tag`, or `<tspan>`s placed with x and y. Put a space between them in the markup;
- a click that shows nothing (a `data-step` typo);
- a figure (a count, a big number, a stat, a bar value, a number in a headline) that isn't in `facts.json`, or a slide with figures and no `.src` line;
- three headlines in a row with the same entry;
- hype words or an em dash on a slide (`story.md` §5);
- an accent span in more than 40% of the headlines;
- the display font not loading;
- no WebGL in the checking Chrome, which leaves the polyhedra unchecked;
- a controls item that failed only in the first of two self-test runs (below).

Fix every problem, and read the warnings. A warning can be right to ignore: say why in the report.

It also runs the live deck's controls self-test, which prints one `controls:` line. That line covers:

- every step, stepped through forwards and then back to the start;
- the grid;
- the `B`, `T` and `A` cycles;
- help;
- the presenter window, loaded in a frame and checked for the deck's state over the BroadcastChannel;
- `remote`: the presenter window's `→` key moving the deck, which is the clicker's path.

The line starts with a count of positions: each slide's start plus each step, so it is the summary's slides plus its steps. The presenter window and `remote` wait on headless Chrome's clock, so a self-test that wrote nothing, or failed only those two, runs once more. A failure in both runs is a problem, and so is any other failed item. A failure only the first run had is a warning (`pitfalls.md`).

This is how you prove the controls work without a screen.

**2. Read `shots/contact.png`** (one image with every step) for the flow. The sheet is too small for body text and sources, so also open each slide's last still, `shots/slide-N.K.png` with K its last step, and read it. Look for:

- text overlapping, cut off or too small;
- an element that never appears (a typo in `data-step`);
- the background crowding the text;
- a headline longer than two lines;
- two slides that look the same;
- a world change that doesn't match the act.

**3. Film the signature moments** and read each film's strip:

```bash
python3 <skill>/tools/shoot.py <deck> --film 6.3            # slide 6, step 3: 16 frames 0.1 s apart
python3 <skill>/tools/shoot.py <deck> --film 7.0 --from 6   # the transition from slide 6 into 7
```

Each film writes `film-<spec>.png`, an animated PNG for people, and `film-<spec>-strip.png`, every frame on one sheet with its time. Read the strip: an image viewer, and the Read tool, show only an animated PNG's first frame, the moment before the step starts. Count-ups and typed lines show their in-between values in films and `@t` stills.

**4. Package:**

```bash
python3 <skill>/tools/shoot.py <deck> --reel                          # the whole deck, click by click: shots/reel.png
python3 <skill>/tools/shoot.py <deck> --pdf <deck>/deck.pdf           # one page per slide, every step shown
python3 <skill>/tools/vendor.py <deck>                                # offline copy: vendor/ and index.offline.html
python3 <skill>/tools/shoot.py <deck> --page index.offline.html --check --offline   # proves it needs no network
```

The reel is large: one PNG per frame, about 50 KB each at its default 800×450, a frame every 0.15 s. Use `--max-steps 2` on long decks, and keep `shots/` under about 40 MB.

**5. Present:**

```bash
python3 <skill>/tools/serve.py <deck> --port 8000
```

Then open http://127.0.0.1:8000 in Chrome, press `F` for full screen and `P` for the presenter window. In a Claude Code desktop session you can also open it in the built-in browser. If the pane is hidden, animations pause there; trust the stills.

## The bar: score the deck before reporting

1. **Runs clean:**
   - `--check` OK;
   - the offline check OK;
   - the PDF has one page per slide.
2. **Story:**
   - slide count fits the time (`story.md` §2);
   - every headline is a claim of 10 words or fewer;
   - the copy is plain and specific: no slogans, triplets, metaphors or hype (`story.md` §5). Read every line aloud and ask "could the audience check this?";
   - every number is in `facts.json` with a source and shows a `.src` line;
   - notes on every slide, each starting with a bridge;
   - the arc reads hook → why → how → proof → ask.
3. **Motion:**
   - every slide has an entry;
   - at least five different animations, each with a job;
   - one signature moment per act;
   - cube turns between acts.
4. **Look:**
   - one system throughout: Geist and Geist Mono, one label style, the accent on a third of the headlines at most;
   - none of the generic-AI tells listed in `design.md`;
   - at least two worlds;
   - real artefacts framed as windows or cards;
   - the polyhedra visible on most slides and clear of text.
5. **Controls:** the `controls:` line of `--check` is all ok: steps forward and back, grid, `B`, `T`, `A`, help, remote and presenter sync. `F` (full screen) needs a real browser window; say so if you couldn't try it.
6. **Evidence:** in `<deck>/shots/`:
   - `report.json`;
   - `contact.png` of every step;
   - the reel;
   - films of the signature moments, each with its strip.

## The report to the user

Use `templates/report.md`. It covers:

- how to present: the serve command and the keys;
- the story in one paragraph;
- what is in the deck folder;
- the checks you ran, with their summary lines;
- the facts tagged INFERRED or ASSUMED;
- what you could not check.

Attach `contact.png` and the reel, or point to them.
