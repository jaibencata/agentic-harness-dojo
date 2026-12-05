#!/usr/bin/env python3
"""Check, screenshot, film and print a motion-deck deck with the Chrome already installed. No install needed.

DECK is a deck folder (served here on a free localhost port) or a URL of a deck that is already served.

  shoot.py DECK --check              page errors, content outside the safe area or cut off at any step, empty clicks,
                                     notes, figures missing from facts.json, blank background, no WebGL, and TODOs
                                     left in the page, facts.json, deck.css or deck.js
  shoot.py DECK                      every slide finished, plus contact.png (every slide on one sheet)
  shoot.py DECK --steps              every step of every slide, plus contact.png
  shoot.py DECK --spec 4.2 --spec 7  chosen stills: slide.step, or slide.step@seconds for a moment inside a step
  shoot.py DECK --film 4.2           frames of slide 4, step 2: an animated PNG, plus a strip of every frame to read
  shoot.py DECK --film 5.0 --from 4  frames of the transition from slide 4 into slide 5
  shoot.py DECK --reel               the whole deck click by click, as one animated PNG (reel.png)
  shoot.py DECK --pdf deck.pdf       every slide finished, one per page

Options: --out DIR (default DECK/shots; for the skill's own gallery, a new temp folder each run), --size (stills 1920x1080,
         films 960x540, reel 800x450), --page index.html, --frames 16, --dt (films 0.1, reel 0.15), --jobs 4,
         --max-steps N (reel: at most N steps per slide), --chrome-off (hide the deck chrome in stills),
         --offline (block every host but localhost).
--check also runs the controls self-test: every step forward and back, the grid, B/T/A, help, presenter sync,
and the presenter window's → key moving the deck. A self-test that wrote nothing, or failed only the presenter
window or remote (they wait on Chrome's clock), runs once more; a failure only the first run had is a warning.
Exit code 0 when the deck loaded cleanly and checks passed, 1 otherwise. The last line is a one-line summary.
Runs on Python 3.8 or later, standard library only. Set CHROME=/path/to/chrome if Chrome is somewhere unusual.
"""
import argparse
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
import serve  # noqa: E402  (the no-cache server next to this file)

CHROMES = [
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
]
WORDS_WARN = 70  # visible words on one slide, all steps together
NOTES_WARN = 25  # speaker notes shorter than this are a sentence, not notes (story.md asks for 40-90 words)
NUM = re.compile(r'\d[\d,]*(?:\.\d+)?')
# words that make a slide read like a launch video, not an engineering talk (story.md §5)
HYPE = re.compile(r"\b(unlock\w*|unleash\w*|supercharg\w*|seamless\w*|empower\w*|revolutioni\w*|game[- ]chang\w*|cutting[- ]edge|"
                  r"next[- ]level|journey|delve\w*|synerg\w*|effortless\w*|transformative|magic(?:al)?|harness the power|in today's)\b", re.I)


def find_chrome():
    for c in [os.environ.get('CHROME')] + CHROMES + [shutil.which(n) for n in ('google-chrome', 'chromium', 'chrome')]:
        if c and os.path.exists(c):
            return c
    sys.exit('shoot.py: no Chrome found. Set CHROME=/path/to/chrome.')


def page_url(base, page, **query):
    base = base if base.endswith('.html') else base.rstrip('/') + '/' + page
    q = {k: v for k, v in query.items() if v is not None}
    return base + ('?' + urlencode(q) if q else '')


OFFLINE = []  # set by --offline: every host but localhost fails to resolve
# Seconds before a hung Chrome is killed. A still or a frame takes seconds, so it gets 60 s plus three times its
# virtual-time budget. The report, the self-test and the PDF are one load each that grows with the deck (a PDF of
# 105 slides took 47 s on a fast Mac), and a slow network stretches every load, so they get this much:
LONG = 240


