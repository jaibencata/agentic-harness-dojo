"""Offline tests for check_links.py. Run: python3 -m unittest discover -s <scripts folder> -p 'test_*.py'"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_links  # noqa: E402


class Links(unittest.TestCase):
    def test_finds_web_links_and_where_they_are_cited(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "topics").mkdir()
            (root / "topics" / "a.md").write_text(
                "[Katz 06:12](https://youtu.be/abc?t=372) and [local](INDEX.md) and [x](https://e.com/p)\n")
            (root / "b.md").write_text("[again](https://e.com/p)\n")
            found = check_links.links(root)
        self.assertEqual(set(found), {"https://youtu.be/abc?t=372", "https://e.com/p"})
        self.assertEqual(sorted(found["https://e.com/p"]), ["b.md", "topics/a.md"])

    def test_youtube_goes_through_oembed_without_the_timestamp(self):
        probe = check_links.probe_url("https://youtu.be/abc?t=372")
        self.assertTrue(probe.startswith("https://www.youtube.com/oembed?format=json&url="))
        self.assertIn("youtu.be%2Fabc", probe)
        self.assertNotIn("372", probe)
        self.assertEqual(check_links.probe_url("https://e.com/p"), "https://e.com/p")

    def test_verdicts(self):
        self.assertEqual(check_links.verdict(200), "ok")
        self.assertEqual(check_links.verdict(301), "ok")
        self.assertEqual(check_links.verdict(404), "broken")
        self.assertEqual(check_links.verdict(410), "broken")
        self.assertEqual(check_links.verdict(None), "broken")
        self.assertEqual(check_links.verdict(403), "warn")
        self.assertEqual(check_links.verdict(429), "warn")
        self.assertEqual(check_links.verdict(503), "warn")
        self.assertEqual(check_links.verdict(400, youtube=True), "broken")
        self.assertEqual(check_links.verdict(401, youtube=True), "warn")  # embedding disabled


if __name__ == "__main__":
    unittest.main()
