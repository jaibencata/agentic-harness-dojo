#!/usr/bin/env python3
"""Check the knowledge base against the page format in ../README.md.

Usage: python3 playbook/scripts/kb_check.py [--root playbook] [--write-index]

Prints one "path:line: error|warning: message" per problem, then a summary
line. Exits 1 if there is any error, 0 otherwise; warnings never fail the run.
With --write-index it also regenerates INDEX.md, even when errors remain.
Standard library only.
"""

import argparse
import datetime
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
STRENGTHS = ("strong", "single", "opinion")

ID_RE = re.compile(r"^[A-Z]{2,4}-\d{2}$")  # INS-03
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")  # 2026-11-05
SCOPE_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")  # general, claude-code
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]*)\)")  # [text](url)
SEPARATOR_RE = re.compile(r"^:?-+:?$")  # a "---" cell under the header
NOTE_RE = re.compile(r"^- \*\*([^*]+):\*\*")  # - **INS-03:** why
RETIRED_RE = re.compile(r"^- \*\*([A-Z]{2,4}-\d{2})\*\*")  # - **INS-00** (replaced ...)
QUOTE_RE = re.compile(r'"([^"]*)"|“([^”]*)”')
MEASURED_RE = re.compile(r"\bmeasured\b", re.IGNORECASE)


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


@dataclass
class Topic:
    path: Path
    id: str  # the filename stem
    summary: str = ""
    last_reviewed: str = ""
    rows: list = field(default_factory=list)  # well-formed Practices rows
    retired: list = field(default_factory=list)  # (ID, line) under "Replaced and rejected"


# --- Small helpers -----------------------------------------------------------


def plain(text):
    """Markdown cell text without bold markers or link URLs, spaces collapsed."""
    text = LINK_RE.sub(r"\1", text).replace("**", "")
    return " ".join(text.split())


def web_links(text):
    """The http(s) URLs of the markdown links in text."""
    return [url for _, url in LINK_RE.findall(text) if url.startswith(("http://", "https://"))]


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


def check_row(path, number, cells, report):
    """Check 5, the part that needs only this row."""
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


def check_table(path, lines, report):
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
        check_row(path, number, cells, report)
        rows.append(Row(number, cells))
    return rows


def check_notes(path, lines, rows, report):
    """Check 6, and the 'strong with one link' warning from check 5."""
    ids = {row.cells[0] for row in rows}
    notes = {}  # ID -> its note line
    found = section(lines, "Notes")
    for number, line in found[1] if found else []:
        match = NOTE_RE.match(line)
        if match:
            note_id = match.group(1).strip()
            notes[note_id] = line
            if note_id not in ids:
                report.error(path, number, f"note for {note_id}, which is not in this page's table")

    for row in rows:
        practice_id, strength, evidence = row.cells[0], row.cells[3], row.cells[5]
        one_link = len(web_links(evidence)) == 1
        if strength == "strong" and one_link and not MEASURED_RE.search(notes.get(practice_id, "")):
            report.warning(path, row.line, f"{practice_id} is 'strong' with one link; add a source "
                           "or say 'measured' in its note")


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


def check_page(path, report):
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

    topic.rows = check_table(path, lines, report)
    check_notes(path, lines, topic.rows, report)
    check_quotes(path, lines, report)

    found = section(lines, "Replaced and rejected")
    for number, line in found[1] if found else []:
        match = RETIRED_RE.match(line)
        if match:
            topic.retired.append((match.group(1), number))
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


def check(root):
    """Check the whole knowledge base under root. Returns (report, topics)."""
    report = Report()
    topics_dir = root / "topics"
    if not topics_dir.is_dir():
        report.error(topics_dir, 1, "folder not found")
        return report, []
    topics = [check_page(path, report) for path in sorted(topics_dir.glob("*.md"))]
    check_ids(topics, report)
    return report, topics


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
            out.append(f"- {practice_id} — {plain(do_this)} ({status}, {strength}, {scope})")
    return "\n".join(out).rstrip() + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check the knowledge base format.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent,
                        help="the knowledge folder (default: the folder above this script)")
    parser.add_argument("--write-index", action="store_true", help="regenerate INDEX.md")
    args = parser.parse_args(argv)

    report, topics = check(args.root)
    for problem in report.problems:
        print(f"{problem.path}:{problem.line}: {problem.level}: {problem.message}")
    if args.write_index and args.root.is_dir():
        index = args.root / "INDEX.md"
        index.write_text(render_index(topics), encoding="utf-8")
        print(f"wrote {index}")

    errors, warnings = report.count("error"), report.count("warning")
    print(f"kb_check: {len(topics)} topic pages, {errors} errors, {warnings} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