def chrome(exe, profiles, url, size, shot=None, dump=False, pdf=None, budget=9000, timeout=None):
    # Headless Chrome now and then hangs on one page. Kill it, try once more, and if it hangs again return nothing:
    # the caller reports the missing file instead of the whole run crashing.
    if shot:
        Path(shot).unlink(missing_ok=True)  # an old still from an earlier run would hide a missing one
    for _ in range(2):
        with tempfile.TemporaryDirectory(dir=profiles) as profile:
            args = [exe, '--headless=new', f'--user-data-dir={profile}', '--hide-scrollbars', '--no-first-run',
                    '--no-default-browser-check', '--mute-audio', f'--window-size={size[0]},{size[1]}',
                    f'--virtual-time-budget={budget}'] + OFFLINE
            if shot:
                args.append(f'--screenshot={shot}')
            if dump:
                args.append('--dump-dom')
            if pdf:
                args += [f'--print-to-pdf={pdf}', '--no-pdf-header-footer']
            args.append(url)
            try:
                return subprocess.run(args, capture_output=True, text=True, timeout=timeout or 60 + 3 * budget / 1000).stdout
            except subprocess.TimeoutExpired:
                print(f'shoot.py: Chrome hung on {url}; ' + ('trying once more' if _ == 0 else 'giving up on it'), file=sys.stderr)
    return ''


def read_report(dom):
    m = re.search(r'<pre id="deck-report"[^>]*>(.*?)</pre>', dom, re.S)
    return json.loads(html.unescape(m.group(1))) if m else None


# ---------- animated PNG: frames are joined without re-encoding (all frames share one IHDR) ----------
def png_chunks(data):
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('not a PNG')
    i = 8
    while i < len(data):
        n = struct.unpack('>I', data[i:i + 4])[0]
        yield data[i + 4:i + 8], data[i + 8:i + 8 + n]
        i += 12 + n


def png_chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_apng(frames, out, delays_ms):
    ihdr, head, body, seq = None, [], [], 0
    for k, f in enumerate(frames):
        chunks = list(png_chunks(Path(f).read_bytes()))
        this = next(d for t, d in chunks if t == b'IHDR')
        if ihdr is None:
            ihdr = this
            for t, d in chunks:  # keep colour chunks (sRGB, iCCP, gAMA) from the first frame
                if t == b'IDAT':
                    break
                if t != b'IHDR':
                    head.append(png_chunk(t, d))
        elif this != ihdr:
            raise SystemExit(f'shoot.py: {f} differs in size or format from the first frame')
        w, h = struct.unpack('>II', this[:8])
        body.append(png_chunk(b'fcTL', struct.pack('>IIIIIHHBB', seq, w, h, 0, 0, min(delays_ms[k], 65535), 1000, 0, 0)))
        seq += 1
        for t, d in chunks:
            if t == b'IDAT':
                if k == 0:
                    body.append(png_chunk(b'IDAT', d))
                else:
                    body.append(png_chunk(b'fdAT', struct.pack('>I', seq) + d))
                    seq += 1
    Path(out).write_bytes(b'\x89PNG\r\n\x1a\n' + png_chunk(b'IHDR', ihdr) + png_chunk(b'acTL', struct.pack('>II', len(frames), 0))
                          + b''.join(head) + b''.join(body) + png_chunk(b'IEND', b''))


