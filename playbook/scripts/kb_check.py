#!/usr/bin/env python3
"""Check the knowledge base against the page format in ../README.md, and hold the harness gate: a
proposal in proposals/, where there is one, rests only on practices rated official or strong.

Usage: python3 playbook/scripts/kb_check.py [--root playbook] [--write-index] [--due] [--today YYYY-MM-DD]

Prints one "path:line: error|warning: message" per problem, then a summary
line. Exits 1 if there is any error, 0 otherwise; warnings never fail the run.
With --write-index it also regenerates INDEX.md, even when errors remain.

Every evidence link ends its text with the source's month ("Katz 06:12 · Oct 2026"),
or, for a living page such as docs, the month it was last read ("Claude Code docs ·
checked Nov 2026"). A practice is as of its newest source. --due lists the practices
due for a re-check, six months after their newest source or the "Re-checked <month>"
in their note, oldest first. --today sets the date the checks count from.
A job's plist pins its playbook's knowledge folder in $KB_ROOT: --root then defaults to it,
and any other --root is refused. Standard library only.
"""

import argparse
import datetime
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

MAX_LINES = 80
MAX_ROWS = 12
MAX_DO_WORDS = 25
MAX_QUOTE_WORDS = 15
SUMMARY_LIMIT = 140  # the summary must be shorter than this

HEADER = ["ID", "Do this", "Status", "Strength", "Scope", "Evidence"]
STATUSES = ("current", "contested")
STRENGTHS = ("official", "strong", "single", "opinion")
GATED = ("official", "strong")  # the strengths a harness proposal may rest on
DECIDED = ("applied", "rejected")  # proposal statuses the gate no longer checks; any other status is checked

ID_RE = re.compile(r"^[A-Z]{2,4}-\d{2}$")  # INS-03
PRACTICE_RE = re.compile(r"\b[A-Z]{2,4}-\d{2}\b")  # INS-03 inside a line of text
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")  # 2026-11-05
SCOPE_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")  # general, claude-code
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]*)\)")  # [text](url)
SEPARATOR_RE = re.compile(r"^:?-+:?$")  # a "---" cell under the header
NOTE_RE = re.compile(r"^- \*\*([^*]+):\*\*")  # - **INS-03:** why
# "- **INS-03:** Official: Anthropic for Claude ...": a capitalized maker's name, then "for" and the product.
OFFICIAL_NOTE_RE = re.compile(r"^- \*\*[^*]+:\*\*\s*Official:\s*[A-Z][\w.&-]*(?:\s+[A-Z][\w.&-]*)*,?\s+for\s+[A-Z0-9]")
RETIRED_RE = re.compile(r"^- \*\*([A-Z]{2,4}-\d{2})\*\*")  # - **INS-00** (replaced ...)
# The parenthetical after a gone practice's ID: "(replaced 2026-11-22 by SUB-04)" or "(retired 2027-05-16)".
GONE_RE = re.compile(r"^- \*\*[A-Z]{2,4}-\d{2}\*\* \((?:replaced (\S+) by ([A-Z]{2,4}-\d{2})|retired (\S+))\)")
QUOTE_RE = re.compile(r'"([^"]*)"|“([^”]*)”')
MEASURED_RE = re.compile(r"\bmeasured\b", re.IGNORECASE)

SHELF_LIFE = 6  # months after its newest source, or its last re-check, that a practice is due for a re-check
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DATED_RE = re.compile(r" · (checked )?([A-Z][a-z]{2}) (\d{4})$")  # the end of "Katz 06:12 · Oct 2026"
RECHECKED_RE = re.compile(r"\bRe-checked\b(?: ([A-Z][a-z]{2}) (\d{4})\b)?")  # "Re-checked Nov 2026: nothing newer."
# Living pages, dated by when they were last read ("checked"): docs, and the results pages listed here. Any other
# source keeps the month it came out, so "checked" can never make an old post look new. Add a living page here.
LIVING = ("/docs/", "://docs.", "nextjs.org/evals")


@dataclass
class Problem:
    path: Path
    line: int
    level: str  # "error" or "warning"
    message: str


