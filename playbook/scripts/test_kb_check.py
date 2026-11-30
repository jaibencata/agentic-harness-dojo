"""Tests for kb_check.py. Each test builds its own knowledge folder in a temp dir.

Run from the repo root: python3 -m unittest playbook/scripts/test_kb_check.py -v
"""

import contextlib
import datetime
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kb_check  # noqa: E402  (needs the path above)

# A page that passes every check. {id} is the topic id, {p} its ID prefix.
VALID = """\
---
type: topic
id: {id}
summary: How to work with {id}.
last_reviewed: 2026-11-01
---

# Topic

**Bottom line:** Keep it short.

```mermaid
flowchart LR
  A[Write] --> B[Check]
```

## Practices

| ID | Do this | Status | Strength | Scope | Evidence |
| --- | --- | --- | --- | --- | --- |
| {p}-01 | **Keep the file short.** | current | strong | general | [Katz 06:12 · Oct 2026](https://youtu.be/x?t=372) · [Doc · checked Nov 2026](https://example.com/docs/a) |
| {p}-02 | **Name the [test command](https://example.com/t).** | contested | single | claude-code | [Lee · Sep 2026](https://example.com/b) |

## Notes

- **{p}-01:** Short files get read.

## Replaced and rejected

- **{p}-00** (replaced 2026-10-01 by {p}-01): long files, because they get skipped.
"""

ROW_1 = "| INS-01 | **Keep the file short.** | current | strong | general | [Katz 06:12 · Oct 2026](https://youtu.be/x?t=372) · [Doc · checked Nov 2026](https://example.com/docs/a) |"
ROW_2 = "| INS-02 | **Name the [test command](https://example.com/t).** | contested | single | claude-code | [Lee · Sep 2026](https://example.com/b) |"


def page(topic_id="instructions", prefix="INS"):
    return VALID.format(id=topic_id, p=prefix)


def row(practice_id="INS-03", do_this="**Do it.**", status="current", strength="single",
        scope="general", evidence="[Src · Oct 2026](https://example.com/s)"):
    return f"| {practice_id} | {do_this} | {status} | {strength} | {scope} | {evidence} |"


def official_page():
    """The valid page plus INS-03, rated official, with the note that names its maker."""
    note = "- **INS-01:** Short files get read."
    return (page().replace(ROW_2, ROW_2 + "\n" + row(strength="official"))
            .replace(note, note + "\n- **INS-03:** Official: Anthropic, for Claude Code."))


def proposal(status, practice):
    return (f"---\ntype: proposal\nid: P-001\nstatus: {status}\npractice: {practice}\ntarget: CLAUDE.md\n"
            "opened: 2026-11-12\n---\n\n# P-001: one change\n")


class KbCheckTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, pages, folder="topics"):
        """Write {filename: text} into topics/, or into another folder such as proposals/."""
        (self.root / folder).mkdir(exist_ok=True)
        for name, text in pages.items():
            (self.root / folder / name).write_text(text, encoding="utf-8")

    def problems(self, level):
        report, _ = kb_check.check(self.root)
        return [f"{p.path.name}:{p.line}: {p.message}" for p in report.problems if p.level == level]

    def assert_clean(self):
        self.assertEqual(self.problems("error"), [])
        self.assertEqual(self.problems("warning"), [])

    def assert_one_error(self, fragment):
        errors = self.problems("error")
        self.assertEqual(len(errors), 1, errors)
        self.assertIn(fragment, errors[0])

    def run_main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = kb_check.main(["--root", str(self.root), *args])
        return code, out.getvalue()

    # --- The valid page --------------------------------------------------

    def test_valid_page_is_clean(self):
        self.write({"instructions.md": page()})
        self.assert_clean()

    # --- 1. Frontmatter --------------------------------------------------

    def test_frontmatter_missing(self):
        self.write({"instructions.md": page().replace("---\n", "", 2)})
        self.assertIn("instructions.md:1: missing frontmatter (a '---' block at the top)",
                      self.problems("error"))

    def test_frontmatter_type(self):
        self.write({"instructions.md": page().replace("type: topic", "type: guide")})
        self.assert_one_error("instructions.md:2: frontmatter needs 'type: topic'")

    def test_frontmatter_id_must_match_filename(self):
        self.write({"other.md": page()})
        self.assert_one_error("id 'instructions' must equal the filename stem 'other'")

    def test_summary_empty(self):
        self.write({"instructions.md": page().replace("summary: How to work with instructions.", "summary:")})
        self.assert_one_error("non-empty summary")

    def test_summary_length(self):
        summary = "How to work with instructions."
        self.write({"instructions.md": page().replace(summary, "x" * 139)})
        self.assert_clean()
        self.write({"instructions.md": page().replace(summary, "x" * 140)})
        self.assert_one_error("summary has 140 characters, must be under 140")

    def test_last_reviewed(self):
        for bad in ["2026/11/01", "2026-13-01", "soon", ""]:
            with self.subTest(bad=bad):
                self.write({"instructions.md": page().replace("2026-11-01", bad)})
                self.assert_one_error("must be a date as YYYY-MM-DD")

    # --- 2. Length -------------------------------------------------------

    def test_line_limit(self):
        text = page()
        padding = 80 - len(text.splitlines())
        self.write({"instructions.md": text + "\n" * padding})
        self.assert_clean()
        self.write({"instructions.md": text + "\n" * (padding + 1)})
        self.assert_one_error("instructions.md:81: page has 81 lines, at most 80")

    # --- 3. Mermaid ------------------------------------------------------

    def test_mermaid_none(self):
        self.write({"instructions.md": page().replace("```mermaid", "```text")})
        self.assert_one_error("page has 0 mermaid blocks, needs exactly 1")

    def test_mermaid_two(self):
        self.write({"instructions.md": page() + "\n```mermaid\nflowchart LR\n  A --> B\n```\n"})
        self.assert_one_error("page has 2 mermaid blocks, needs exactly 1")

    # --- 4. Practices table ----------------------------------------------

    def test_practices_missing(self):
        self.write({"instructions.md": page().replace("## Practices", "## Habits")})
        errors = self.problems("error")
        self.assertIn("instructions.md:1: missing '## Practices' section", errors)

    def test_header_wrong(self):
        self.write({"instructions.md": page().replace("| Scope | Evidence |", "| Scope | Source |")})
        self.assert_one_error("table header must be: ID | Do this | Status | Strength | Scope | Evidence")

    def test_separator_missing(self):
        self.write({"instructions.md": page().replace("| --- | --- | --- | --- | --- | --- |\n", "")})
        self.assert_one_error("missing '| --- |' row under the table header")

    def test_row_count(self):
        twelve = "\n".join([ROW_1, ROW_2] + [row(f"INS-{n:02d}") for n in range(3, 13)])
        self.write({"instructions.md": page().replace(ROW_1 + "\n" + ROW_2, twelve)})
        self.assert_clean()
        self.write({"instructions.md": page().replace(ROW_1 + "\n" + ROW_2, twelve + "\n" + row("INS-13"))})
        self.assert_one_error("table has 13 practices, at most 12")

    def test_row_cell_count(self):
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n| INS-03 | **Do it.** | current | single | general |")})
        self.assert_one_error("instructions.md:23: row has 5 cells, needs 6")

    def test_two_tables(self):
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n\n" + row())})
        self.assert_one_error("'## Practices' must hold exactly one table")

    # --- 5. Rows ---------------------------------------------------------

    def test_id_shape(self):
        for bad in ["IN-1", "ABCDE-01", "ins-01", "I-01"]:
            with self.subTest(bad=bad):
                self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(bad))})
                self.assert_one_error(f"ID '{bad}' must look like ABC-01")

    def test_id_unique_on_one_page(self):
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row("INS-01"))})
        self.assert_one_error("ID INS-01 is already used in instructions.md")

    def test_id_unique_across_pages(self):
        self.write({"instructions.md": page(), "review.md": page("review", "REV")})
        self.assert_clean()
        self.write({"review.md": page("review", "REV").replace("REV-02", "INS-02")})
        self.assert_one_error("review.md:22: ID INS-02 is already used in instructions.md")

    def test_retired_id_not_reused(self):
        # INS-00 is retired on instructions.md; another page may not use it.
        self.write({"instructions.md": page(), "review.md": page("review", "REV").replace("REV-02", "INS-00")})
        self.assert_one_error("ID INS-00 was retired in instructions.md; IDs are never reused")

    def test_do_this_word_limit(self):
        # Bold markers and link URLs don't count; the link text does.
        words_25 = "**" + " ".join(["word"] * 23) + " [two words](https://example.com/w)**"
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(do_this=words_25))})
        self.assert_clean()
        words_26 = words_25.replace("**word", "**word word", 1)
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(do_this=words_26))})
        self.assert_one_error("'Do this' has 26 words, at most 25")

    def test_do_this_empty(self):
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(do_this="****"))})
        self.assert_one_error("'Do this' is empty")

    def test_status(self):
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(status="old"))})
        self.assert_one_error("Status 'old' must be one of: current, contested")

    def test_strength(self):
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(strength="weak"))})
        self.assert_one_error("Strength 'weak' must be one of: official, strong, single, opinion")

    def test_official_with_a_note_is_clean(self):
        self.write({"instructions.md": official_page()})
        self.assert_clean()

    def test_official_needs_a_note_naming_the_maker(self):
        # The note names the maker, its product and the model, which bound the trust.
        expected = "INS-03 is 'official' without a note starting 'Official: <maker> for <product>'"
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(strength="official"))})
        self.assert_one_error("instructions.md:23: " + expected)
        # A note left from a practitioner's rating, or one naming no maker or product, doesn't count.
        for note in ["Signals: slow calls.", "Official: see the docs.", "Official: for Claude Code.",
                     "Official: true for Opus 5.x."]:
            with self.subTest(note=note):
                self.write({"instructions.md": official_page().replace("Official: Anthropic, for Claude Code.", note)})
                self.assert_one_error(expected)

    def test_scope(self):
        for bad in ["", "Claude-Code", "claude code", "claude_code"]:
            with self.subTest(bad=bad):
                self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(scope=bad))})
                self.assert_one_error(f"Scope '{bad}' must be one lowercase token")

    def test_evidence_needs_web_link(self):
        for bad in ["Katz talk", "[notes](notes.md)", "https://example.com"]:
            with self.subTest(bad=bad):
                self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(evidence=bad))})
                self.assert_one_error("Evidence needs at least one markdown link to an http(s) URL")

    def test_strong_with_one_link_warns(self):
        one_link = ROW_1.replace(" · [Doc · checked Nov 2026](https://example.com/docs/a)", "")
        self.write({"instructions.md": page().replace(ROW_1, one_link)})
        self.assertEqual(self.problems("error"), [])
        self.assertEqual(len(self.problems("warning")), 1)
        self.assertIn("INS-01 is 'strong' with one link", self.problems("warning")[0])

    def test_strong_with_one_measured_link_is_clean(self):
        one_link = ROW_1.replace(" · [Doc · checked Nov 2026](https://example.com/docs/a)", "")
        text = page().replace(ROW_1, one_link).replace("Short files get read.", "Measured: 30% fewer retries.")
        self.write({"instructions.md": text})
        self.assert_clean()

    # --- 6. Notes --------------------------------------------------------

    def test_note_for_unknown_id(self):
        self.write({"instructions.md": page().replace("- **INS-01:**", "- **INS-09:**")})
        self.assert_one_error("note for INS-09, which is not in this page's table")

    # --- 7. Quotes -------------------------------------------------------

    def test_quote_limit(self):
        q15 = " ".join(["word"] * 15)
        q16 = " ".join(["word"] * 16)
        self.write({"instructions.md": page().replace("Keep it short.", f'He said "{q15}".')})
        self.assert_clean()
        self.write({"instructions.md": page().replace("Keep it short.", f'He said "{q16}".')})
        self.assert_one_error("instructions.md:10: quote of 16 words, at most 15")
        self.write({"instructions.md": page().replace("Keep it short.", f"He said “{q16}”.")})
        self.assert_one_error("quote of 16 words, at most 15")

    def test_quote_wrapped_over_lines(self):
        wrapped = " ".join(["word"] * 8) + "\n" + " ".join(["word"] * 8)
        self.write({"instructions.md": page().replace("Keep it short.", f'He said "{wrapped}".')})
        self.assert_one_error("instructions.md:10: quote of 16 words, at most 15")

    # --- The harness gate ------------------------------------------------
    # On the valid page INS-01 is strong and INS-02 single; official_page() adds INS-03, official.

    def test_open_proposal_for_a_single_practice_fails(self):
        self.write({"instructions.md": page()})
        # Any status but applied or rejected is checked, so a typo can't switch the gate off.
        for status in ["open", "open (deferred until the export exists)", "Open", "proposed", ""]:
            with self.subTest(status=status):
                self.write({"P-001.md": proposal(status, "INS-02")}, "proposals")
                self.assert_one_error("P-001.md:5: P-001 is open for INS-02, rated single; "
                                      "only official or strong practices become proposals")

    def test_open_proposal_for_a_strong_or_official_practice_is_clean(self):
        self.write({"instructions.md": official_page()})
        for practice in ["INS-01", "INS-03", "INS-01, INS-03"]:
            with self.subTest(practice=practice):
                self.write({"P-001.md": proposal("open", practice)}, "proposals")
                self.assert_clean()

    def test_every_practice_of_an_open_proposal_counts(self):
        self.write({"instructions.md": page()})
        self.write({"P-001.md": proposal("open", "INS-01, INS-02")}, "proposals")
        self.assert_one_error("P-001 is open for INS-02, rated single")

    def test_applied_or_rejected_proposals_are_not_gated(self):
        self.write({"instructions.md": page()})
        for status in ["applied", "rejected", "Applied on 2026-11-10"]:
            with self.subTest(status=status):
                self.write({"P-001.md": proposal(status, "INS-02")}, "proposals")
                self.assert_clean()

    def test_a_proposal_without_frontmatter_fails(self):
        self.write({"instructions.md": page()})
        self.write({"P-009.md": "# P-009: a change\n\n**Why:** SKL-02.\n"}, "proposals")
        self.assert_one_error("P-009.md:1: a proposal needs frontmatter with its status and practice")

    def test_open_proposal_names_a_practice_a_page_has(self):
        self.write({"instructions.md": page()})
        self.write({"P-001.md": proposal("open", "INS-09")}, "proposals")
        self.assert_one_error("P-001 is open for INS-09, which no topic page has")
        self.write({"P-001.md": proposal("open", "")}, "proposals")
        self.assert_one_error("an open proposal needs 'practice:' naming the practice it rests on")

    # --- Dates and shelf life --------------------------------------------
    # On the valid page, INS-01's newest source is "checked Nov 2026" and INS-02's is Sep 2026.

    def errors_on(self, today):
        report, _ = kb_check.check(self.root, today)
        return [f"{p.path.name}:{p.line}: {p.message}" for p in report.problems if p.level == "error"]

    def due_ids(self, today):
        _, topics = kb_check.check(self.root, today)
        return [practice_id for _, practice_id, _, _ in kb_check.due(topics, today)]

    def test_evidence_links_need_their_month(self):
        for bad in ["[Src](https://example.com/s)", "[Src · Sept 2026](https://example.com/s)",
                    "[Src · Oct 26](https://example.com/s)", "[Src · Foo 2026](https://example.com/s)",
                    "[Src · Oct 2026](https://example.com/s) · [More](https://example.com/m)"]:
            with self.subTest(bad=bad):
                self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(evidence=bad))})
                self.assert_one_error("instructions.md:23: evidence link '")
                self.assert_one_error("needs the source's month at the end of its text")

    def test_dated_and_checked_links_are_clean(self):
        evidence = ("[Katz 06:12 · Oct 2026](https://youtu.be/x?t=372) · "
                    "[Claude Code docs · checked Nov 2026](https://example.com/docs/d)")
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(evidence=evidence))})
        self.assert_clean()

    def test_a_link_dated_after_this_month_fails(self):
        self.write({"instructions.md": page()})
        self.assertEqual(self.errors_on(datetime.date(2026, 11, 1)), [])
        self.assertEqual(self.errors_on(datetime.date(2026, 10, 31)),
                         ["instructions.md:21: evidence link 'Doc · checked Nov 2026' is dated after this month"])

    def test_only_a_living_page_is_checked(self):
        # A talk, paper or post keeps the month it came out; only docs or a listed results page are "checked".
        for evidence in ["[Katz 06:12 · checked Nov 2026](https://youtu.be/x?t=372)",
                         "[arXiv 2602.11988 · checked Nov 2026](https://arxiv.org/abs/2602.11988)",
                         "[Vercel · checked Nov 2026](https://vercel.com/blog/agents-md)"]:
            with self.subTest(evidence=evidence):
                self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(evidence=evidence))})
                self.assert_one_error("says 'checked', which is only for living pages")
        evidence = ("[Next.js evals · checked Nov 2026](https://nextjs.org/evals) · [Docs · checked Nov 2026](https://x.dev/docs/y) · "
                    "[GitHub docs · checked Nov 2026](https://docs.github.com/en/copilot)")
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(evidence=evidence))})
        self.assert_clean()

    def test_a_refused_link_never_counts_as_the_newest_source(self):
        evidence = "[Old · Feb 2026](https://example.com/o) · [Katz · checked May 2027](https://youtu.be/k)"
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(evidence=evidence))})
        _, topics = kb_check.check(self.root, datetime.date(2027, 6, 1))
        self.assertEqual(kb_check.month_text(topics[0].rows[2].as_of), "Feb 2026")

    def test_a_future_month_never_counts_as_the_newest_source(self):
        evidence = "[Old · Feb 2026](https://example.com/o) · [Typo · Nov 2062](https://example.com/t)"
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(evidence=evidence))})
        _, topics = kb_check.check(self.root, datetime.date(2026, 11, 13))
        self.assertEqual(kb_check.month_text(topics[0].rows[2].as_of), "Feb 2026")
        self.assertIn("INS-03", self.due_ids(datetime.date(2026, 11, 13)))  # still due, despite the typo

    def test_a_practice_is_as_of_its_newest_source(self):
        evidence = ("[Old · Feb 2026](https://example.com/o) · [New · Oct 2026](https://example.com/n) · "
                    "[Mid · Jun 2026](https://example.com/m)")
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(evidence=evidence))})
        _, topics = kb_check.check(self.root)
        as_of = {row.cells[0]: kb_check.month_text(row.as_of) for row in topics[0].rows}
        self.assertEqual(as_of, {"INS-01": "Nov 2026", "INS-02": "Sep 2026", "INS-03": "Oct 2026"})

    def test_a_practice_is_due_six_months_after_its_newest_source(self):
        self.write({"instructions.md": page()})
        self.assertEqual(self.due_ids(datetime.date(2027, 2, 28)), [])
        self.assertEqual(self.due_ids(datetime.date(2027, 3, 1)), ["INS-02"])  # Sep 2026 + 6 months
        self.assertEqual(self.due_ids(datetime.date(2027, 5, 1)), ["INS-02", "INS-01"])  # oldest first

    def test_a_re_check_restarts_the_shelf_life(self):
        note = "- **INS-01:** Short files get read."
        self.write({"instructions.md": page().replace(note, note + "\n- **INS-02:** Re-checked Jan 2027: nothing newer.")})
        self.assertEqual(self.due_ids(datetime.date(2027, 6, 30)), ["INS-01"])
        self.assertEqual(self.due_ids(datetime.date(2027, 7, 1)), ["INS-01", "INS-02"])  # Jan 2027 + 6 months
        code, out = self.run_main("--due", "--today", "2027-07-01", "--write-index")
        self.assertIn("due: INS-02 (instructions): newest source Sep 2026, re-checked Jan 2027, due since Jul 2027\n", out)
        self.assertIn("- INS-02 — Name the test command. (contested, single, claude-code, as of Sep 2026, "
                      "re-checked Jan 2027)\n", (self.root / "INDEX.md").read_text(encoding="utf-8"))

    def test_re_checked_needs_its_month(self):
        for bad in ["Re-checked recently.", "Re-checked November 2026.", "Re-checked Dec 2026."]:
            with self.subTest(bad=bad):
                self.write({"instructions.md": page().replace("Short files get read.", f"Short files get read. {bad}")})
                self.assertEqual(self.errors_on(datetime.date(2026, 11, 13)),
                                 ["instructions.md:26: INS-01: 'Re-checked' needs the month of the re-check, "
                                  "this month or earlier, such as 'Re-checked Nov 2026'"])

    def test_due_lists_practices_oldest_first(self):
        self.write({"instructions.md": page()})
        code, out = self.run_main("--due", "--today", "2027-05-01")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "due: INS-02 (instructions): newest source Sep 2026, due since Mar 2027",
            "due: INS-01 (instructions): newest source Nov 2026, due since May 2027",
            "kb_check: 1 topic pages, 0 errors, 0 warnings, 2 due for a re-check",
        ])
        code, out = self.run_main("--due", "--today", "2026-11-13")
        self.assertEqual(out.splitlines(), ["kb_check: 1 topic pages, 0 errors, 0 warnings, 0 due for a re-check"])

    def test_due_lists_a_row_with_no_dated_source_first(self):
        self.write({"instructions.md": page().replace(ROW_2, ROW_2 + "\n" + row(evidence="[Src · Sept 2026](https://example.com/s)"))})
        code, out = self.run_main("--due", "--today", "2027-05-01")
        self.assertEqual(code, 1)  # the undated link is an error too
        self.assertEqual([line for line in out.splitlines() if line.startswith("due: ")], [
            "due: INS-03 (instructions): no dated source",
            "due: INS-02 (instructions): newest source Sep 2026, due since Mar 2027",
            "due: INS-01 (instructions): newest source Nov 2026, due since May 2027",
        ])

    # --- Retired practices -----------------------------------------------

    RETIRED = ("- **INS-05** (retired 2027-05-16): Run the linter by hand, because the agent now runs it by default "
               "([Claude Code docs · checked May 2027](https://example.com/docs/lint)).")

    def retired_page(self, line):
        return page().replace("- **INS-00** (replaced", line + "\n- **INS-00** (replaced")

    def test_a_retired_line_has_its_date_and_a_recent_dated_source(self):
        self.write({"instructions.md": self.retired_page(self.RETIRED)})
        self.assertEqual(self.errors_on(datetime.date(2027, 5, 20)), [])
        dated = ("a retired practice's line needs a dated link to the source that shows the change, "
                 "at most 6 months older than the retirement")
        for old, new, expected in [
            ("(retired 2027-05-16)", "(retired)", "after the ID, say '(replaced YYYY-MM-DD by ABC-01)' or '(retired YYYY-MM-DD)'"),
            ("(retired 2027-05-16)", "(removed 2027-05-16)", "after the ID, say '(replaced YYYY-MM-DD by ABC-01)'"),
            ("(retired 2027-05-16)", "(retired 2027-13-01)", "'2027-13-01' must be a date as YYYY-MM-DD, this month or earlier"),
            ("(retired 2027-05-16)", "(retired 2099-01-01)", "'2099-01-01' must be a date as YYYY-MM-DD, this month or earlier"),
            (" · checked May 2027", "", dated),
            (" · checked May 2027", " · Jan 2024", dated),  # an old source can't retire a practice
            (" ([Claude Code docs · checked May 2027](https://example.com/docs/lint))", "", dated),
        ]:
            with self.subTest(new=new):
                self.write({"instructions.md": self.retired_page(self.RETIRED.replace(old, new))})
                errors = self.errors_on(datetime.date(2027, 5, 20))
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("instructions.md:30: " + expected, errors[0])

    def test_a_retired_line_cannot_rest_on_a_checked_video(self):
        line = self.RETIRED.replace("([Claude Code docs · checked May 2027](https://example.com/docs/lint))",
                                    "([Saraev 16:30 · checked May 2027](https://youtu.be/s?t=990))")
        self.write({"instructions.md": self.retired_page(line)})
        errors = self.errors_on(datetime.date(2027, 5, 20))
        self.assertEqual(len(errors), 2, errors)
        self.assertIn("instructions.md:30: link 'Saraev 16:30 · checked May 2027' says 'checked', which is only for "
                      "living pages", errors[0])  # the reason first, so nobody "fixes" it by re-dating the talk
        self.assertIn("instructions.md:30: a retired practice's line needs a dated link", errors[1])

    def test_a_replaced_line_names_a_practice_that_exists(self):
        self.write({"instructions.md": page().replace("(replaced 2026-10-01 by INS-01)", "(replaced 2026-10-01 by INS-99)")})
        self.assertEqual(self.errors_on(datetime.date(2026, 11, 13)),
                         ["instructions.md:30: replaced by INS-99, which no page has; name the practice that replaced it"])
        self.write({"instructions.md": page().replace("(replaced 2026-10-01 by INS-01)", "(replaced 2026-10-01 by INS-00)")})
        self.assertEqual(self.errors_on(datetime.date(2026, 11, 13)),
                         ["instructions.md:30: INS-00 can't be replaced by itself; name the practice that replaced it"])

    def test_a_replaced_line_is_checked_by_what_follows_its_id(self):
        # A reason that happens to say "(retired" is not a retirement; a replaced line needs its date.
        line = "- **INS-00** (replaced 2026-10-01 by INS-01): long files (retired too soon), because they get skipped."
        self.write({"instructions.md": page().replace(
            "- **INS-00** (replaced 2026-10-01 by INS-01): long files, because they get skipped.", line)})
        self.assertEqual(self.errors_on(datetime.date(2026, 11, 13)), [])
        self.write({"instructions.md": page().replace("(replaced 2026-10-01 by INS-01)", "(replaced 2026-10 by INS-01)")})
        self.assertEqual(self.errors_on(datetime.date(2026, 11, 13)),
                         ["instructions.md:30: '2026-10' must be a date as YYYY-MM-DD, this month or earlier"])

    def test_naming_a_retired_practice_elsewhere_warns(self):
        mentioned = self.retired_page(self.RETIRED).replace("Short files get read.", "Short files get read (INS-05).")
        diagram = page("review", "REV").replace("A[Write]", "A[Write · INS-05]")
        self.write({"instructions.md": mentioned, "review.md": diagram})
        report, _ = kb_check.check(self.root, datetime.date(2027, 5, 20))
        self.assertEqual([p.level for p in report.problems], ["warning", "warning"])
        self.assertEqual([f"{p.path.name}:{p.line}: {p.message}" for p in report.problems], [
            f"{name}:{line}: names INS-05, which instructions.md lists under 'Replaced and rejected'; "
            "point it at the current practice or drop it" for name, line in (("instructions.md", 26), ("review.md", 14))])

    def test_naming_a_retired_practice_in_the_overview_warns(self):
        self.write({"instructions.md": self.retired_page(self.RETIRED)})
        (self.root / "OVERVIEW.md").write_text("# Overview\n\n1. [INS-05](topics/instructions.md): lint by hand.\n"
                                              "2. [INS-01](topics/instructions.md): keep it short.\n", encoding="utf-8")
        report, _ = kb_check.check(self.root, datetime.date(2027, 5, 20))
        self.assertEqual([f"{p.path.name}:{p.line}: {p.level}: {p.message}" for p in report.problems], [
            "OVERVIEW.md:3: warning: names INS-05, which instructions.md lists under 'Replaced and rejected'; "
            "point it at the current practice or drop it"])

    # --- INDEX.md and exit codes -----------------------------------------

    EXPECTED_INDEX = """\
# Index (generated by scripts/kb_check.py --write-index; do not edit)

| Page | Summary | Practices | Last reviewed |
| --- | --- | --- | --- |
| [instructions](topics/instructions.md) | How to work with instructions. | 2 | 2026-11-01 |
| [review](topics/review.md) | How to work with review. | 2 | 2026-11-01 |

### instructions

- INS-01 — Keep the file short. (current, strong, general, as of Nov 2026)
- INS-02 — Name the test command. (contested, single, claude-code, as of Sep 2026)

### review

- REV-01 — Keep the file short. (current, strong, general, as of Nov 2026)
- REV-02 — Name the test command. (contested, single, claude-code, as of Sep 2026)
"""

    def test_write_index(self):
        # review.md is written first to show the index is sorted by id, not by write order.
        self.write({"review.md": page("review", "REV"), "instructions.md": page()})
        code, out = self.run_main("--write-index")
        self.assertEqual(code, 0)
        index = (self.root / "INDEX.md").read_text(encoding="utf-8")
        self.assertEqual(index, self.EXPECTED_INDEX)
        self.run_main("--write-index")  # a second run gives the same file
        self.assertEqual((self.root / "INDEX.md").read_text(encoding="utf-8"), index)

    def test_write_index_with_errors_still_writes_and_fails(self):
        self.write({"instructions.md": page().replace("type: topic", "type: guide")})
        code, out = self.run_main("--write-index")
        self.assertEqual(code, 1)
        self.assertTrue((self.root / "INDEX.md").exists())

    def test_no_index_without_flag(self):
        self.write({"instructions.md": page()})
        self.run_main()
        self.assertFalse((self.root / "INDEX.md").exists())

    def test_exit_codes_and_output(self):
        self.write({"instructions.md": page()})
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[-1], "kb_check: 1 topic pages, 0 errors, 0 warnings")

        # A warning prints but does not fail.
        self.write({"instructions.md": page().replace(" · [Doc · checked Nov 2026](https://example.com/docs/a)", "")})
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("instructions.md:21: warning: INS-01 is 'strong' with one link", out)

        # An error fails, printed as path:line: error: message.
        self.write({"instructions.md": page().replace("type: topic", "type: guide")})
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("instructions.md:2: error: frontmatter needs 'type: topic'", out)
        self.assertEqual(out.splitlines()[-1], "kb_check: 1 topic pages, 1 errors, 0 warnings")

    def test_missing_topics_folder_fails(self):
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("folder not found", out)


if __name__ == "__main__":
    unittest.main()