def contact_sheet(exe, profiles, out_dir, shots, cols=4, name='contact'):
    """Every image on one sheet, with its label; the sheet's path, or None if Chrome didn't write it."""
    cells = ''.join(f'<figure><img src="{Path(p).name}"><figcaption>{html.escape(label)}</figcaption></figure>' for p, label in shots)
    def height(c):  # the sheet's height with c columns: rows of an image and its caption
        return 48 + (len(shots) + c - 1) // c * (int((1920 - 48 - 18 * (c - 1)) / c * 9 / 16) + 52)

    # Chrome doesn't finish a page much taller than 16,000 px (tried: 16,012 px took 1 s, 16,319 px hung), so a long
    # deck gets more, smaller columns
    while height(cols) > 15000:
        cols += 1
    page = Path(out_dir) / f'{name}.html'
    page.write_text(
        '<!doctype html><meta charset="utf-8"><style>body{margin:0;padding:24px;background:#1b1b1b;font:600 15px ui-monospace,Menlo,monospace;color:#ddd}'
        f'main{{display:grid;grid-template-columns:repeat({cols},1fr);gap:22px 18px}}figure{{margin:0}}img{{width:100%;display:block;border-radius:6px}}'
        'figcaption{margin-top:8px}</style><main>' + cells + '</main>')
    sheet = Path(out_dir) / f'{name}.png'
    chrome(exe, profiles, page.resolve().as_uri(), (1920, height(cols)), shot=str(sheet), budget=3000)
    page.unlink()
    return sheet if sheet.exists() else None


def fact_numbers(deck_dir):
    """Every number in the values of the deck's facts.json (not in ids, sources or tags); None without the file."""
    path = Path(deck_dir) / 'facts.json'
    if not path.exists():
        return None
    found = set()

    def walk(v):
        if isinstance(v, dict):
            for k, x in v.items():
                if k not in ('id', 'source', 'tag', '_how'):
                    walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
        else:
            found.update(float(t.replace(',', '')) for t in NUM.findall(str(v)))
    walk(json.loads(path.read_text()))
    return found


def check(rep, dom, problems, warnings, deck_dir=None):
    gallery = rep.get('gallery')  # the skill's own gallery: short notes and unsourced sample figures are fine
    facts = None
    if deck_dir and not gallery:
        try:
            facts = fact_numbers(deck_dir)
        except ValueError as e:
            problems.append(f'facts.json does not parse: {e}')
    for s in rep['slides']:
        notes, where = [], f"slide {s['n']} ({s['id']})"
        if s['outside']:
            problems.append(f"{where}: " + '; '.join(f"{o['el']} '{o['text']}' {o['why']} at step {o['step']} {o['box']}" for o in s['outside'][:3]))
            notes.append('OUTSIDE')
        if not s['notes']:
            warnings.append(f'{where} has no speaker notes')
            notes.append('no notes')
        elif s['notes'] < NOTES_WARN and not gallery:
            warnings.append(f"{where}: speaker notes are only {s['notes']} words")
        if s['words'] > WORDS_WARN:
            warnings.append(f"{where} shows {s['words']} words (over {WORDS_WARN}; all steps together)")
            notes.append(f"{s['words']} words")
        empty = [str(k) for k in range(1, s['steps'] + 1) if s['durations'][k] == 0]
        if empty:
            warnings.append(f"{where}: click {', '.join(empty)} shows nothing (a data-step number past the one meant?)")
        figures = s.get('figures', [])
        if facts is not None:
            unsourced = [f for f in figures if float(f.replace(',', '')) not in facts]
            if unsourced:
                warnings.append(f"{where} shows {', '.join(unsourced[:6])}, not found in facts.json")
        if figures and not s.get('src') and not gallery:
            warnings.append(f"{where} shows figures ({', '.join(figures[:4])}) but has no .src line")
        text = s.get('text', '')
        slop = sorted({m.group(0).lower() for m in HYPE.finditer(text)}) + (['an em dash'] if '\N{EM DASH}' in text else [])
        if slop:
            warnings.append(f"{where}: {', '.join(slop)} on the slide; write it plainly (story.md §5)")
        print(f"{s['n']:>3} {s['id'][:20]:<20} {s['world']:<9} steps {s['steps']:<2} in: {s['kind']:<5} "
              f"anims: {','.join(s['anims'])[:58]:<58} {' · '.join(notes)}")
    # the same headline entry on three slides or more in a row reads as a template (motion.md)
    heads = [s.get('head', '') for s in rep['slides']] + ['']
    start = 0
    for i in range(1, len(heads)):
        if heads[i] != heads[start]:
            if heads[start] and i - start >= 3:
                warnings.append(f"slides {start + 1}-{i}: every headline enters with '{heads[start]}'; vary the entry")
            start = i
    # the accent marks the one phrase that matters; on most headlines it reads as a template (design.md)
    accented = [str(s['n']) for s in rep['slides'] if s.get('accentHead')]
    if len(accented) >= 4 and len(accented) > 0.4 * len(rep['slides']):
        warnings.append(f"{len(accented)} of {len(rep['slides'])} headlines have an accent span (slides {', '.join(accented)}); "
                        'keep it to the phrase that matters, on about a third of the slides at most')
    bg = re.search(r'data-bg-pixels="(\d+)"', dom)
    if rep.get('bgReady') == 'no-webgl':
        warnings.append('this Chrome has no WebGL, so the engine fell back to the dots background and the polyhedra '
                        'went unchecked (pitfalls.md)')
    elif rep['bg'] == 'polyhedra' and (not bg or bg.group(1) == '0'):
        problems.append('the polyhedra background drew nothing (its module failed to load, or WebGL drew no pixels)')
    loaded = {f.strip('"\'') for f in rep.get('fonts', [])}
    if rep.get('display') and rep['display'] not in loaded:
        warnings.append(f"the display font {rep['display']} didn't load (loaded: {', '.join(sorted(loaded)) or 'none'})")