class Report:
    """Collects problems in the order they are found."""

    def __init__(self):
        self.problems = []

    def error(self, path, line, message):
        self.problems.append(Problem(path, line, "error", message))

    def warning(self, path, line, message):
        self.problems.append(Problem(path, line, "warning", message))

    def count(self, level):
        return sum(1 for problem in self.problems if problem.level == level)


@dataclass
class Row:
    line: int
    cells: list  # the 6 cells, in HEADER order
    as_of: int = None  # the month of its newest dated source (see month_number); None if none is dated
    rechecked: int = None  # the month of the "Re-checked" in its note; None if there is none


@dataclass
class Topic:
    path: Path
    id: str  # the filename stem
    summary: str = ""
    last_reviewed: str = ""
    rows: list = field(default_factory=list)  # well-formed Practices rows
    retired: list = field(default_factory=list)  # (ID, line) under "Replaced and rejected"
    replaced_by: list = field(default_factory=list)  # (ID named after "by", the line's own ID, line) per replaced line
    mentions: list = field(default_factory=list)  # (ID, line) for each practice ID named outside that section


# --- Small helpers -----------------------------------------------------------


def plain(text):
    """Markdown cell text without bold markers or link URLs, spaces collapsed."""
    text = LINK_RE.sub(r"\1", text).replace("**", "")
    return " ".join(text.split())


def web_links(text):
    """The http(s) URLs of the markdown links in text."""
    return [url for _, url in LINK_RE.findall(text) if url.startswith(("http://", "https://"))]


def month_number(name, year):
    """'Feb', '2026' -> a number that sorts and counts in months; None if name is not a month."""
    return int(year) * 12 + MONTHS.index(name) if name in MONTHS else None


def month_of(day):
    """A datetime.date's month, as a month number."""
    return day.year * 12 + day.month - 1


def month_text(number):
    """A month number as 'Feb 2026'."""
    return f"{MONTHS[number % 12]} {number // 12}"


def refusal(month, checked, url, today):
    """Why a link's month doesn't count, or None when it does."""
    if month is None:
        return ("needs the source's month at the end of its text, such as ' · Oct 2026', or ' · checked Nov 2026' "
                "for a living page such as docs")
    if month > today:
        return "is dated after this month"
    if checked and not any(part in url for part in LIVING):
        return ("says 'checked', which is only for living pages (docs, or a results page in kb_check.LIVING); "
                "date it by the month it came out")
    return None


def counted(month, checked, url, today):
    """The month a link counts for, or None (see refusal)."""
    return None if refusal(month, checked, url, today) else month


def link_dates(text):
    """[(link text, month number or None, says "checked", url)] for each markdown link to an http(s) URL."""
    out = []
    for label, url in LINK_RE.findall(text):
        if url.startswith(("http://", "https://")):
            found = DATED_RE.search(label)
            out.append((label, month_number(found[2], found[3]) if found else None, bool(found and found[1]), url))
    return out


def split_row(line):
    """'| a | b |' -> ['a', 'b']."""
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [cell.strip() for cell in text.split("|")]


def is_date(text):
    if not DATE_RE.match(text):
        return False
    try:
        datetime.date.fromisoformat(text)
    except ValueError:  # 2026-13-01 has the shape but is not a date
        return False
    return True


def read_frontmatter(lines):
    """{key: (value, line)} from the leading '---' block, or None if there is none."""
    if not lines or lines[0].strip() != "---":
        return None
    meta = {}
    for number, line in enumerate(lines[1:], start=2):
        if line.strip() == "---":
            return meta
        key, colon, value = line.partition(":")
        if colon:
            meta[key.strip()] = (value.strip(), number)
    return None  # the block was never closed


def section(lines, title):
    """(heading line, [(line, text)]) for '## title', up to the next '## '; None if absent."""
    heading = None
    body = []
    for number, line in enumerate(lines, start=1):
        if line.startswith("## "):
            if heading:
                break
            if line[3:].strip() == title:
                heading = number
        elif heading:
            body.append((number, line))
    return (heading, body) if heading else None


# --- Checks on one page ------------------------------------------------------


