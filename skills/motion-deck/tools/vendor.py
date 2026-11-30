#!/usr/bin/env python3
"""Make an offline copy of a deck, for venues with bad Wi-Fi.

  python3 vendor.py <deck folder> [--page index.html]

Downloads every pinned jsDelivr file the page loads (scripts, styles, the three.js modules, and the font files
the styles point to) into <deck>/vendor/, checks each against the page's integrity hash when it has one, and
writes <deck>/index.offline.html, which loads everything from vendor/. It also writes <deck>/vendor/lock.json:
each downloaded URL, its path relative to the deck, and its sha384, so files without an integrity attribute
(fonts, nested stylesheets) can be checked later. Only https://cdn.jsdelivr.net/npm/ files are downloaded, and
only inside vendor/; any other reference in a stylesheet is left as it is, with a warning.
Check the result with no network:
  python3 shoot.py <deck> --page index.offline.html --check --offline
Runs on Python 3.8 or later, standard library only. Prints one summary line; exit code 1 on any failure.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urljoin

CDN = 'https://cdn.jsdelivr.net/npm/'
URL = re.compile(r'https://cdn\.jsdelivr\.net/npm/[^"\'\s)>]+')
IMPORT_MAP = re.compile(r'<script type="importmap">(.*?)</script>', re.S)


def fetch(url):
    if not url.startswith(CDN):
        raise ValueError('refused: not a jsDelivr npm URL')
    req = urllib.request.Request(url, headers={'User-Agent': 'motion-deck-vendor'})
    with urllib.request.urlopen(req, timeout=60) as r:
        if not r.geturl().startswith(CDN):
            raise ValueError(f'refused: redirected off jsDelivr to {r.geturl()}')
        return r.read()


def sri(data):
    return 'sha384-' + base64.b64encode(hashlib.sha384(data).digest()).decode()


def local_path(deck, url):
    """Where url is saved, always inside <deck>/vendor/; ValueError for anything that would land outside it."""
    if not url.startswith(CDN):
        raise ValueError('refused: not a jsDelivr npm URL')
    root = (deck / 'vendor').resolve()
    target = (root / url[len(CDN):]).resolve()  # an absolute part or '..' would leave root; resolve shows it
    if target == root or os.path.commonpath([str(root), str(target)]) != str(root):
        raise ValueError(f'refused: it would be saved outside {root}')
    return target


def integrity_map(page):
    """url -> expected sha384, from integrity attributes and from the import map."""
    found = {}
    for tag in re.findall(r'<(?:script|link)\b[^>]*>', page):
        u = re.search(r'(?:src|href)="([^"]+)"', tag)
        i = re.search(r'integrity="([^"]+)"', tag)
        if u and i:
            found[u.group(1)] = i.group(1)
    m = IMPORT_MAP.search(page)
    if m:
        found.update(json.loads(m.group(1)).get('integrity', {}))
    return found


def page_urls(page):
    """(URLs the page loads, import-map keys it only redirects). The browser never fetches a redirected key."""
    remapped = set()
    m = IMPORT_MAP.search(page)
    if m:
        imports = json.loads(m.group(1)).get('imports', {})
        remapped = {k for k, v in imports.items() if k.startswith(CDN) and k != v}
    return sorted(set(URL.findall(page)) - remapped), sorted(remapped)


def css_refs(css_url, text):
    """Absolute URLs of the files a stylesheet points to (data: URIs skipped)."""
    refs = []
    for ref in re.findall(r'url\(([^)]+)\)', text):
        ref = ref.strip('\'" ')
        if not ref.startswith('data:'):
            refs.append(urljoin(css_url, ref))
    return refs


def download(deck, urls, expected):
    """Fetch urls, and the jsDelivr files their stylesheets point to, into <deck>/vendor/.
    Returns (lock, problems, warnings, total bytes); lock maps each saved URL to its path and sha384."""
    queue, done, lock, problems, warnings, total = list(urls), set(), {}, [], [], 0
    while queue:
        url = queue.pop(0)
        if url in done:
            continue
        done.add(url)
        try:
            local = local_path(deck, url)
            data = fetch(url)
        except Exception as e:  # noqa: BLE001 (report and carry on)
            problems.append(f'{url}: {e}')
            continue
        if url in expected and sri(data) != expected[url]:
            problems.append(f'{url}: integrity mismatch, not saved')
            continue
        local.parent.mkdir(parents=True, exist_ok=True)
        local.write_bytes(data)
        lock[url] = {'path': local.relative_to(deck.resolve()).as_posix(), 'sha384': sri(data)}
        total += len(data)
        if url.endswith('.css'):  # font files the stylesheet points to
            for ref in css_refs(url, data.decode('utf-8', 'replace')):
                if ref.startswith(CDN):
                    queue.append(ref)
                elif not ref.startswith('https://'):
                    warnings.append(f'{ref} (in {url}): refused, not https; left unchanged')
                else:
                    warnings.append(f'{ref} (in {url}): not on jsDelivr, not downloaded; left unchanged')
    return lock, problems, warnings, total


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('deck')
    ap.add_argument('--page', default='index.html')
    a = ap.parse_args()
    deck = Path(a.deck)
    page = (deck / a.page).read_text()
    loaded, remapped = page_urls(page)
    lock, problems, warnings, total = download(deck, loaded, integrity_map(page))
    if lock:
        (deck / 'vendor' / 'lock.json').write_text(json.dumps(lock, indent=2, sort_keys=True) + '\n')
    # Redirected import-map keys are rewritten too (never fetched), so local modules still resolve through the map.
    rewrite = list(lock)
    for key in remapped:
        try:
            local_path(deck, key)
            rewrite.append(key)
        except ValueError as e:
            problems.append(f'{key}: {e}')
    offline = page
    for url in sorted(rewrite, key=len, reverse=True):
        offline = offline.replace(url, './vendor/' + url[len(CDN):])
    (deck / 'index.offline.html').write_text(offline)
    for w in warnings:
        print('warning:', w)
    for p in problems:
        print('problem:', p)
    print(f"summary: {'OK' if not problems else 'FAILED'}, {len(lock)} files, {total // 1024} KB in "
          f"{deck / 'vendor'}, page {deck / 'index.offline.html'}")
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
