#!/usr/bin/env python3
"""Count the AI-writing tells a script can see, and quote each one.

  python3 tells.py <file | -> [--json] [--today YYYY-MM-DD]

Reads Markdown, plain text or HTML. For HTML only the visible text is checked,
plus the CSS habits it can see inline (it says how many linked stylesheets it
didn't read). It never changes the file. Code, URLs and hard line wraps are
skipped. The counts are evidence, not a verdict: one hit is fine, the same
pattern on every line is a tell.

It also checks weekday and date pairs in these forms: "Fri 11 Dec",
"Friday, December 11", "11 Dec (Fri)", "December 11 (Friday)",
"Fri 2026-12-11" and "2026-12-11 (Fri)". A stated year is checked first. A
date with no year, or with four digits after a comma that don't fit as its
year (a time, as in "Fri 18 Dec, 1900 CET"), is taken in the year nearest to
--today (default: today). Other forms are not checked.

Python 3.9 or later, standard library only. Exit 0 after a report, 2 when the
input can't be read.
"""
import argparse
import datetime
import json
import re
import statistics
import sys
from html.parser import HTMLParser

# One entry per tell: (name, patterns). Patterns are case-insensitive, except the triads.
TELLS = [
    # a spaced en dash counts too, except between two numbers ("9:00 – 17:00")
    ("em-dash", [r"—", r"(?<=\s)--(?=\s)", r"(?<=[^\W\d_]) – (?=\w)", r"(?<=\w) – (?=[^\W\d_])"]),
    ("hype", [r"\b(?:unlock\w*|unleash\w*|supercharg\w*|seamless\w*|empower\w*|revolutioni[sz]\w*|"
              r"game[- ]?chang\w*|cutting[- ]edge|next[- ]level|journey|delv(?:e|es|ed|ing)|synerg\w*|"
              r"effortless\w*|transformative|magic(?:al|ally)?|harness(?:es|ing)? the power|elevat(?:e|es|ing)|"
              r"streamlin\w*|ever[- ]evolving|fast[- ]paced|tapestry|testament|realm|embark\w*|pivotal|"
              r"foster(?:s|ed|ing)?|holistic\w*|paradigm\w*|showcas\w*|underscor(?:e|es|ed|ing)|intricat\w*|"
              r"multifaceted|unprecedented|groundbreaking|world[- ]class|best[- ]in[- ]class|"
              r"state[- ]of[- ]the[- ]art|deep[- ]dive|dive (?:deep|into))\b",
              r"\b(?:the|today's|today’s) (?:\w+ ){0,2}landscape\b"]),
    ("contrast", [r"\bnot (?:just|only|merely|simply) (?:about )?[^.;:!?\n]{1,60}?\bbut\b",
                  r"\b(?:it|this|that|they)(?:'s|’s| is| are|'re|’re) not (?:just |only |merely )?(?:about )?"
                  r"[^.;:!?\n]{1,60}?[,;—–]\s*(?:it|this|that|they)(?:'s|’s| is| are|'re|’re)\b",
                  r"\b(?:it|this|that)(?:'s|’s| is) not (?:just |only )?(?:about )?[^.!?\n]{1,60}[.!?]\s+"
                  r"(?:it|this|that)(?:'s|’s| is)\b",
                  r"\b(?:isn|aren|wasn|weren)['’]t [^.;:!?\n]{1,60}?[,;—–]\s*"
                  r"(?:it|this|that|they)(?:'s|’s| is| are|'re|’re| was| were)\b",
                  r"\b[\w'’-]+(?: [\w'’-]+){0,3}, not (?:a |an |the )?[\w'’-]+(?: [\w'’-]+){0,2}"
                  r"(?=[.!?\n]|$)",
                  r"\bless [\w-]+(?: [\w-]+)?, more [\w-]+"]),
    ("filler", [r"\bi hope (?:this|my|the)(?: (?:email|message|note))? finds you(?: well)?",
                r"\bi hope you(?:'re|’re| are) (?:doing )?well",
                r"\bi(?:'m|’m| am) reaching out\b",
                r"\bi wanted to (?:reach out|follow up|touch base|circle back|give you a quick)\b",
                r"\bjust (?:wanted to|following up|circling back|checking in)\b",
                r"\btouch(?:ing)? base\b", r"\bcircl(?:e|ing) back\b",
                r"\bgreat question\b", r"\b(?:absolutely|certainly|of course)!",
                r"\bi(?:'d|’d| would) be (?:happy|glad) to\b", r"\bhappy to help\b",
                r"\bhope (?:this|that) helps\b",
                r"\blet me know if you have any (?:other |further )?questions\b",
                r"\b(?:do not|don't|don’t) hesitate to\b", r"\bfeel free to reach out\b"]),
    ("transition", [r"\bin (?:conclusion|summary)\b", r"\bto summari[sz]e\b",
                    r"\bit(?:'s|’s| is) (?:worth noting|important to note|worth mentioning)\b",
                    r"(?:^|(?<=[.!?]\s))(?:moreover|furthermore|additionally|notably|ultimately|overall),",
                    r"\bat the end of the day\b", r"\bwhen it comes to\b",
                    r"\bin today(?:'s|’s) (?:fast[- ]paced |digital |ever[- ]changing |modern )?(?:world|age|era)\b"]),
    ("announce", [r"\bin this (?:email|message|post|doc|document|thread|article|note),? (?:i|we)(?:'ll|’ll| will)\b",
                  r"\bbelow (?:is|are|you(?:'ll|’ll) find)\b",
                  r"\bhere(?:'s|’s| is) (?:a|an) (?:quick |brief |short )?(?:overview|summary|breakdown|rundown|recap)\b",
                  r"\bas (?:mentioned|noted|discussed) (?:above|earlier|before)\b", r"\bto recap\b", r"\btl;dr\b"]),
    ("reveal", [r"\bhere(?:'s|’s| is) (?:why|how|what|the (?:kicker|catch|twist|secret|truth|best part|thing))\b",
                r"\bthe (?:result|answer|catch|kicker|secret|truth|best part|twist)\?(?=\s)",
                r"\blet(?:'s|’s| us) dive in\b", r"\blet that sink in\b", r"\bplot twist\b"]),
    ("triad", [r"\b[A-Za-z][\w-]*(?: [a-z][\w-]*){0,2}, [a-z][\w-]*(?: [a-z][\w-]*){0,2},? and "
               r"[a-z][\w-]*(?: [a-z][\w-]*){0,2}(?=[.!?\n]|$)",
               # a whole sentence of three items with no "and": "Every job, every technician, every time."
               r"(?:^|(?<=[.!?:]\s))[A-Za-z][\w-]*(?: [a-z][\w-]*){0,2}, [a-z][\w-]*(?: [a-z][\w-]*){0,2}, "
               r"[a-z][\w-]*(?: [a-z][\w-]*){0,2}[.!?](?=\s|$)"]),
]
NOTES = {
    "triad": "a list of three; fine when the list is real",
    "contrast": "includes 'X, not Y'; fine when Y is a real alternative the reader might assume",
}
# Triads stay case-sensitive, so a list of names ("Ana, Bo and Cy") is not counted.
COMPILED = [(name, [re.compile(p, re.M if name == "triad" else re.I | re.M) for p in pats])
            for name, pats in TELLS]

