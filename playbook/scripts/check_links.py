#!/usr/bin/env python3
"""Check that every web link in the playbook still works.

Usage: python3 scripts/check_links.py [--root <playbook folder>]

A link is broken when the page is gone (404 or 410), the host doesn't
answer, or a YouTube video is private or deleted. Other refusals (401, 403,
429, a server error) are warnings: many sites block scripts but work in a
browser. Exits 1 if any link is broken. Standard library only.
"""

import argparse
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

LINK_RE = re.compile(r"\]\((https?://[^)\s]+)\)")
GONE = (404, 410)
AGENT = "Mozilla/5.0 (compatible; agentic-harness-dojo link check)"
TIMEOUT = 20


def links(root):
    """{url: [files that cite it]} for every web link in the playbook's Markdown."""
    found = {}
    for path in sorted(root.rglob("*.md")):
        for url in LINK_RE.findall(path.read_text(encoding="utf-8")):
            found.setdefault(url, []).append(str(path.relative_to(root)))
    return found


def probe_url(url):
    """The URL to request: YouTube links go through oEmbed, which answers 4xx for a private or deleted video."""
    host = urllib.parse.urlparse(url).netloc.lower()
    if host in ("youtu.be", "www.youtube.com", "youtube.com", "m.youtube.com"):
        watch = url.split("?t=")[0].split("&t=")[0]
        return "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(watch, safe="")
    return url


def verdict(status, youtube=False):
    """'ok', 'broken' or 'warn' for an HTTP status (None means the host didn't answer)."""
    if status is None:
        return "broken"
    if status < 400:
        return "ok"
    if status in GONE or (youtube and status in (400, 403)):
        return "broken"
    return "warn"


def fetch_status(url):
    """The HTTP status after redirects, or None when the host doesn't answer. Tries twice."""
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                return response.status
        except urllib.error.HTTPError as error:
            return error.code
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 0:
                time.sleep(3)
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args(argv)
    broken, found = 0, links(args.root)
    for url, cited_in in found.items():
        probe = probe_url(url)
        status = fetch_status(probe)
        result = verdict(status, youtube=probe != url)
        if result != "ok":
            print(f"{result}: {status or 'no answer'} {url}  (in {', '.join(sorted(set(cited_in)))})")
        broken += result == "broken"
    print(f"check_links: {len(found)} links, {broken} broken")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