def check_frontmatter(path, meta, stem, report):
    """Check 1: type, id, summary and last_reviewed."""

    def get(key):  # (value, line); a missing key points at the opening '---'
        return meta.get(key, ("", 1))

    value, line = get("type")
    if value != "topic":
        report.error(path, line, "frontmatter needs 'type: topic'")
    value, line = get("id")
    if value != stem:
        report.error(path, line, f"id '{value}' must equal the filename stem '{stem}'")
    value, line = get("summary")
    if not value:
        report.error(path, line, "frontmatter needs a non-empty summary")
    elif len(value) >= SUMMARY_LIMIT:
        report.error(path, line, f"summary has {len(value)} characters, must be under {SUMMARY_LIMIT}")
    value, line = get("last_reviewed")
    if not is_date(value):
        report.error(path, line, f"last_reviewed '{value}' must be a date as YYYY-MM-DD")


def check_row(path, number, cells, today, report):
    """Check 5, the part that needs only this row, and the date on each evidence link."""
    practice_id, do_this, status, strength, scope, evidence = cells
    if not ID_RE.match(practice_id):
        report.error(path, number, f"ID '{practice_id}' must look like ABC-01 (2-4 capitals, 2 digits)")
    words = len(plain(do_this).split())
    if words == 0:
        report.error(path, number, "'Do this' is empty")
    elif words > MAX_DO_WORDS:
        report.error(path, number, f"'Do this' has {words} words, at most {MAX_DO_WORDS}")
    if status not in STATUSES:
        report.error(path, number, f"Status '{status}' must be one of: {', '.join(STATUSES)}")
    if strength not in STRENGTHS:
        report.error(path, number, f"Strength '{strength}' must be one of: {', '.join(STRENGTHS)}")
    if not SCOPE_RE.match(scope):
        report.error(path, number, f"Scope '{scope}' must be one lowercase token, such as general or claude-code")
    if not web_links(evidence):
        report.error(path, number, "Evidence needs at least one markdown link to an http(s) URL")
    for label, month, checked, url in link_dates(evidence):
        reason = refusal(month, checked, url, today)
        if reason:
            report.error(path, number, f"evidence link '{label}' {reason}")


def check_table(path, lines, today, report):
    """Checks 4 and 5: the Practices table. Returns its well-formed rows."""
    found = section(lines, "Practices")
    if found is None:
        report.error(path, 1, "missing '## Practices' section")
        return []
    heading, body = found
    table = [(number, line) for number, line in body if line.strip().startswith("|")]
    if not table:
        report.error(path, heading, "no table under '## Practices'")
        return []
    first = table[0][0]
    if [number for number, _ in table] != list(range(first, first + len(table))):
        report.error(path, first, "'## Practices' must hold exactly one table")

    if split_row(table[0][1]) != HEADER:
        report.error(path, first, f"table header must be: {' | '.join(HEADER)}")
    if len(table) > 1 and all(SEPARATOR_RE.match(cell) for cell in split_row(table[1][1])):
        data = table[2:]
    else:
        report.error(path, first, "missing '| --- |' row under the table header")
        data = table[1:]
    if len(data) > MAX_ROWS:
        report.error(path, data[MAX_ROWS][0], f"table has {len(data)} practices, at most {MAX_ROWS}")

    rows = []
    for number, line in data:
        cells = split_row(line)
        if len(cells) != len(HEADER):
            report.error(path, number, f"row has {len(cells)} cells, needs {len(HEADER)}")
            continue
        check_row(path, number, cells, today, report)
        months = [counted(month, checked, url, today) for _, month, checked, url in link_dates(cells[5])]
        rows.append(Row(number, cells, as_of=max((m for m in months if m is not None), default=None)))
    return rows