# Weekday and date pairs. Each pattern names its groups: wd, day, mon (a name), month (a number), year.
_WD = r"(?P<wd>mon(?:day)?|tue(?:s|sday)?|wed(?:nesday)?|thu(?:r|rs|rsday)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)"
_MON = (r"(?P<mon>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t|tember)?|"
        r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?")
_DAY = r"(?P<day>\d{1,2})(?:st|nd|rd|th)?"
_YEAR = r"(?:(?P<comma>,)?\s+(?P<year>\d{4}))?"
_ISO = r"(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})"
DATE_FORMS = [re.compile(p, re.I) for p in (
    r"\b" + _WD + r"\.?,?\s+" + _DAY + r"\s+" + _MON + _YEAR + r"\b",               # Fri 11 Dec 2026
    r"\b" + _WD + r"\.?,?\s+" + _MON + r"\s+" + _DAY + _YEAR + r"\b",               # Friday, December 11
    r"\b" + _DAY + r"\s+" + _MON + _YEAR + r"\s*\(\s*" + _WD + r"\b\.?\s*\)",  # 11 Dec (Fri)
    r"\b" + _MON + r"\s+" + _DAY + _YEAR + r"\s*\(\s*" + _WD + r"\b\.?\s*\)",  # December 11 (Friday)
    r"\b" + _WD + r"\.?,?\s+" + _ISO + r"\b",                                   # Fri 2026-12-11
    r"\b" + _ISO + r"\s*\(\s*" + _WD + r"\b\.?\s*\)",                            # 2026-12-11 (Fri)
)]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]

