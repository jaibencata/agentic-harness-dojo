#!/usr/bin/env python3
"""Tests for tells.py.

  python3 <skill>/tools/test_tells.py

Python 3.9 or later, standard library only; no network, and no files left behind.
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
sys.dont_write_bytecode = True  # no __pycache__ next to the skill
import tells  # noqa: E402

# One planted example per tell, and the text each quote must contain.
PLANTED = {
    "em-dash": ("We shipped it — finally.", "— finally"),
    "hype": ("This will unlock new markets.", "unlock"),
    "contrast": ("It's not just a tool, it's a partner.", "not just a tool"),
    "filler": ("I hope this finds you well. The invoice is attached.", "finds you well"),
    "transition": ("It's worth noting that the cache is cold.", "worth noting"),
    "announce": ("Below is a quick overview of the plan.", "Below is"),
    "reveal": ("The result? A 40% drop in tickets.", "The result?"),
    "triad": ("The new flow is fast, simple, and reliable.", "fast, simple, and reliable"),
    "fragments": ("Plan. Build. Ship. Then we rest.", "Plan. Build. Ship."),
}

CLEAN = """Hi Marta,

Can you sign the renewal by Friday 12 December? Legal approved it on Tuesday, and the price stays at $18,400 a year.

Two changes from last year: support hours move to 08:00-18:00 CET, and the notice period drops from 90 to 60 days.
I'm not sure the second one matters to you, but it's in clause 7.