def check_notes(path, lines, rows, today, report):
    """Check 6, the 'strong with one link' warning from check 5, a note for every 'official' row, and the
    month of a note's 'Re-checked', which restarts the practice's shelf life."""
    ids = {row.cells[0] for row in rows}
    notes = {}  # ID -> its note line
    rechecked = {}  # ID -> the month of the latest "Re-checked" in its note
    found = section(lines, "Notes")
    for number, line in found[1] if found else []:
        match = NOTE_RE.match(line)
        if match:
            note_id = match.group(1).strip()
            notes[note_id] = line
            if note_id not in ids:
                report.error(path, number, f"note for {note_id}, which is not in this page's table")
            for marker in RECHECKED_RE.finditer(line):
                month = month_number(marker[1], marker[2]) if marker[1] else None
                if month is None or month > today:
                    report.error(path, number, f"{note_id}: 'Re-checked' needs the month of the re-check, "
                                 "this month or earlier, such as 'Re-checked Nov 2026'")
                else:
                    rechecked[note_id] = max(month, rechecked.get(note_id, month))

    for row in rows:
        row.rechecked = rechecked.get(row.cells[0])
        practice_id, strength, evidence = row.cells[0], row.cells[3], row.cells[5]
        one_link = len(web_links(evidence)) == 1
        if strength == "strong" and one_link and not MEASURED_RE.search(notes.get(practice_id, "")):
            report.warning(path, row.line, f"{practice_id} is 'strong' with one link; add a source "
                           "or say 'measured' in its note")
        if strength == "official" and not OFFICIAL_NOTE_RE.match(notes.get(practice_id, "")):
            # The note bounds the trust: which maker, for which product and model.
            report.error(path, row.line, f"{practice_id} is 'official' without a note starting "
                         "'Official: <maker> for <product>'; name any model it depends on too")


def check_quotes(path, lines, report):
    """Check 7: no quoted span over 15 words. A quote may wrap lines within a paragraph."""
    start = 0  # index of the first line of the current paragraph
    for end in range(len(lines) + 1):
        if end < len(lines) and lines[end].strip():
            continue
        block = "\n".join(lines[start:end])
        for match in QUOTE_RE.finditer(block):
            words = len((match.group(1) or match.group(2) or "").split())
            if words > MAX_QUOTE_WORDS:
                line = start + 1 + block.count("\n", 0, match.start())
                report.error(path, line, f"quote of {words} words, at most {MAX_QUOTE_WORDS}")
        start = end + 1


def check_gone(path, number, line, today, report):
    """A line for a practice that left the table says '(replaced YYYY-MM-DD by ABC-01)' or '(retired YYYY-MM-DD)'.
    A retired one also links the source that shows the change, dated at most SHELF_LIFE months before the
    retirement: an old source can't retire a practice (rule 6)."""
    found = GONE_RE.match(line)
    if not found:
        report.error(path, number, "after the ID, say '(replaced YYYY-MM-DD by ABC-01)' or '(retired YYYY-MM-DD)'")
        return None
    day = found[1] or found[3]
    if not is_date(day) or month_of(datetime.date.fromisoformat(day)) > today:
        report.error(path, number, f"'{day}' must be a date as YYYY-MM-DD, this month or earlier")
        return found[2]
    retired = month_of(datetime.date.fromisoformat(day))
    for label, month, checked, url in link_dates(line):  # an undated extra link is fine; a refused month is not
        reason = refusal(month, checked, url, today)
        if month is not None and reason:
            report.error(path, number, f"link '{label}' {reason}")
    months = [counted(month, checked, url, today) for _, month, checked, url in link_dates(line)]
    if found[3] and not any(m is not None and retired - SHELF_LIFE <= m for m in months):
        report.error(path, number, "a retired practice's line needs a dated link to the source that shows the change, "
                     f"at most {SHELF_LIFE} months older than the retirement, such as "
                     "'[Claude Code docs · checked May 2027](https://…)'")
    return found[2]  # the ID that replaced it, or None


def check_page(path, today, report):
    """Run every per-page check and return what the cross-page checks and the index need."""
    lines = path.read_text(encoding="utf-8").splitlines()
    topic = Topic(path=path, id=path.stem)

    meta = read_frontmatter(lines)
    if meta is None:
        report.error(path, 1, "missing frontmatter (a '---' block at the top)")
        meta = {}
    else:
        check_frontmatter(path, meta, topic.id, report)
    topic.summary = meta.get("summary", ("", 1))[0]
    topic.last_reviewed = meta.get("last_reviewed", ("", 1))[0]

    if len(lines) > MAX_LINES:  # check 2
        report.error(path, MAX_LINES + 1, f"page has {len(lines)} lines, at most {MAX_LINES}")

    fences = [n for n, line in enumerate(lines, start=1) if line.strip().startswith("```mermaid")]
    if len(fences) != 1:  # check 3
        line = fences[1] if len(fences) > 1 else 1
        report.error(path, line, f"page has {len(fences)} mermaid blocks, needs exactly 1")

    topic.rows = check_table(path, lines, today, report)
    check_notes(path, lines, topic.rows, today, report)
    check_quotes(path, lines, report)

    found = section(lines, "Replaced and rejected")
    for number, line in found[1] if found else []:
        match = RETIRED_RE.match(line)
        if match:
            topic.retired.append((match.group(1), number))
            by = check_gone(path, number, line, today, report)
            if by:
                topic.replaced_by.append((by, match.group(1), number))

    # IDs named anywhere else (notes, diagrams, other rows), for check_mentions; a row's own ID doesn't count.
    listed = {number for number, _ in found[1]} if found else set()
    for number, line in enumerate(lines, start=1):
        own = split_row(line)[0] if line.strip().startswith("|") else None
        topic.mentions += [(pid, number) for pid in PRACTICE_RE.findall(line) if number not in listed and pid != own]
    return topic