# Lines that only label a slide or a step ("# Slide 3") aren't copy: drop them before counting.
LABEL_LINE = re.compile(r"^\s*(?:#+\s*)?(?:slide|page|section|step|part|chapter)\s+\d+\s*:?\s*$", re.I | re.M)
# A short label opening a line ("Subtitle:", "Status:") isn't the sentence's first word.
LABEL = re.compile(r"^[A-Z][a-z]+(?: [a-z]+)?:\s+")
# A Markdown line that starts a block, so it is never joined to the line above.
BLOCK_START = re.compile(r"^\s*(?:[-*+•]\s|\d+[.)]\s|#|>|\||$)")
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐✅]")
# Figures and IDs the facts check lists: 60%, -12%, 10x, $1.2M, 10K, 2026-12-05, 15:00, INC-2231, P-028.
FIGURE = re.compile(r"\b[A-Z]+-\d+\b|(?<![\w.])(?<!\w-)(?:[-+−](?=[$€£]?\d))?[$€£]?\d(?:[\d,.:/-]*\d)?"
                    r"(?:%|x\b|\s?(?:[kKmMbB]|bn|BN)\b)?")
WORD = re.compile(r"\S*[^\W_]\S*")  # a token with at least one letter or digit
# Tailwind-style classes for the design line.
GRADIENT_CLASS = re.compile(r"^(?:bg-gradient-to-|bg-linear-|bg-radial|bg-conic)")
BLUR_CLASS = re.compile(r"^(?:backdrop-blur|blur)(?:-(?!none$)|$)")


class _Visible(HTMLParser):
    """Collect the text a reader sees, and count what the shape and design lines need."""
    BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "br", "section", "header", "footer",
             "article", "tr", "td", "th", "button", "nav", "main", "aside", "figcaption", "ul", "ol",
             "blockquote", "title", "table"}
    SKIP = {"script", "style", "noscript", "pre", "code", "template"}

    def __init__(self):
        super().__init__()
        self.parts, self.css, self.skip = [], [], 0
        self.counts = {"headings": 0, "list_items": 0, "bold": 0}
        self.classes = {"gradients": 0, "blurs": 0}
        self.unread = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in self.SKIP:
            self.skip += 1
        if self.skip:  # nothing inside code, scripts or templates counts
            return
        if tag in ("strong", "b"):
            self.counts["bold"] += 1
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.counts["headings"] += 1
        if tag == "li":
            self.counts["list_items"] += 1
        if tag == "link" and "stylesheet" in (attrs.get("rel") or "").lower():
            self.unread += 1
        for cls in (attrs.get("class") or "").split():
            cls = cls.split(":")[-1]  # md:bg-gradient-to-r counts too
            self.classes["gradients"] += bool(GRADIENT_CLASS.match(cls))
            self.classes["blurs"] += bool(BLUR_CLASS.match(cls))
        if attrs.get("style"):
            self.css.append(attrs["style"])
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.skip:
            if self.lasttag == "style":
                self.css.append(data)
            return
        self.parts.append(re.sub(r"\s+", " ", data))  # a line break in the source is a space on screen


def clean_markdown(text):
    """Drop what a reader doesn't read as prose: code, comments, URLs, link targets."""
    text = re.sub(r"^\s*(```|~~~).*?^\s*\1[^\n]*$", "", text, flags=re.S | re.M)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"`[^`\n]+`", "", text)
    text = re.sub(r"\]\([^)\s]*\)", "]", text)
    return re.sub(r"https?://\S+", "", text)


def unwrap(text):
    """Join hard-wrapped lines: a line that starts with a lowercase letter continues the line above."""
    out = []
    for line in text.split("\n"):
        prev = out[-1] if out else ""
        if (prev.strip() and not BLOCK_START.match(line) and line.lstrip()[:1].islower()
                and not re.match(r"\s*(?:#|\|)", prev)):
            out[-1] = prev.rstrip() + " " + line.strip()
        else:
            out.append(line)
    return "\n".join(out)


def sentences(text):
    """Sentences per line, so headings and list items end their own sentence."""
    out = []
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:#+|[-*•]|\d+[.)])\s+", "", line).strip()
        line = LABEL.sub("", re.sub(r"[*_]{2}", "", line))
        if not line:
            continue
        out.append([s for s in re.split(r"(?<=[.!?])[\"'”’)]?\s+", line) if WORD.search(s)])
    return out


def quote(text, start, end, width=30):
    """The sentence around the match, cut to about `width` characters on each side of it."""
    a = max(text.rfind("\n", 0, start), max(text.rfind(c, 0, start) for c in ".!?") if start else -1) + 1
    stops = [i for i in (text.find(c, end) for c in ".!?\n") if i != -1]
    b = min(stops) + 1 if stops else len(text)
    cut_a, cut_b = max(a, start - width), min(b, end + width)
    head, body, tail = text[cut_a:start], text[start:end], text[end:cut_b]
    if cut_a > a and " " in head:
        head = "…" + head.split(" ", 1)[1]
    if cut_b < b and " " in tail:
        tail = tail.rsplit(" ", 1)[0] + "…"
    return " ".join((head + body + tail).split())