def controls_items(st):
    """Each item of a controls self-test result, with whether it passed. remote is there only if the presenter was."""
    return [('stepping forward through every step', st['forward']), ('stepping back to the start', st['back']),
            ('the grid', st['grid']), ('the presenter window', st['presenter'])] + list(st['keys'].items())


def controls_failed(st):
    """The items of a controls self-test result that failed."""
    return [name for name, passed in controls_items(st) if not passed]


CLOCKED = {'the presenter window', 'remote'}  # the self-test items that wait on Chrome's virtual clock


def controls_selftest(run, warnings):
    """The controls self-test result, or None if the deck wrote none. run() loads the live deck with ?selftest=1.
    The presenter window and remote wait on ticks of headless Chrome's virtual clock, which a busy machine or a
    cold network can throw out, so a run that wrote nothing, or failed only those, runs once more. Every other
    failure is the deck's and stays. A failure only the first run had becomes a warning; both runs' page errors stay."""
    st = run()
    if st is None or (controls_failed(st) and set(controls_failed(st)) <= CLOCKED):
        retry = run()
        if retry is not None:
            second = dict(controls_items(retry))  # True passed, False failed, missing: not reached
            if st is None:
                warnings.append('controls self-test: the first run wrote nothing, so it ran again '
                                '(a busy machine or a cold network?)')
            else:
                passed = [name for name in controls_failed(st) if second.get(name)]
                unreached = [name for name in controls_failed(st) if name not in second]
                if passed:
                    warnings.append(f"controls self-test: {', '.join(passed)} failed on the first run and passed on "
                                    'the second (a busy machine or a cold network?); if it fails again, it is real')
                if unreached:
                    warnings.append(f"controls self-test: {', '.join(unreached)} failed on the first run, and the "
                                    "second run didn't get that far")
                retry['errors'] = st['errors'] + [e for e in retry['errors'] if e not in st['errors']]
            st = retry
    return st


