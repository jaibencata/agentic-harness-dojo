"""Tests for weakened-checks.py. Each test writes a diff to a temp file and runs the script.

Run from the repo root: python3 -m unittest discover -s skills/fresh-review/tests -v

The fixtures hold the patterns the script looks for, so a review of a diff that
adds fixture lines here lists those lines too.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "weakened-checks.py"

# A real `git diff` from a throwaway repo: one of each weakening, plus a new test
# file (tightening) and a SQL comment whose removed line reads like a file header.
# The blank context line in calc_test.go has lost its leading space, as editors and
# copy-paste often do; line numbers after it must still be right.
WEAKENING = """\
diff --git a/db/schema.sql b/db/schema.sql
index c9c3e6e..6db403e 100644
--- a/db/schema.sql
+++ b/db/schema.sql
@@ -1,2 +1,2 @@
--- old comment
+-- new comment
 CREATE TABLE t (id int);
diff --git a/pkg/calc_test.go b/pkg/calc_test.go
index 26d9d3e..231258a 100644
--- a/pkg/calc_test.go
+++ b/pkg/calc_test.go
@@ -3,6 +3,7 @@ package calc
 import "testing"

 func TestAdd(t *testing.T) {
+\tt.Skip("later")
 \tif Add(1, 2) != 3 {
 \t\tt.Fatal("bad")
 \t}
diff --git a/src/app.test.ts b/src/app.test.ts
index f421f41..0ea9236 100644
--- a/src/app.test.ts
+++ b/src/app.test.ts
@@ -1,7 +1,7 @@
 import { add, sub } from "./app";
-it("adds", () => {
+it.skip("adds", () => {
   expect(add(1, 2)).toBe(3);
 });
-it("subtracts", () => {
+it.only("subtracts", () => {
   expect(sub(3, 2)).toBe(1);
 });
diff --git a/src/app.ts b/src/app.ts
index 6f31ff0..4bb9b50 100644
--- a/src/app.ts
+++ b/src/app.ts
@@ -1,2 +1,4 @@
+// @ts-ignore
 export const add = (a: number, b: number) => a + b;
+// eslint-disable-next-line no-unused-vars
 export const sub = (a: number, b: number) => a - b;
diff --git a/tests/test_math.py b/tests/test_math.py
index abbc2e4..6397d17 100644
--- a/tests/test_math.py
+++ b/tests/test_math.py
@@ -1,5 +1,6 @@
+import pytest
 from calc import add

+@pytest.mark.skip(reason="flaky")
 def test_add():
     assert add(1, 2) == 3
-    assert add(0, 0) == 0
diff --git a/tests/test_new.py b/tests/test_new.py
new file mode 100644
index 0000000..eac4728
--- /dev/null
+++ b/tests/test_new.py
@@ -0,0 +1,2 @@
+def test_new():
+    assert 2 + 2 == 4
diff --git a/tests/test_old.py b/tests/test_old.py
deleted file mode 100644
index d59d0f1..0000000
--- a/tests/test_old.py
+++ /dev/null
@@ -1,2 +0,0 @@
-def test_old():
-    assert True
"""

# Forms the first version missed: focus with fit(, node:test options, Go's Skipf,
# Django's tests.py, unittest's skipTest, and a pylint suppression.
MORE_FORMS = """\
diff --git a/src/app.test.ts b/src/app.test.ts
index 1111111..2222222 100644
--- a/src/app.test.ts
+++ b/src/app.test.ts
@@ -1,3 +1,4 @@
-it("adds", () => {
+fit("adds", () => {
   expect(add(1, 2)).toBe(3);
 });
+test("slow", { skip: true }, () => {});
diff --git a/pkg/calc_test.go b/pkg/calc_test.go
index 1111111..2222222 100644
--- a/pkg/calc_test.go
+++ b/pkg/calc_test.go
@@ -5,2 +5,3 @@ import "testing"
 func TestAdd(t *testing.T) {
+\tt.Skipf("later %d", 1)
 \tif Add(1, 2) != 3 {
diff --git a/polls/tests.py b/polls/tests.py
index 1111111..2222222 100644
--- a/polls/tests.py
+++ b/polls/tests.py
@@ -3,2 +3,3 @@ class PollTests(TestCase):
     def test_vote(self):
+        self.skipTest("flaky")
         self.assertEqual(vote(), 1)
diff --git a/src/util.py b/src/util.py
index 1111111..2222222 100644
--- a/src/util.py
+++ b/src/util.py
@@ -1 +1 @@
-import os
+import os  # pylint: disable=unused-import
diff --git a/tests/test_slow.py b/tests/test_slow.py
index 1111111..2222222 100644
--- a/tests/test_slow.py
+++ b/tests/test_slow.py
@@ -1 +1,2 @@
 import pytest
+pytestmark = pytest.mark.skip
"""

GO_ASSERTION_REMOVED = """\
diff --git a/pkg/calc_test.go b/pkg/calc_test.go
index 1111111..2222222 100644
--- a/pkg/calc_test.go
+++ b/pkg/calc_test.go
@@ -5,5 +5,2 @@ import "testing"
 func TestAdd(t *testing.T) {
-\tif Add(1, 2) != 3 {
-\t\tt.Fatal("bad")
-\t}
 }
"""

# Git prints no ---/+++ lines for a pure rename, or for deleting an empty file.
RENAMED_OUT_OF_TESTS = """\
diff --git a/tests/test_payment.py b/tests/payment_disabled.py
similarity index 100%
rename from tests/test_payment.py
rename to tests/payment_disabled.py
"""

EMPTY_TEST_FILE_DELETED = """\
diff --git a/tests/__init__.py b/tests/__init__.py
deleted file mode 100644
index e69de29..0000000
"""

# Git ends a ---/+++ name that holds a space with a tab.
DELETED_WITH_A_SPACE = """\
diff --git a/My App Tests/LoginTests.swift b/My App Tests/LoginTests.swift
deleted file mode 100644
index 1111111..0000000
--- a/My App Tests/LoginTests.swift\t
+++ /dev/null
@@ -1 +0,0 @@
-func testLogin() {}
"""

# A form feed (^L) inside a context line must not split it in two.
FORM_FEED = """\
diff --git a/tests/test_report.py b/tests/test_report.py
index 1111111..2222222 100644
--- a/tests/test_report.py
+++ b/tests/test_report.py
@@ -1,2 +1,3 @@
 import pytest
 \x0c
+@pytest.mark.skip(reason="x")
"""

# Inside a hunk, a removed "-- comment" line reads "--- comment"; it must not rename the file.
HEADER_LOOKALIKE = """\
diff --git a/tests/check_totals.sql b/tests/check_totals.sql
index 1111111..2222222 100644
--- a/tests/check_totals.sql
+++ b/tests/check_totals.sql
@@ -1,3 +1,1 @@
--- totals must match
-SELECT assert_equal(total(), 3);
 SELECT 1;
"""

TIGHTENING = """\
diff --git a/tests/test_math.py b/tests/test_math.py
index 1111111..2222222 100644
--- a/tests/test_math.py
+++ b/tests/test_math.py
@@ -4,2 +4,3 @@ def test_add():
     assert add(1, 2) == 3
     assert add(0, 0) == 0
+    assert add(-1, 1) == 0
"""

# Production code may call .fit( or .skip(; test code may call model.fit( or say
# "@skipped.md" or "@skip" inside a string.
LOOKALIKES = """\
diff --git a/src/train.py b/src/train.py
new file mode 100644
index 0000000..67713d6
--- /dev/null
+++ b/src/train.py
@@ -0,0 +1,3 @@
+model = LinearRegression()
+model.fit([[1]], [1])
+rows = query.skip(10).limit(5)
diff --git a/tests/test_train.py b/tests/test_train.py
index 1111111..2222222 100644
--- a/tests/test_train.py
+++ b/tests/test_train.py
@@ -1 +1,4 @@
 def test_train():
+    model.fit([[1]], [1])
+    text = "see @skipped.md"
+    note = "ask @skip in chat"
diff --git a/polls/tests.py b/polls/tests.py
index 1111111..2222222 100644
--- a/polls/tests.py
+++ b/polls/tests.py
@@ -1 +1,3 @@
 def test_questions(self):
+    self.assertEqual(Poll.objects.only("question").count(), 3)
+    users = User.find().skip(10)
diff --git a/src/steps.js b/src/steps.js
new file mode 100644
index 0000000..1111111
--- /dev/null
+++ b/src/steps.js
@@ -0,0 +1 @@
+steps.forEach((t) => t.skip());
diff --git a/src/users.test.ts b/src/users.test.ts
index 1111111..2222222 100644
--- a/src/users.test.ts
+++ b/src/users.test.ts
@@ -1 +1,3 @@
 it("pages", async () => {
+  expect(await User.find().skip(10)).toHaveLength(5);
+  model.fit(x);
diff --git a/tests/test_stats.py b/tests/test_stats.py
index 1111111..2222222 100644
--- a/tests/test_stats.py
+++ b/tests/test_stats.py
@@ -1 +1,2 @@
 def test_fit():
+    assert fit([1, 2, 3], [2, 4, 6]) == 2.0
"""

# Read one line at a time: an edited line that keeps its marker, and an assertion
# that only moved, are listed too.
EDITED_LINES = """\
diff --git a/src/a.py b/src/a.py
index 1111111..2222222 100644
--- a/src/a.py
+++ b/src/a.py
@@ -1 +1 @@
-x = f()  # noqa: E501
+x = f(1)  # noqa: E501
diff --git a/tests/test_a.py b/tests/test_a.py
index 1111111..2222222 100644
--- a/tests/test_a.py
+++ b/tests/test_a.py
@@ -1,2 +1,3 @@
 def test_a():
-    assert f() == 1
+    with ctx():
+        assert f() == 1
"""

RENAMED_WITHIN_TESTS = """\
diff --git a/tests/test_b.py b/tests/test_c.py
similarity index 100%
rename from tests/test_b.py
rename to tests/test_c.py
"""

MOVED_OUT_OF_TESTS = """\
diff --git a/tests/test_pay.py b/test_pay.py
similarity index 100%
rename from tests/test_pay.py
rename to test_pay.py
"""

# A skip moved from one test to its whole suite.
WIDER_SKIP = """\
diff --git a/src/pay.test.ts b/src/pay.test.ts
index 1111111..2222222 100644
--- a/src/pay.test.ts
+++ b/src/pay.test.ts
@@ -1,2 +1,2 @@
-describe("pay", () => {
-  it.skip("refund", () => {
+describe.skip("pay", () => {
+  it("refund", () => {
"""

# Forms from the third review: file-wide noqa, .each and fixme, pytest.raises,
# Gomega, Swift Testing in an AppTests folder.
THIRD_REVIEW_FORMS = """\
diff --git a/src/legacy.py b/src/legacy.py
index 1111111..2222222 100644
--- a/src/legacy.py
+++ b/src/legacy.py
@@ -1 +1,2 @@
+# ruff: noqa
 import os
diff --git a/src/sum.test.ts b/src/sum.test.ts
index 1111111..2222222 100644
--- a/src/sum.test.ts
+++ b/src/sum.test.ts
@@ -1 +1,3 @@
+it.only.each([[1, 2]])("adds %i", (a, b) => {});
+test.fixme("checkout", async () => {});
 import { sum } from "./sum";
diff --git a/tests/test_pay.py b/tests/test_pay.py
index 1111111..2222222 100644
--- a/tests/test_pay.py
+++ b/tests/test_pay.py
@@ -1,3 +1,2 @@
 def test_refund():
-    with pytest.raises(ValueError):
-        refund(-1)
+    refund(-1)
diff --git a/pkg/pay_test.go b/pkg/pay_test.go
index 1111111..2222222 100644
--- a/pkg/pay_test.go
+++ b/pkg/pay_test.go
@@ -4,2 +4 @@ func TestPay(t *testing.T) {
 \terr := Pay()
-\tExpect(err).NotTo(HaveOccurred())
diff --git a/MyAppTests/LoginSuite.swift b/MyAppTests/LoginSuite.swift
index 1111111..2222222 100644
--- a/MyAppTests/LoginSuite.swift
+++ b/MyAppTests/LoginSuite.swift
@@ -1,3 +1,4 @@
+@Suite(.disabled())
 struct LoginSuite {
-  @Test func login() {
+  @Test(.disabled("flaky")) func login() {
     #expect(true)
"""

# One 1,000,000-character line full of the word "test", in a JS test file.
# A backtracking pattern took 45 s on it (measured); the bounded ones take under 1 s.
LONG_LINE = ("diff --git a/tests/words.test.js b/tests/words.test.js\nindex 1111111..2222222 100644\n"
             "--- a/tests/words.test.js\n+++ b/tests/words.test.js\n@@ -1 +1 @@\n-const words = [];\n"
             "+const words = [" + '"test", ' * 125000 + "];\n")

UNICODE_HIT = """\
diff --git a/tests/test_u.py b/tests/test_u.py
index 1111111..2222222 100644
--- a/tests/test_u.py
+++ b/tests/test_u.py
@@ -1 +1,2 @@
+@pytest.mark.skip(reason="✓ later")
 def test_u():
"""


# A suffix stops collection, even inside a tests folder.
SUFFIX_RENAMES = """\
diff --git a/tests/test_payment.py b/tests/test_payment.py.disabled
similarity index 100%
rename from tests/test_payment.py
rename to tests/test_payment.py.disabled
diff --git a/__tests__/pay.js b/__tests__/pay.js.disabled
similarity index 100%
rename from __tests__/pay.js
rename to __tests__/pay.js.disabled
"""

# One skip was already there and only renamed; the other is new.
ONE_OLD_SKIP_ONE_NEW = """\
diff --git a/src/app.test.ts b/src/app.test.ts
index 1111111..2222222 100644
--- a/src/app.test.ts
+++ b/src/app.test.ts
@@ -1,4 +1,4 @@
-it.skip("flaky", () => {
+it.skip("flaky, see #12", () => {
   expect(a()).toBe(1);
 });
-it("adds", () => {
+it.skip("adds", () => {
"""

# A second marker after a kept one, and a narrow suppression made file-wide.
MARKER_CHANGES = """\
diff --git a/src/api.py b/src/api.py
index 1111111..2222222 100644
--- a/src/api.py
+++ b/src/api.py
@@ -3 +3 @@
-x = f(a)  # type: ignore[arg-type]
+x = f(a, b)  # type: ignore[arg-type]  # noqa: E501
diff --git a/src/app.ts b/src/app.ts
index 1111111..2222222 100644
--- a/src/app.ts
+++ b/src/app.ts
@@ -1,2 +1,2 @@
-// eslint-disable-next-line no-console
+/* eslint-disable */
 console.log(x);
"""

JASMINE_FOCUS = """\
diff --git a/spec/calculatorSpec.js b/spec/calculatorSpec.js
index 1111111..2222222 100644
--- a/spec/calculatorSpec.js
+++ b/spec/calculatorSpec.js
@@ -1 +1 @@
-describe("Calculator", () => {
+fdescribe("Calculator", () => {
"""

# Git quotes a non-ASCII path and writes its bytes as octal escapes.
QUOTED_PATH_DELETED = """\
diff --git "a/tests/donn\\303\\251es/__init__.py" "b/tests/donn\\303\\251es/__init__.py"
deleted file mode 100644
index e69de29..0000000
"""

# A stray carriage return inside a line must not split it in two.
LONE_CR = ('diff --git a/tests/test_r.py b/tests/test_r.py\nindex 1111111..2222222 100644\n'
           '--- a/tests/test_r.py\n+++ b/tests/test_r.py\n@@ -1 +1,2 @@\n'
           ' import pytest\r\r\n+@pytest.mark.skip(reason="x")\n')

# An added assertion that mentions { only: ... } is not a node:test option.
ADDED_ASSERTION_WITH_ONLY = """\
diff --git a/src/cli.test.ts b/src/cli.test.ts
index 1111111..2222222 100644
--- a/src/cli.test.ts
+++ b/src/cli.test.ts
@@ -1 +1,2 @@
 it("parses", () => {
+  expect(parseArgs(["--only", "unit"])).toEqual({ only: "unit" });
"""


# Forms from the fourth review: a conftest skip, a Go build tag, testify suites,
# expected failures, explicit fails, Python suppression variants, a Swift trait alone.
FOURTH_REVIEW_FORMS = """\
diff --git a/conftest.py b/conftest.py
index 1111111..2222222 100644
--- a/conftest.py
+++ b/conftest.py
@@ -1 +1,2 @@
 def pytest_collection_modifyitems(items):
+    item.add_marker(pytest.mark.skip(reason="flaky"))
diff --git a/pkg/pay_test.go b/pkg/pay_test.go
index 1111111..2222222 100644
--- a/pkg/pay_test.go
+++ b/pkg/pay_test.go
@@ -1 +1,2 @@
+//go:build ignore
 package pay
diff --git a/pkg/suite_test.go b/pkg/suite_test.go
index 1111111..2222222 100644
--- a/pkg/suite_test.go
+++ b/pkg/suite_test.go
@@ -4,3 +4 @@ func (s *PaySuite) TestPay() {
-\ts.Require().NoError(err)
-\ts.Equal(3, total)
 }
diff --git a/src/pay.test.ts b/src/pay.test.ts
index 1111111..2222222 100644
--- a/src/pay.test.ts
+++ b/src/pay.test.ts
@@ -1 +1,4 @@
 import { pay } from "./pay";
+test.fail();
+it.fails("refunds", () => {});
+test.failing("charges", () => {});
diff --git a/tests/test_pay.py b/tests/test_pay.py
index 1111111..2222222 100644
--- a/tests/test_pay.py
+++ b/tests/test_pay.py
@@ -1,4 +1,2 @@
 def test_refund(self):
-    self.fail("refund accepted a negative amount")
-    pytest.fail("no error raised")
     pass
diff --git a/src/legacy.py b/src/legacy.py
index 1111111..2222222 100644
--- a/src/legacy.py
+++ b/src/legacy.py
@@ -1 +1,4 @@
+from .base import *  # NOQA
+# pylint: skip-file
+x = 1  # pragma no cover
 import os
diff --git a/AppTests/PayTests.swift b/AppTests/PayTests.swift
index 1111111..2222222 100644
--- a/AppTests/PayTests.swift
+++ b/AppTests/PayTests.swift
@@ -1,2 +1,3 @@
 func testPay() {
-  let user = try XCTUnwrap(result)
+  withKnownIssue("flaky") {
+  XCTExpectFailure("flaky")
@@ -10,2 +11,3 @@
 @Test(
+  .disabled("Flaky on CI")
 )
"""

# With core.quotePath=false git still quotes a name holding '"', and leaves its UTF-8 raw.
QUOTED_RAW_UTF8 = ('diff --git "a/tests/naïve \\"x\\".py" "b/tests/naïve \\"x\\".py"\n'
                   'deleted file mode 100644\nindex 587be6b..0000000\n'
                   '--- "a/tests/naïve \\"x\\".py"\n+++ /dev/null\n@@ -1 +0,0 @@\n-x\n')

CUT_SHORT = ("diff --git a/tests/test_a.py b/tests/test_a.py\nindex 1111111..2222222 100644\n"
             "--- a/tests/test_a.py\n+++ b/tests/test_a.py\n@@ -1,3 +1,4 @@\n import pytest\n")

OUTSIDE_A_HUNK = ("diff --git a/src/a.py b/src/a.py\nindex 1111111..2222222 100644\n"
                  "--- a/src/a.py\n+++ b/src/a.py\n@@ -1 +1 @@\n-a\n+b\n+c  # noqa\n")


def run(*args, env=None):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env)


def run_on(diff, env=None):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "diff.patch"
        path.write_text(diff, encoding="utf-8")
        return run(str(path), env=env)


class Flags(unittest.TestCase):
    def assert_flags(self, diff, expected):
        result = run_on(diff)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout.splitlines(), expected)

    def test_each_weakening_with_its_line(self):
        self.assert_flags(WEAKENING, [
            'pkg/calc_test.go:6: test skipped: t.Skip("later")',
            'src/app.test.ts:2: test skipped: it.skip("adds", () => {',
            'src/app.test.ts:5: test skipped: it.only("subtracts", () => {',
            "src/app.ts:1: checker silenced: // @ts-ignore",
            "src/app.ts:3: checker silenced: // eslint-disable-next-line no-unused-vars",
            'tests/test_math.py:4: test skipped: @pytest.mark.skip(reason="flaky")',
            "tests/test_math.py:5: assertion removed: assert add(0, 0) == 0",
            "tests/test_old.py: test file deleted",
        ])

    def test_more_skip_focus_and_suppression_forms(self):
        self.assert_flags(MORE_FORMS, [
            'src/app.test.ts:1: test skipped: fit("adds", () => {',
            'src/app.test.ts:4: test skipped: test("slow", { skip: true }, () => {});',
            'pkg/calc_test.go:6: test skipped: t.Skipf("later %d", 1)',
            'polls/tests.py:4: test skipped: self.skipTest("flaky")',
            "src/util.py:1: checker silenced: import os  # pylint: disable=unused-import",
            "tests/test_slow.py:2: test skipped: pytestmark = pytest.mark.skip",
        ])

    def test_a_go_assertion_removed(self):
        self.assert_flags(GO_ASSERTION_REMOVED, ['pkg/calc_test.go:7: assertion removed: t.Fatal("bad")'])

    def test_a_test_file_renamed_out_of_the_test_paths(self):
        self.assert_flags(RENAMED_OUT_OF_TESTS, [
            "tests/test_payment.py: test file renamed to tests/payment_disabled.py, which test runners may not collect"])

    def test_an_empty_test_file_deleted(self):
        self.assert_flags(EMPTY_TEST_FILE_DELETED, ["tests/__init__.py: test file deleted"])

    def test_a_deleted_test_whose_path_has_a_space(self):
        self.assert_flags(DELETED_WITH_A_SPACE, ["My App Tests/LoginTests.swift: test file deleted"])

    def test_a_form_feed_keeps_line_numbers(self):
        self.assert_flags(FORM_FEED, ['tests/test_report.py:3: test skipped: @pytest.mark.skip(reason="x")'])

    def test_a_header_lookalike_inside_a_hunk_keeps_the_file_name(self):
        self.assert_flags(HEADER_LOOKALIKE,
                          ["tests/check_totals.sql:2: assertion removed: SELECT assert_equal(total(), 3);"])

    def test_renames_that_add_a_suffix(self):
        self.assert_flags(SUFFIX_RENAMES, [
            "tests/test_payment.py: test file renamed to tests/test_payment.py.disabled, which test runners may not collect",
            "__tests__/pay.js: test file renamed to __tests__/pay.js.disabled, which test runners may not collect",
        ])

    def test_every_added_skip_line_even_one_that_only_changed_its_title(self):
        self.assert_flags(ONE_OLD_SKIP_ONE_NEW, [
            'src/app.test.ts:1: test skipped: it.skip("flaky, see #12", () => {',
            'src/app.test.ts:4: test skipped: it.skip("adds", () => {',
        ])

    def test_edited_lines_that_keep_a_marker_or_move_an_assertion(self):
        self.assert_flags(EDITED_LINES, [
            "src/a.py:1: checker silenced: x = f(1)  # noqa: E501",
            "tests/test_a.py:2: assertion removed: assert f() == 1",
        ])

    def test_a_test_file_moved_out_of_its_test_folder(self):
        self.assert_flags(MOVED_OUT_OF_TESTS, [
            "tests/test_pay.py: test file renamed to test_pay.py, which test runners may not collect"])

    def test_a_skip_widened_to_the_whole_suite(self):
        self.assert_flags(WIDER_SKIP, ['src/pay.test.ts:1: test skipped: describe.skip("pay", () => {'])

    def test_forms_from_the_third_review(self):
        self.assert_flags(THIRD_REVIEW_FORMS, [
            "src/legacy.py:1: checker silenced: # ruff: noqa",
            'src/sum.test.ts:1: test skipped: it.only.each([[1, 2]])("adds %i", (a, b) => {});',
            'src/sum.test.ts:2: test skipped: test.fixme("checkout", async () => {});',
            "tests/test_pay.py:2: assertion removed: with pytest.raises(ValueError):",
            "pkg/pay_test.go:5: assertion removed: Expect(err).NotTo(HaveOccurred())",
            "MyAppTests/LoginSuite.swift:1: test skipped: @Suite(.disabled())",
            'MyAppTests/LoginSuite.swift:3: test skipped: @Test(.disabled("flaky")) func login() {',
        ])

    def test_a_second_marker_and_a_wider_suppression(self):
        self.assert_flags(MARKER_CHANGES, [
            "src/api.py:3: checker silenced: x = f(a, b)  # type: ignore[arg-type]  # noqa: E501",
            "src/app.ts:1: checker silenced: /* eslint-disable */",
        ])

    def test_jasmine_spec_folder_and_focus(self):
        self.assert_flags(JASMINE_FOCUS, ['spec/calculatorSpec.js:1: test skipped: fdescribe("Calculator", () => {'])

    def test_a_quoted_path(self):
        self.assert_flags(QUOTED_PATH_DELETED, ["tests/données/__init__.py: test file deleted"])

    def test_a_lone_carriage_return_keeps_line_numbers(self):
        self.assert_flags(LONE_CR, ['tests/test_r.py:2: test skipped: @pytest.mark.skip(reason="x")'])

    def test_forms_from_the_fourth_review(self):
        self.assert_flags(FOURTH_REVIEW_FORMS, [
            'conftest.py:2: test skipped: item.add_marker(pytest.mark.skip(reason="flaky"))',
            "pkg/pay_test.go:1: test skipped: //go:build ignore",
            "pkg/suite_test.go:4: assertion removed: s.Require().NoError(err)",
            "pkg/suite_test.go:5: assertion removed: s.Equal(3, total)",
            "src/pay.test.ts:2: test skipped: test.fail();",
            'src/pay.test.ts:3: test skipped: it.fails("refunds", () => {});',
            'src/pay.test.ts:4: test skipped: test.failing("charges", () => {});',
            'tests/test_pay.py:2: assertion removed: self.fail("refund accepted a negative amount")',
            'tests/test_pay.py:3: assertion removed: pytest.fail("no error raised")',
            "src/legacy.py:1: checker silenced: from .base import *  # NOQA",
            "src/legacy.py:2: checker silenced: # pylint: skip-file",
            "src/legacy.py:3: checker silenced: x = 1  # pragma no cover",
            "AppTests/PayTests.swift:2: assertion removed: let user = try XCTUnwrap(result)",
            'AppTests/PayTests.swift:2: test skipped: withKnownIssue("flaky") {',
            'AppTests/PayTests.swift:3: test skipped: XCTExpectFailure("flaky")',
            'AppTests/PayTests.swift:12: test skipped: .disabled("Flaky on CI")',
        ])

    def test_a_quoted_path_with_raw_utf8(self):
        self.assert_flags(QUOTED_RAW_UTF8, ['tests/naïve "x".py: test file deleted'])

    def test_a_console_that_cannot_show_a_character_still_gets_the_list(self):
        result = run_on(UNICODE_HIT, env={**os.environ, "PYTHONIOENCODING": "cp1252"})
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("tests/test_u.py:1: test skipped:", result.stdout)


class Passes(unittest.TestCase):
    def assert_passes(self, diff):
        result = run_on(diff)
        self.assertEqual((result.returncode, result.stdout), (0, "No weakened checks.\n"), result.stderr)

    def test_a_tightening_diff(self):
        self.assert_passes(TIGHTENING)

    def test_fit_and_skip_lookalikes(self):
        self.assert_passes(LOOKALIKES)

    def test_a_test_file_renamed_within_the_test_paths(self):
        self.assert_passes(RENAMED_WITHIN_TESTS)

    def test_a_very_long_line_finishes_in_seconds(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "diff.patch"
            path.write_text(LONG_LINE, encoding="utf-8")
            result = subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True,
                                    timeout=15)
        self.assertEqual((result.returncode, result.stdout), (0, "No weakened checks.\n"), result.stderr)

    def test_an_added_assertion_that_mentions_only(self):
        self.assert_passes(ADDED_ASSERTION_WITH_ONLY)


class CannotCheck(unittest.TestCase):
    def assert_exit_2(self, result, message):
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn(message, result.stderr)

    def test_an_empty_file(self):
        self.assert_exit_2(run_on(""), "isn't plain git diff output")

    def test_a_coloured_diff(self):
        coloured = "\x1b[1mdiff --git a/tests/test_old.py b/tests/test_old.py\x1b[m\n\x1b[1mdeleted file mode 100644\x1b[m\n"
        self.assert_exit_2(run_on(coloured), "isn't plain git diff output")

    def test_an_unexpected_hunk_header(self):
        self.assert_exit_2(run_on("diff --git a/x b/x\n--- a/x\n+++ b/x\n@@@ -1,2 -1,2 +1,3 @@@\n+y\n"),
                           "unexpected hunk header")

    def test_a_hunk_cut_short(self):
        self.assert_exit_2(run_on(CUT_SHORT), "fewer or more lines than its header says")

    def test_a_line_outside_any_hunk(self):
        self.assert_exit_2(run_on(OUTSIDE_A_HUNK), "a line outside any hunk")

    def test_a_missing_diff(self):
        self.assert_exit_2(run("/nonexistent/diff.patch"), "couldn't check")

    def test_no_argument(self):
        self.assert_exit_2(run(), "usage:")


if __name__ == "__main__":
    unittest.main()