def find_tells(*texts):
    """Hits in each version of the text (as written, and with hard wraps joined), merged: a phrase
    counts as often as the version that found it most often."""
    found = {}
    for name, patterns in COMPILED:
        best = {}
        for text in texts:
            spans, hits = [], {}
            for pat in patterns:
                for m in pat.finditer(text):
                    if not any(m.start() < e and s < m.end() for s, e in spans):
                        spans.append((m.start(), m.end()))
            for s, e in sorted(spans):
                hits.setdefault(" ".join(text[s:e].split()), []).append(quote(text, s, e))
            for phrase, quotes in hits.items():
                if len(quotes) > len(best.get(phrase, [])):
                    best[phrase] = quotes
        found[name] = [q for quotes in best.values() for q in quotes]
    runs = []
    for line in sentences(texts[-1]):
        run = []
        for s in line + [""]:
            if s and len(WORD.findall(s)) <= 3:
                run.append(s)
                continue
            if len(run) >= 3:
                runs.append(" ".join(run))
            run = []
    found["fragments"] = runs
    return found


def shape(text, counts):
    lines = sentences(text)
    lengths = [len(WORD.findall(s)) for line in lines for s in line]
    openers = {}
    for line in lines:
        for s in line:
            word = re.sub(r"\W", "", WORD.findall(s)[0].lower())
            if word:
                openers[word] = openers.get(word, 0) + 1
    top = max(openers.items(), key=lambda kv: kv[1]) if openers else None
    return {
        "words": sum(lengths),  # list markers, labels and dashes aren't words
        "sentences": len(lengths),
        "mean": round(sum(lengths) / len(lengths), 1) if lengths else 0,
        "spread": round(statistics.pstdev(lengths), 1) if len(lengths) > 1 else 0,
        "longest": max(lengths, default=0),
        **counts,
        "exclamations": text.count("!"),
        "emoji": len(EMOJI.findall(text)),
        "emoji_bullets": len(re.findall("^\\s*(?:[-*]\\s*)?" + EMOJI.pattern, text, re.M)),
        "opener": list(top) if top and top[1] >= 3 and top[1] >= 0.25 * len(lengths) else None,
        "figures": sorted({m.group(0).strip() for m in FIGURE.finditer(text) if re.search(r"\d", m.group(0))}),
    }


def design(css, classes, unread):
    css = " ".join(css)
    fonts = set()
    for value in re.findall(r"font-family\s*:\s*([^;}{]+)", css, re.I):
        first = value.split(",")[0].strip().strip("'\"")
        if first:
            fonts.add(first)
    return {"gradients": len(re.findall(r"(?:linear|radial|conic)-gradient\(", css, re.I)) + classes["gradients"],
            "blurs": len(re.findall(r"backdrop-filter|filter\s*:\s*blur", css, re.I)) + classes["blurs"],
            "fonts": sorted(fonts),
            "unread_stylesheets": unread + len(re.findall(r"@import\b", css, re.I))}


def _date(groups, year):
    """The match's date in the given year, or None if there is no such day (31 Feb)."""
    month = int(groups["month"]) if groups.get("month") else MONTHS.index(groups["mon"][:3].lower()) + 1
    try:
        return datetime.date(year, month, int(groups["day"]))
    except ValueError:
        return None


def weekdays(text, today):
    """Each weekday and date pair in the checked forms, against the calendar (see the module docstring)."""
    found, spans = [], []
    for pattern in DATE_FORMS:
        for m in pattern.finditer(text):
            if any(m.start() < e and s < m.end() for s, e in spans):
                continue
            spans.append((m.start(), m.end()))
            groups = m.groupdict()
            given = next(d for d in DAYS if d.lower().startswith(groups["wd"][:3].lower()))

            def fits(day):
                return day is not None and DAYS[day.weekday()] == given

            stated = _date(groups, int(groups["year"])) if groups.get("year") else None
            near = sorted(filter(None, (_date(groups, y) for y in (today.year - 1, today.year, today.year + 1))),
                          key=lambda day: abs((day - today).days))
            if fits(stated) or (stated and groups.get("month")):  # an ISO year is always the year
                date = stated
            elif near and fits(near[0]) and (not stated or groups.get("comma")):  # no year, or ", 1900 CET"
                date = near[0]
            else:
                date = stated or (near[0] if near else None)
            entry = {"quote": m.group(0), "given": given, "actual": DAYS[date.weekday()] if date else None,
                     "year": date.year if date else None, "match": fits(date), "also": []}
            if date and not entry["match"] and not groups.get("year"):
                entry["also"] = [day.year for day in near[1:] if fits(day)]
            found.append(entry)
    return sorted(found, key=lambda w: text.find(w["quote"]))


