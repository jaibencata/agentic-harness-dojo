#!/usr/bin/env python3
"""Start a new deck: copy the skill's scaffold and engine into a new folder.

  python3 new_deck.py <deck folder>                  new deck (refuses a folder that already has a file it would copy:
                                                     index.html, deck.css, deck.js, facts.json or engine/)
  python3 new_deck.py <deck folder> --update-engine  replace an existing deck's engine/ with the skill's
                                                     (the old one is moved aside to engine.old-<time>/, not deleted)

Prints the next commands with full paths. Python 3.8 or later, standard library only.
"""
import argparse
import os
import shlex
import shutil
import sys
import time
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('deck')
    ap.add_argument('--update-engine', action='store_true')
    a = ap.parse_args()
    deck = Path(a.deck).resolve()
    tools = SKILL / 'tools'

    if a.update_engine:
        if not (deck / 'index.html').exists():
            sys.exit(f'new_deck.py: {deck} has no index.html, so it is not a deck')
        old = deck / 'engine'
        if old.exists():
            aside = deck / f"engine.old-{time.strftime('%Y%m%d-%H%M%S')}"
            old.rename(aside)
            print(f'moved the old engine aside: {aside}')
        shutil.copytree(SKILL / 'engine', deck / 'engine')
        print(f'engine updated in {deck}/engine')
        return 0

    # Check every name before copying anything, so a refusal leaves the folder exactly as it was.
    if deck.exists() and not deck.is_dir():
        sys.exit(f'new_deck.py: {deck} is a file, not a folder')
    names = sorted(p.name for p in (SKILL / 'scaffold').iterdir()) + ['engine']
    taken = [n for n in names if os.path.lexists(deck / n)]
    if taken:
        sys.exit(f"new_deck.py: {deck} already has {', '.join(taken)}. Nothing was copied. Pick a new folder, "
                 'or move those aside; to refresh only the engine of an existing deck, use --update-engine.')
    deck.mkdir(parents=True, exist_ok=True)
    for item in (SKILL / 'scaffold').iterdir():
        if item.is_dir():
            shutil.copytree(item, deck / item.name)
        else:
            shutil.copy2(item, deck / item.name)
    shutil.copytree(SKILL / 'engine', deck / 'engine')
    # quoted, so a path with a space stays one argument when the command is pasted
    shoot, outline, patterns = (shlex.quote(str(p)) for p in (tools / 'shoot.py', SKILL / 'templates' / 'outline.md',
                                                              SKILL / 'patterns' / 'index.html'))
    print(f'new deck in {deck}: index.html, deck.css, deck.js, facts.json, engine/')
    print('next:')
    print(f'  python3 {shoot} {shlex.quote(str(deck))} --check      # expect only the scaffold TODOs')
    print(f'  then facts.json, outline.md ({outline}), slides from {patterns}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