The signed copy goes to Ana, Bo and Cy in procurement.
"""


class TellsTest(unittest.TestCase):
    def test_each_tell_is_counted_and_quoted(self):
        for name, (text, fragment) in PLANTED.items():
            with self.subTest(tell=name):
                hits = tells.analyse(text)["tells"][name]
                self.assertEqual(len(hits), 1, hits)
                self.assertIn(fragment, hits[0])

    def test_clean_email_has_no_tells(self):
        report = tells.analyse(CLEAN, "clean.md")
        self.assertEqual(report["total"], 0, report["tells"])

    def test_a_list_of_names_is_not_a_triad(self):
        self.assertEqual(tells.analyse("The copy goes to Ana, Bo and Cy.")["tells"]["triad"], [])

    def test_triads_that_open_a_sentence_or_drop_the_and(self):
        for text in ("Subtitle: Faster, smarter, and simpler.", "Every job, every technician, every time."):
            with self.subTest(text=text):
                self.assertEqual(len(tells.analyse(text)["tells"]["triad"]), 1)

    def test_slide_labels_are_not_figures_or_openers(self):
        deck = "# Slide 1\nSubtitle: Route planning takes 4 minutes.\n\n# Slide 2\nSubtitle: It runs nightly.\n\n" \
               "# Slide 3\nSubtitle: One form replaces three.\n"
        report = tells.analyse(deck, "deck.md")
        self.assertEqual((report["figures"], report["opener"]), (["4"], None))

    def test_code_and_urls_are_skipped(self):
        text = "Run `unlock --seamless` first.\n\n```\nx = 1  # delve — here\n```\nSee https://example.com/unlock.\n"
        self.assertEqual(tells.analyse(text)["total"], 0)

    def test_html_counts_visible_text_and_css(self):
        page = ("<!doctype html><html><head><style>body{font-family:'Inter',sans-serif;"
                "background:linear-gradient(135deg,#7c3aed,#3b82f6)}</style></head><body>"
                "<h1>Unlock the power of AI</h1><div>\U0001F680 <b>Fast</b></div>"
                "<script>var s = 'delve — seamless';</script></body></html>")
        report = tells.analyse(page, "page.html")
        self.assertEqual(report["tells"]["hype"], ["Unlock the power of AI"])
        self.assertEqual(report["tells"]["em-dash"], [])
        self.assertEqual(report["design"], {"gradients": 1, "blurs": 0, "fonts": ["Inter"], "unread_stylesheets": 0})
        self.assertEqual((report["emoji"], report["emoji_bullets"], report["bold"]), (1, 1, 1))

    def test_figures_and_ids_are_listed(self):
        report = tells.analyse("Uptime was 99.9% and onboarding 10x faster since INC-2231 on 2026-12-05 at 15:00.")
        self.assertEqual(report["figures"], ["10x", "15:00", "2026-12-05", "99.9%", "INC-2231"])

    def test_weekday_and_date_pairs_are_checked(self):
        today = tells.datetime.date(2026, 12, 5)
        text = ("Sign by Fri 12 Dec. Calls on Thursday, December 17 and Tue 5 Jan. "
                "Paid on Fri 12 Dec 2025. Due Mon 31 Feb.")
        got = [(w["quote"], w["actual"], w["year"], w["match"]) for w in tells.weekdays(text, today)]
        self.assertEqual(sorted(got, key=lambda g: g[0]), [
            ("Fri 12 Dec", "Saturday", 2026, False),
            ("Fri 12 Dec 2025", "Friday", 2025, True),
            ("Mon 31 Feb", None, None, False),
            ("Thursday, December 17", "Thursday", 2026, True),
            ("Tue 5 Jan", "Tuesday", 2027, True),
        ])
        out = tells.render(tells.analyse("Sign by Fri 12 Dec.", "x.md", today))
        self.assertIn('WEEKDAY WRONG: "Fri 12 Dec" is a Saturday in 2026', out)
        out = tells.render(tells.analyse("Sign by Fri 11 Dec.", "x.md", today))
        self.assertIn("weekdays: 1 checked, 0 wrong; other date forms are not checked", out)
        out = tells.render(tells.analyse("Sign by Fri 11 Dec. Review Wed 17 Dec.", "x.md", today))
        self.assertIn("weekdays: 2 checked, 1 wrong", out)

    def test_more_date_forms_and_the_year_guess(self):
        today = tells.datetime.date(2026, 12, 6)
        cases = {
            "11 Dec (Fri)": ("Friday", True), "December 11 (Friday)": ("Friday", True),
            "Fri 2026-12-11": ("Friday", True), "2026-12-12 (Fri)": ("Saturday", False),
            "Fri 18 Dec, 1900": ("Friday", True), "Fri 18 Dec, 2030 CET": ("Friday", True),  # times, not years
            "Tuesday, September 11, 2001": ("Tuesday", True), "Fri 2001-09-14": ("Friday", True),
            "Fri 18 Dec 2030": ("Wednesday", False),  # a stated year that fits neither way is reported
        }
        for text, (actual, match) in cases.items():
            with self.subTest(text=text):
                (w,) = tells.weekdays(text, today)
                self.assertEqual((w["actual"], w["match"]), (actual, match))
        (w,) = tells.weekdays("Fri 11 Dec, 2015", today)  # fits in 2015 and in 2026: the stated year wins
        self.assertEqual((w["match"], w["year"]), (True, 2015))
        (w,) = tells.weekdays("We launched on Tue 2 Jun.", today)  # nearest is 2027, a Wednesday
        self.assertEqual((w["match"], w["year"], w["also"]), (False, 2027, [2026]))
        for text in ("On 11 Dec, sat down with Priya.", "Fri 3/12"):  # not a pair, and a form not checked
            with self.subTest(text=text):
                self.assertEqual(tells.weekdays(text, today), [])
        out = tells.render(tells.analyse("No dates here.", "x.md", today))
        self.assertIn("weekdays: no weekday and date pairs in the checked forms", out)

    def test_wrapped_lines_and_inline_tags_dont_split_a_phrase(self):
        md = "Thanks for the call. Let me know if you have any\nquestions about the quote.\n"
        self.assertEqual(len(tells.analyse(md, "x.md")["tells"]["filler"]), 1)
        for text in ("honestly it's fast, simple, and reliable\nwe should ship it",
                     "it's a partner, not a tool\nwe should pitch it that way"):  # a short line that ends a phrase
            with self.subTest(text=text):
                self.assertEqual(tells.analyse(text, "x.md")["total"], 1)
        page = ("<html><body><h2>Faster, simpler, and <span class='accent'>cheaper</span></h2>"
                "<p>It's not just\n   a tool, it's a partner.</p></body></html>")
        report = tells.analyse(page, "x.html")
        self.assertEqual((len(report["tells"]["triad"]), len(report["tells"]["contrast"])), (1, 1))

    def test_html_classes_stylesheets_code_and_counts(self):
        page = ("<html><head><link rel='stylesheet' href='deck.css'></head><body>"
                "<section class='bg-gradient-to-r from-purple-600 backdrop-blur-md blur-none'><h1>Plans</h1>"
                "<template><h2 class='bg-gradient-to-l'>Hidden</h2></template><p>See https://example.com/unlock</p>"
                "<ul><li>One</li><li>Two</li></ul><pre>delve — unlock</pre><p>Run <code>unlock</code> now.</p>"
                "</section></body></html>")
        report = tells.analyse(page, "x.html")
        self.assertEqual(report["design"], {"gradients": 1, "blurs": 1, "fonts": [], "unread_stylesheets": 1})
        self.assertEqual((report["headings"], report["list_items"], report["total"]), (1, 2, 0))
        self.assertIn("1 linked stylesheets not read", tells.render(report))

    def test_markdown_counts_skip_code(self):
        md = "Fixed the bug.\n\n```sh\n# reproduce\nmake test\n```\nSee `__init__` for details.\n"
        report = tells.analyse(md, "x.md")
        self.assertEqual((report["headings"], report["bold"]), (0, 0))

    def test_fewer_false_hits(self):
        text = "Hours are 9:00 – 17:00. The job needs elevated privileges."
        self.assertEqual(tells.analyse(text)["total"], 0)
        for text in ("We closed Q3 – a record quarter.", "The café – our favourite."):
            with self.subTest(text=text):
                self.assertEqual(len(tells.analyse(text)["tells"]["em-dash"]), 1)
        self.assertEqual(tells.analyse("covid-19 cases on x86-64 builds")["figures"], [])

    def test_figures_keep_suffixes_signs_and_short_ids(self):
        report = tells.analyse("Revenue hit $1.2M, churn fell -12%, 10K users; see P-028.")
        self.assertEqual(report["figures"], ["$1.2M", "-12%", "10K", "P-028"])

    def test_repeated_opener_is_reported(self):
        text = "This works. This is fast. This is cheap. Then it ships."
        self.assertEqual(tells.analyse(text)["opener"], ["this", 3])

    def test_report_lists_hits_then_the_empty_tells(self):
        out = tells.render(tells.analyse("We shipped it — finally.", "x.md"))
        self.assertIn('em-dash      1  "We shipped it — finally."', out)
        self.assertIn("none: hype, contrast", out)
        self.assertTrue(out.endswith("tells: 1 in 4 words. One hit is fine; a pattern is a tell."))

    def test_cli_json_and_unreadable_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "draft.md"
            path.write_text("Hope this helps!\n", encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(tells.main([str(path), "--json"]), 0)
            self.assertEqual(json.loads(buf.getvalue())["tells"]["filler"], ["Hope this helps!"])
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(tells.main([str(Path(tmp) / "missing.md")]), 2)
            self.assertIn("can't read", err.getvalue())

    def test_the_skill_file_passes_its_own_check(self):
        report = tells.analyse((TOOLS.parent / "SKILL.md").read_text(encoding="utf-8"), "SKILL.md")
        for name in ("em-dash", "hype", "filler"):
            with self.subTest(tell=name):
                self.assertEqual(report["tells"][name], [])


if __name__ == "__main__":
    unittest.main()