# --- Checks across pages ----------------------------------------------------


def check_ids(topics, report):
    """Check 5: an ID is used once across all pages, and never after it was retired."""
    retired = {}  # ID -> name of the page that retired it
    for topic in topics:
        for practice_id, _ in topic.retired:
            retired.setdefault(practice_id, topic.path.name)

    seen = {}  # ID -> name of the page that first used it
    for topic in topics:
        for row in topic.rows:
            practice_id = row.cells[0]
            if not ID_RE.match(practice_id):
                continue  # already reported by check_row
            if practice_id in seen:
                report.error(topic.path, row.line, f"ID {practice_id} is already used in {seen[practice_id]}")
            else:
                seen[practice_id] = topic.path.name
            if practice_id in retired:
                report.error(topic.path, row.line, f"ID {practice_id} was retired in {retired[practice_id]}; "
                             "IDs are never reused")

    known = set(seen) | set(retired)  # what a replaced line may point to
    for topic in topics:
        for by, own, number in topic.replaced_by:
            if by == own:
                report.error(topic.path, number, f"{own} can't be replaced by itself; name the practice that replaced it")
            elif by not in known:
                report.error(topic.path, number, f"replaced by {by}, which no page has; name the practice that replaced it")


def check_mentions(root, topics, report):
    """A warning for each mention of a replaced or retired practice outside 'Replaced and rejected', on a topic
    page or in OVERVIEW.md."""
    retired = {pid: topic.path.name for topic in topics for pid, _ in topic.retired}
    places = [(topic.path, topic.mentions) for topic in topics]
    overview = root / "OVERVIEW.md"
    if overview.is_file():
        lines = overview.read_text(encoding="utf-8").splitlines()
        places.append((overview, [(pid, n) for n, line in enumerate(lines, start=1) for pid in PRACTICE_RE.findall(line)]))
    for path, mentions in places:
        for practice_id, number in mentions:
            if practice_id in retired:
                report.warning(path, number, f"names {practice_id}, which {retired[practice_id]} lists "
                               "under 'Replaced and rejected'; point it at the current practice or drop it")


def check_proposals(root, topics, report):
    """The harness gate: a proposal rests only on practices rated official or strong. It fails closed:
    only an applied or rejected proposal, decided by hand, is skipped; any other status is checked."""
    rated = {row.cells[0]: row.cells[3] for topic in topics for row in topic.rows}
    for path in sorted((root / "proposals").glob("*.md")):
        meta = read_frontmatter(path.read_text(encoding="utf-8").splitlines())
        if meta is None:
            report.error(path, 1, "a proposal needs frontmatter with its status and practice")
            continue
        if meta.get("status", ("", 1))[0].lower().startswith(DECIDED):
            continue
        value, line = meta.get("practice", ("", 1))
        practice_ids = PRACTICE_RE.findall(value)
        if not practice_ids:
            report.error(path, line, "an open proposal needs 'practice:' naming the practice it rests on")
        for practice_id in practice_ids:
            strength = rated.get(practice_id)
            if strength is None:
                report.error(path, line, f"{path.stem} is open for {practice_id}, which no topic page has")
            elif strength not in GATED:
                report.error(path, line, f"{path.stem} is open for {practice_id}, rated {strength}; "
                             "only official or strong practices become proposals")


