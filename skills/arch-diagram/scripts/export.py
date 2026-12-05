#!/usr/bin/env python3
"""export.py - export a .drawio diagram with the draw.io desktop CLI.

Usage:
  python3 export.py <file.drawio> <out.drawio.png|out.png|out.svg|out.pdf> [--scale 2] [--page 1] [--transparent]
  python3 export.py --check      # is draw.io desktop there, and are Geist and Geist Mono installed?

The format comes from the output extension. A name ending in .drawio.png or .drawio.svg embeds the
diagram in the image (draw.io's -e), so one file shows as a picture on GitHub and in docs and
reopens as the editable diagram in draw.io and the VS Code draw.io extension.

Use scale 1 for the render-and-look preview (judge it at real size) and write previews to a
temporary folder, not beside the source.

The export goes to a temporary file that replaces the output only when draw.io wrote it, so a
failed export leaves any earlier output as it was.

Adapted from drawio-design (Mitchell Stares, MIT): embedding, the safe write, --check and the
default sandbox are new.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Standard install locations, tried when draw.io is not on PATH. All absolute: a relative path would let a
# file planted in the current folder run as draw.io.
_KNOWN = [
    Path('/Applications/draw.io.app/Contents/MacOS/draw.io'),
    Path.home() / 'Applications' / 'draw.io.app' / 'Contents' / 'MacOS' / 'draw.io',
]
if os.name == 'nt':
    _KNOWN += [Path(os.environ[v]) / sub / 'draw.io.exe'
               for v, sub in (('ProgramFiles', 'draw.io'), ('LOCALAPPDATA', 'Programs/draw.io')) if os.environ.get(v)]


def find_drawio() -> str | None:
    """The draw.io desktop executable: $DRAWIO, then PATH (drawio, draw.io), then standard install locations."""
    env = os.environ.get('DRAWIO')
    if env and Path(env).is_file():
        return env
    exe = shutil.which('drawio') or shutil.which('draw.io')
    if exe:
        return exe
    return next((str(p) for p in _KNOWN if p.is_file()), None)


FONT_DIRS = [Path.home() / 'Library' / 'Fonts', Path('/Library/Fonts'), Path('/System/Library/Fonts'),
             Path.home() / '.local' / 'share' / 'fonts', Path.home() / '.fonts', Path('/usr/share/fonts'),
             Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts',
             Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft' / 'Windows' / 'Fonts']


def geist_installed() -> tuple[bool, bool]:
    """(Geist, Geist Mono) installed? Either fontconfig or the usual font folders may know."""
    sans = mono = False
    fc = shutil.which('fc-list')
    if fc:
        fams = subprocess.run([fc, ':', 'family'], capture_output=True, text=True).stdout.lower()
        names = {f.strip() for line in fams.splitlines() for f in line.split(',')}
        sans, mono = 'geist' in names, 'geist mono' in names
    files = [f.name.lower() for d in FONT_DIRS if d.is_dir() for f in d.rglob('*') if f.suffix.lower() in ('.otf', '.ttf')]
    sans = sans or any(f.startswith('geist') and not f.startswith('geistmono') for f in files)
    mono = mono or any(f.startswith('geistmono') for f in files)
    return sans, mono


def check() -> int:
    exe = find_drawio()
    sans, mono = geist_installed()
    print(f'draw.io   {exe or "MISSING: install draw.io desktop (macOS: brew install --cask drawio; others: github.com/jgraph/drawio-desktop/releases)"}')
    print(f'Geist     {"ok" if sans else "MISSING"}')
    print(f'Geist Mono {"ok" if mono else "MISSING"}')
    if not (sans and mono):
        print('fonts: macOS: brew install --cask font-geist font-geist-mono; others: github.com/vercel/geist-font/releases')
    return 0 if exe and sans and mono else 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('src', nargs='?')
    ap.add_argument('out', nargs='?')
    ap.add_argument('--check', action='store_true', help='check draw.io and the fonts, then exit')
    ap.add_argument('--scale', type=float, default=2)
    ap.add_argument('--page', type=int, default=1, help='page number, from 1')
    ap.add_argument('--transparent', action='store_true')
    a = ap.parse_args()
    if a.check:
        return check()
    if not (a.src and a.out):
        ap.error('give <file.drawio> <out>, or --check')
    src, out = Path(a.src), Path(a.out)
    if not src.is_file():
        print(f'no such file: {src}', file=sys.stderr)
        return 2
    if src.resolve() == out.resolve() or (out.exists() and os.path.samefile(src, out)):
        print('the output would overwrite the source; export to another name', file=sys.stderr)
        return 2
    exe = find_drawio()
    if not exe:
        print('drawio CLI not found. Install draw.io desktop, or set DRAWIO to the path of its executable.',
              file=sys.stderr)
        return 2
    fmt = out.suffix.lstrip('.').lower()
    if fmt not in ('png', 'svg', 'pdf', 'jpg'):
        print(f'unsupported format {fmt}', file=sys.stderr)
        return 2
    tmp = out.with_name(f'.export-{os.getpid()}-{out.name}')
    cmd = [exe, '-x', '-f', fmt, '-p', str(a.page), '-o', str(tmp)]
    if fmt in ('png', 'jpg'):
        cmd += ['-s', f'{a.scale:g}']
    if fmt == 'png' and a.transparent:
        cmd += ['-t']
    if fmt == 'pdf':
        cmd += ['--crop']
    if out.name.lower().endswith(('.drawio.png', '.drawio.svg')):
        cmd += ['-e']  # embed the diagram, so the image reopens as the editable diagram
    cmd.append(str(src))
    ok = False
    tmp.unlink(missing_ok=True)
    try:
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        ok = r.returncode == 0 and tmp.is_file() and tmp.stat().st_size > 0
        if ok:
            os.replace(tmp, out)
    except subprocess.TimeoutExpired:
        pass
    finally:
        tmp.unlink(missing_ok=True)
    if not ok:
        print('export failed; any earlier output is unchanged', file=sys.stderr)
        return 1
    print(out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
