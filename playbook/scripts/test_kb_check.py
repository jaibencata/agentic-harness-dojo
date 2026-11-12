"""Tests for kb_check.py. Each test builds its own knowledge folder in a temp dir.

Run from the repo root: python3 -m unittest playbook/scripts/test_kb_check.py -v
"""

import contextlib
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
| {p}-01 | **Keep the file short.** | current | strong | general | [Katz 06:12](https://youtu.be/x?t=372) · [Doc](https://example.com/a) |
| {p}-02 | **Name the [test command](https://example.com/t).** | contested | single | claude-code | [Lee](https://example.com/b) |

## Notes

- **{p}-01:** Short files get read.

## Replaced and rejected

- **{p}-00** (replaced 2026-10-01 by {p}-01): long files, because they get skipped.
"""

ROW_1 = "| INS-01 | **Keep the file short.** | current | strong | general | [Katz 06:12](https://youtu.be/x?t=372) · [Doc](https://example.com/a) |"
ROW_2 = "| INS-02 | **Name the [test command](https://example.com/t).** | contested | single | claude-code | [Lee](https://example.com/b) |"


def page(topic_id="instructions", prefix="INS"):
    return VALID.format(id=topic_id, p=prefix)


def row(practice_id="INS-03", do_this="**Do it.**", status="current", strength="single",
        scope="general", evidence="[Src](https://example.com/s)"):
    return f"| {practice_id} | {do_this} | {status} | {strength} | {scope} | {evidence} |"


class KbCheckTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, pages):
        """Write {filename: text} into topics/."""
        (self.root / "topics").mkdir(exist_ok=True)
        for name, text in pages.items():
            (self.root / "topics" / name).write_text(text, encoding="utf-8")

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
        self.assert_one_error("Strength 'weak' must be one of: strong, single, opinion")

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
        one_link = ROW_1.replace(" · [Doc](https://example.com/a)", "")
        self.write({"instructions.md": page().replace(ROW_1, one_link)})
        self.assertEqual(self.problems("error"), [])
        self.assertEqual(len(self.problems("warning")), 1)
        self.assertIn("INS-01 is 'strong' with one link", self.problems("warning")[0])

    def test_strong_with_one_measured_link_is_clean(self):
        one_link = ROW_1.replace(" · [Doc](https://example.com/a)", "")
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

    # --- INDEX.md and exit codes -----------------------------------------

    EXPECTED_INDEX = """\
# Index (generated by scripts/kb_check.py --write-index; do not edit)

| Page | Summary | Practices | Last reviewed |
| --- | --- | --- | --- |
| [instructions](topics/instructions.md) | How to work with instructions. | 2 | 2026-11-01 |
| [review](topics/review.md) | How to work with review. | 2 | 2026-11-01 |

### instructions

- INS-01 — Keep the file short. (current, strong, general)
- INS-02 — Name the test command. (contested, single, claude-code)

### review

- REV-01 — Keep the file short. (current, strong, general)
- REV-02 — Name the test command. (contested, single, claude-code)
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
        self.write({"instructions.md": page().replace(" · [Doc](https://example.com/a)", "")})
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