def check(root, today=None):
    """Check the whole knowledge base under root, counting dates from today (a datetime.date; default: the
    real date). Returns (report, topics)."""
    report = Report()
    month = month_of(today or datetime.date.today())
    topics_dir = root / "topics"
    if not topics_dir.is_dir():
        report.error(topics_dir, 1, "folder not found")
        return report, []
    topics = [check_page(path, month, report) for path in sorted(topics_dir.glob("*.md"))]
    check_ids(topics, report)
    check_mentions(root, topics, report)
    check_proposals(root, topics, report)
    return report, topics


def due(topics, today):
    """The practices due for a re-check, as (last date, ID, topic id, row): due SHELF_LIFE months after the
    later of its newest source and its last re-check. A row with no dated source has last None and comes
    first; the rest are oldest first. today is a datetime.date."""
    out = []
    for topic in topics:
        for row in topic.rows:
            last = max((m for m in (row.as_of, row.rechecked) if m is not None), default=None)
            if last is None or last + SHELF_LIFE <= month_of(today):
                out.append((last, row.cells[0], topic.id, row))
    return sorted(out, key=lambda item: (item[0] is not None, item[0] or 0, item[1]))


# --- INDEX.md ----------------------------------------------------------------


def render_index(topics):
    """The full text of INDEX.md. The same pages always give the same text."""
    ordered = sorted(topics, key=lambda topic: topic.id)
    out = [
        "# Index (generated by scripts/kb_check.py --write-index; do not edit)",
        "",
        "| Page | Summary | Practices | Last reviewed |",
        "| --- | --- | --- | --- |",
    ]
    for topic in ordered:
        summary = topic.summary.replace("|", "\\|")  # a bare | would split the cell
        out.append(f"| [{topic.id}](topics/{topic.id}.md) | {summary} | {len(topic.rows)} "
                   f"| {topic.last_reviewed} |")
    for topic in ordered:
        out += ["", f"### {topic.id}", ""]
        for row in topic.rows:
            practice_id, do_this, status, strength, scope, _ = row.cells
            dated = f", as of {month_text(row.as_of)}" if row.as_of is not None else ""
            if row.rechecked is not None and (row.as_of is None or row.rechecked > row.as_of):
                dated += f", re-checked {month_text(row.rechecked)}"
            out.append(f"- {practice_id} — {plain(do_this)} ({status}, {strength}, {scope}{dated})")
    return "\n".join(out).rstrip() + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check the knowledge base format.")
    pin = os.environ.get("KB_ROOT")  # set by a job's plist
    parser.add_argument("--root", type=lambda text: Path(text).expanduser(),  # the folder checked is the one used
                        default=Path(pin or Path(__file__).resolve().parent.parent),
                        help="the knowledge folder (default: $KB_ROOT, else the folder above this script)")
    parser.add_argument("--write-index", action="store_true", help="regenerate INDEX.md")
    parser.add_argument("--due", action="store_true",
                        help=f"list the practices due for a re-check ({SHELF_LIFE} months on), oldest first")
    parser.add_argument("--today", type=datetime.date.fromisoformat, default=datetime.date.today(),
                        help="the date the checks count from, as YYYY-MM-DD (default: today)")
    args = parser.parse_args(argv)
    if pin and args.root.expanduser().resolve() != Path(pin).expanduser().resolve():
        parser.error(f"{args.root} is not {pin}, the KB_ROOT this job is pinned to")

    report, topics = check(args.root, args.today)
    for problem in report.problems:
        print(f"{problem.path}:{problem.line}: {problem.level}: {problem.message}")
    if args.write_index and args.root.is_dir():
        index = args.root / "INDEX.md"
        index.write_text(render_index(topics), encoding="utf-8")
        print(f"wrote {index}")
    listed = due(topics, args.today) if args.due else []
    for last, practice_id, topic_id, row in listed:
        if last is None:
            print(f"due: {practice_id} ({topic_id}): no dated source")
            continue
        newest = month_text(row.as_of) if row.as_of is not None else "none dated"
        seen = f", re-checked {month_text(row.rechecked)}" if row.rechecked is not None else ""
        print(f"due: {practice_id} ({topic_id}): newest source {newest}{seen}, "
              f"due since {month_text(last + SHELF_LIFE)}")

    errors, warnings = report.count("error"), report.count("warning")
    summary = f"kb_check: {len(topics)} topic pages, {errors} errors, {warnings} warnings"
    print(summary + (f", {len(listed)} due for a re-check" if args.due else ""))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
