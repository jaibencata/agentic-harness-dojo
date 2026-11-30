# <talk title>: deck report

## Present it

```bash
python3 <skill>/tools/serve.py <deck> --port 8000
```

Open http://127.0.0.1:8000 in Chrome. The keys:

- `F` full screen, `P` presenter window, `→` and `←` to step;
- `G` grid, `B` background, `T` transition, `?` help.

Offline: serve the same folder and open `index.offline.html`. Last resort: `deck.pdf`.

## The story

<one paragraph: the claim, the acts, the signature moment of each>

## What's in the folder

- `index.html`, `deck.css`, `deck.js`, `engine/`: the deck;
- `facts.json`: every number with its source and tag;
- `outline.md`: the plan of slides, times and bridges;
- `shots/contact.png`, `shots/report.json`, `shots/reel.png` and films: the evidence;
- `deck.pdf`, `index.offline.html` and `vendor/`: the fallbacks.

## Checks run

- `shoot.py --check`: <summary line>
- `shoot.py --steps`: <number of stills>, looked at: <what you looked for and fixed>
- `shoot.py --page index.offline.html --check --offline`: <summary line>
- `shoot.py --pdf`: <pages for slides>
- Films: <which moments>

## Facts that are not STATED

| Fact | Tag | How it was worked out |
| --- | --- | --- |

## Not checked

<e.g. watching it live in a visible browser, the presenter window on a second screen, the venue projector>