def leftover_todos(deck_dir, page):
    """A problem for each deck file that still has TODO: the page, facts.json, deck.css and deck.js."""
    found = []
    for name in (page, 'facts.json', 'deck.css', 'deck.js'):
        path = Path(deck_dir) / name
        if not path.is_file():
            continue
        text = path.read_text(encoding='utf-8', errors='replace')  # a stray non-UTF-8 byte mustn't end the run
        if name == page:  # the page's comments are skipped: the scaffold's own says "replace every TODO"
            text = re.sub(r'<!--.*?-->', lambda m: '\n' * m.group(0).count('\n'), text, flags=re.S)
        lines = [i + 1 for i, line in enumerate(text.splitlines()) if 'TODO' in line]
        if lines:
            found.append(f"{name} still has TODO on lines {', '.join(map(str, lines[:12]))}")
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('deck')
    ap.add_argument('--out')
    ap.add_argument('--page', default='index.html')
    ap.add_argument('--size', default=None)
    ap.add_argument('--spec', action='append', default=[])
    ap.add_argument('--steps', action='store_true')
    ap.add_argument('--film')
    ap.add_argument('--from', dest='from_slide')
    ap.add_argument('--frames', type=int, default=16)
    ap.add_argument('--dt', type=float, default=None)
    ap.add_argument('--reel', action='store_true')
    ap.add_argument('--max-steps', type=int, default=99)
    ap.add_argument('--pdf')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--chrome-off', action='store_true')
    ap.add_argument('--offline', action='store_true', help='block every host but localhost, to test index.offline.html')
    a = ap.parse_args()
    # checked before the last run's files are deleted: a run that can't write anything must not delete them
    if a.film and not re.fullmatch(r'[\w-]+\.\d+', a.film):
        sys.exit('shoot.py: --film takes slide.step, for example 4.2')
    if a.size and not re.fullmatch(r'\d+x\d+', a.size.lower()):
        sys.exit('shoot.py: --size takes WIDTHxHEIGHT, for example 1920x1080')
    # an animated PNG shows a frame for 65.5 s at most, and nan fails both comparisons
    if a.frames < 1 or (a.dt is not None and not 0 < a.dt <= 65):
        sys.exit('shoot.py: --frames takes 1 or more, and --dt seconds above 0, at most 65')
    if a.reel and a.film:
        sys.exit('shoot.py: --reel and --film are separate runs')

    exe = find_chrome()
    if a.offline:
        OFFLINE.append('--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1')
    server = None
    if os.path.isdir(a.deck):
        server = serve.serve(a.deck, 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{server.server_address[1]}/'
        out = Path(a.deck) / 'shots'
        if (Path(a.deck) / 'SKILL.md').exists() and not a.out:
            # the skill's own gallery writes its evidence to a new temp folder, never into the skill, so two runs
            # at once never overwrite each other
            out = Path(tempfile.mkdtemp(prefix='motion-deck-selftest-'))
            print(f'evidence for this run: {out}')
    else:
        base = a.deck
        out = Path('shots')
    out = Path(a.out) if a.out else out
    out.mkdir(parents=True, exist_ok=True)
    # what this run makes besides report.json and its stills or frames. The last run's files are deleted before
    # Chrome first starts, so a run that stops early or loses a still can't leave one to pass for this run's.
    stills = a.spec or a.steps or not (a.check or a.pdf)  # stills, when the run is not a reel or a film
    if a.reel:
        made = ['reel.png']
    elif a.film:
        film = f"film-{a.film}{'-from-' + a.from_slide if a.from_slide else ''}"
        made = [film + '.png', film + '-strip.png']
    elif stills:  # chosen stills get their own sheet, so contact.png stays the sheet of every step
        made = ['specs.png' if a.spec else 'contact.png']
    else:
        made = []
    for f in ['report.json'] + made:
        (out / f).unlink(missing_ok=True)
    # recordings are big (one PNG per frame): the reel defaults to 800x450 and a frame every 0.15 s
    size = tuple(int(v) for v in (a.size or ('800x450' if a.reel else '960x540' if a.film else '1920x1080')).lower().split('x'))
    if a.dt is None:
        a.dt = 0.15 if a.reel else 0.1
    profiles = tempfile.mkdtemp(prefix='shoot-')
    chrome_flag = '0' if a.chrome_off else None
    url = lambda **q: page_url(base, a.page, **q)  # noqa: E731
    problems, warnings, summary = [], [], ''

    try:
        dom = chrome(exe, profiles, url(capture='1', report='1'), (1920, 1080), dump=True, timeout=LONG)
        rep = read_report(dom)
        if rep is None:
            print('shoot.py: the page never wrote its report. Is the engine loading? Open the deck and look at the console.')
            if made:
                print(f"shoot.py: {' and '.join(made)} not made")
            print('summary: FAILED, no report')
            return 1
        # read once the page settled: without WebGL the background module marks it, and it may load after the report
        ready = re.search(r'<html[^>]*\sdata-bg-ready="([^"]*)"', dom)
        rep['bgReady'] = ready.group(1) if ready else ''
        (out / 'report.json').write_text(json.dumps(rep, indent=1))
        problems += [f'page error: {e}' for e in rep['errors']]
        late = re.search(r'<html[^>]*\sdata-errors="(\d+)"', dom)
        if late and int(late.group(1)) > len(rep['errors']):
            problems.append(f"{int(late.group(1)) - len(rep['errors'])} page error(s) after the report was written: open the deck and read the console")
        if a.check:
            check(rep, dom, problems, warnings, a.deck if os.path.isdir(a.deck) else None)
            # the controls: every step forward and back, grid, B/T/A, help, and the presenter window's sync
            def selftest():
                st_dom = chrome(exe, profiles, url(selftest='1'), (1920, 1080), dump=True, budget=20000, timeout=LONG)
                m = re.search(r'<pre id="deck-selftest"[^>]*>(.*?)</pre>', st_dom, re.S)
                return json.loads(html.unescape(m.group(1))) if m else None
            st = controls_selftest(selftest, warnings)
            if st is None:
                problems.append('the controls self-test wrote nothing: the deck has an engine older than this tool '
                                '(refresh it: new_deck.py <deck> --update-engine), or the live deck failed to start '
                                'or ran out of time')
            else:
                ok = lambda v: 'ok' if v else 'FAILED'  # noqa: E731
                # a position is a slide's start or one of its steps, so this count is the summary's slides plus steps
                n = len(rep['slides'])
                print(f"controls: {st['visited']}/{st['states']} positions forward ({n} slides + {st['states'] - n} steps), "
                      f"back {ok(st['back'])}, grid {ok(st['grid'])}, "
                      + ', '.join(f'{k} {ok(v)}' for k, v in st['keys'].items()) + f", presenter sync {ok(st['presenter'])}")
                problems += [f'controls self-test: {name} failed' for name in controls_failed(st)]
                problems += [f'page error during the controls self-test: {e}' for e in st['errors'] if e not in rep['errors']]
            if os.path.isdir(a.deck):
                problems += leftover_todos(a.deck, a.page)

        jobs, delays = [], []
        times = lambda span: [round(i * a.dt, 3) for i in range(int(span / a.dt) + 2)]  # noqa: E731
        if a.pdf:
            pdf = Path(a.pdf)
            # Chrome writes a .part file that replaces the PDF only once it is complete: a failed run leaves the last
            # good PDF in place, and doesn't pass it off as new
            part = pdf.with_name(pdf.name + '.part')
            part.unlink(missing_ok=True)
            chrome(exe, profiles, url(print='1'), (1920, 1080), pdf=str(part.resolve()), budget=20000, timeout=LONG)
            if part.exists():
                part.replace(pdf)
                data = pdf.read_bytes()
                pages = len(re.findall(rb'/Type\s*/Page[^s]', data))
                print(f'pdf: {pdf} ({len(data) // 1024} KB, {pages or "?"} pages for {len(rep["slides"])} slides)')
                if pages and pages != len(rep['slides']):
                    warnings.append(f'the PDF has {pages} pages for {len(rep["slides"])} slides')
            else:
                problems.append('Chrome wrote no PDF')
        if a.reel:
            for s in rep['slides']:
                n = s['n']
                span = s['durations'][0] if n == 1 else max(s['transition'], s['enter'] + s['durations'][0])
                for t in times(span):
                    jobs.append((url(capture=f'{n}.0@{t}', chrome=chrome_flag, **({'from': str(n - 1)} if n > 1 else {})), out / f'reel-{len(jobs):04d}.png'))
                    delays.append(int(a.dt * 1000))
                delays[-1] = 900
                for k in range(1, min(s['steps'], a.max_steps) + 1):
                    for t in times(s['durations'][k]):
                        jobs.append((url(capture=f'{n}.{k}@{t}', chrome=chrome_flag), out / f'reel-{len(jobs):04d}.png'))
                        delays.append(int(a.dt * 1000))
                    delays[-1] = 700
            delays[-1] = 2000
        elif a.film:
            for k in range(a.frames):
                q = {'capture': f'{a.film}@{round(k * a.dt, 3)}', 'chrome': chrome_flag}
                if a.from_slide:
                    q['from'] = a.from_slide
                jobs.append((url(**q), out / f'film-{a.film}-{k:03d}.png'))
                delays.append(int(a.dt * 1000))
            delays[-1] = 1200
        elif stills:
            specs = list(a.spec)
            if not specs:
                for s in rep['slides']:
                    specs += [f"{s['n']}.{k}" for k in range(s['steps'] + 1)] if a.steps else [str(s['n'])]
            for spec in specs:
                q = {'capture': spec, 'chrome': chrome_flag}
                if a.from_slide:
                    q['from'] = a.from_slide
                name = f"slide-{spec.replace('@', '-at-')}{'-from-' + a.from_slide if a.from_slide else ''}.png"
                jobs.append((url(**q), out / name))

        if jobs:
            with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as pool:
                list(pool.map(lambda j: chrome(exe, profiles, j[0], size, shot=str(j[1])), jobs))
            missing = [str(p) for _, p in jobs if not Path(p).exists()]
            problems += [f'no screenshot: {m}' for m in missing]
            if missing:
                problems.append(f"{' and '.join(made)} not made: {len(missing)} of {len(jobs)} "
                                f"{'frames' if a.reel or a.film else 'stills'} missing")
            elif a.reel or a.film:
                write_apng([p for _, p in jobs], out / made[0], delays)
                strip = ''
                if a.film:
                    # an image viewer (and the Read tool) shows only an animated PNG's first frame: the strip shows them all
                    sheet = contact_sheet(exe, profiles, out, [(p, f'{k * a.dt:.2f} s') for k, (_, p) in enumerate(jobs)],
                                          name=Path(made[1]).stem)
                    if sheet:
                        strip = f'; every frame on one sheet, to read: {sheet}'
                    else:
                        problems.append(f"no strip of the film's frames: Chrome didn't write {out / made[1]}")
                for _, p in jobs:
                    Path(p).unlink()
                print(f'{"reel" if a.reel else "film"}: {out / made[0]} ({len(jobs)} frames, {sum(delays) / 1000:.1f} s, '
                      f'{(out / made[0]).stat().st_size // 1024} KB){strip}')
            else:
                sheet = contact_sheet(exe, profiles, out, [(p, Path(p).stem.replace('slide-', '')) for _, p in jobs],
                                      name=Path(made[0]).stem)
                print(f'stills: {len(jobs)} in {out}/' + (f', all on one sheet: {sheet}' if sheet else ''))
                if not sheet:
                    problems.append(f"no contact sheet: Chrome didn't write {out / made[0]}")
        summary = f"{len(rep['slides'])} slides, {sum(s['steps'] for s in rep['slides'])} steps"
    finally:
        shutil.rmtree(profiles, ignore_errors=True)
        if server:
            server.shutdown()

    for w in warnings:
        print('warning:', w)
    for p in problems:
        print('problem:', p)
    print(f"summary: {'OK' if not problems else 'FAILED'}, {summary}, {len(problems)} problems, {len(warnings)} warnings")
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
