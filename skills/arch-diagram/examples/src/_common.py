"""Shared runner for the examples.

  python3 <type>.py                      # writes ../example-<type>.drawio (light skin)
  python3 <type>.py --skin dark          # writes ../example-<type>-dark.drawio
  python3 <type>.py --out /some/folder   # writes there instead, so the shipped examples stay as they are

The examples carry a fixed date stamp, so rebuilding them changes nothing.
"""
import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
OUT = Path(__file__).resolve().parents[1]
EXAMPLE_DATE = '2026-12-02'


def run(build):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', help='output folder')
    ap.add_argument('--skin', choices=('light', 'dark', 'both'), default='light')
    a = ap.parse_args()
    out = Path(a.out) if a.out else OUT
    out.mkdir(parents=True, exist_ok=True)
    skins = ('light', 'dark') if a.skin == 'both' else (a.skin,)
    for skin in skins:
        d = build(skin)
        d.updated = EXAMPLE_DATE
        print(d.save(out / f'example-{d.slug}.drawio'))