def analyse(raw, name="-", today=None):
    raw = raw.lstrip("﻿")
    is_html = name.lower().endswith((".html", ".htm")) or raw.lstrip()[:15].lower().startswith(("<!doctype", "<html"))
    if is_html:
        parser = _Visible()
        parser.feed(raw)
        text = "\n".join(" ".join(line.split()) for line in "".join(parser.parts).split("\n"))
        text = re.sub(r"https?://\S+", "", re.sub(r"\n{2,}", "\n", text)).strip()
        texts, counts = [text], parser.counts
    else:
        cleaned = LABEL_LINE.sub("", clean_markdown(raw))
        counts = {"headings": len(re.findall(r"^\s*#{1,6}\s", cleaned, re.M)),
                  "list_items": len(re.findall(r"^\s*(?:[-*•]|\d+[.)])\s+", cleaned, re.M)),
                  "bold": len(re.findall(r"\*\*[^*\n]+\*\*|__[^_\n]+__", cleaned))}
        text = unwrap(cleaned)
        texts = [cleaned, text]
    report = {"file": name, **shape(text, counts), "tells": find_tells(*texts)}
    report["total"] = sum(len(v) for v in report["tells"].values())
    report["weekdays"] = weekdays(text, today or datetime.date.today())
    if is_html:
        report["design"] = design(parser.css, parser.classes, parser.unread)
    return report


def render(r):
    out = [f"tells.py: {r['file']}",
           f"shape: {r['words']} words, {r['sentences']} sentences, {r['mean']} words on average "
           f"(spread {r['spread']}, longest {r['longest']}); {r['headings']} headings, {r['list_items']} list items; "
           f"bold {r['bold']}, exclamations {r['exclamations']}, emoji {r['emoji']} ({r['emoji_bullets']} as bullets)"]
    if r["opener"]:
        out.append(f"opener: {r['opener'][1]} sentences start with \"{r['opener'][0]}\"")
    if "design" in r:
        d = r["design"]
        line = f"design: {d['gradients']} gradients, {d['blurs']} blurs, fonts: {', '.join(d['fonts']) or 'none set'}"
        if d["unread_stylesheets"]:
            line += f"; {d['unread_stylesheets']} linked stylesheets not read, so check them yourself"
        out.append(line)
    wrong = [w for w in r["weekdays"] if not w["match"]]
    for w in wrong:
        what = f"is a {w['actual']} in {w['year']}" if w["actual"] else "is not a date"
        if w["also"]:
            what += f" (a {w['given']} in {', '.join(map(str, w['also']))})"
        out.append(f"WEEKDAY WRONG: \"{w['quote']}\" {what}")
    if r["weekdays"]:
        out.append(f"weekdays: {len(r['weekdays'])} checked, {len(wrong)} wrong; other date forms are not checked")
    else:
        out.append("weekdays: no weekday and date pairs in the checked forms; to check a date, "
                   "write it as \"Fri 11 Dec\" in a file and run tells.py on that")
    if r["figures"]:
        out.append("figures and IDs (check each): " + ", ".join(r["figures"]))
    empty = []
    for name, hits in r["tells"].items():
        if not hits:
            empty.append(name)
            continue
        note = f"  ({NOTES[name]})" if name in NOTES else ""
        out.append(f"{name:<11}{len(hits):>3}  " + "; ".join(f'"{h}"' for h in hits) + note)
    if empty:
        out.append("none: " + ", ".join(empty))
    out.append(f"tells: {r['total']} in {r['words']} words. One hit is fine; a pattern is a tell.")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Count and quote AI-writing tells. Never edits the file.")
    ap.add_argument("file", help="a Markdown, text or HTML file, or - for standard input")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--today", type=datetime.date.fromisoformat, default=None,
                    help="the date the text will be read, YYYY-MM-DD (default: today); years are guessed from it")
    args = ap.parse_args(argv)
    try:
        if args.file == "-":
            raw = sys.stdin.read()
        else:
            with open(args.file, encoding="utf-8") as f:
                raw = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"tells.py: can't read {args.file}: {e}", file=sys.stderr)
        return 2
    report = analyse(raw, args.file, args.today)
    print(json.dumps(report, ensure_ascii=False, indent=1) if args.json else render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
