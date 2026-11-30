#!/usr/bin/env python3
"""List the lines in a diff that may weaken a check, for a person to approve.

It lists candidates, not verdicts:
- in test files, a line that adds a skip, a focus (focus skips the rest) or an
  expected failure, and a line that removes an assertion;
- in any file, a line that adds a lint, type or coverage suppression;
- a test file deleted, or renamed or moved where runners may not collect it.
It reads one line at a time, so an edited line that keeps its marker, or an
assertion that only moved, is listed too. The patterns cover the common forms in
JS/TS, Python, Go and Swift. Left to the reviewer: checks turned off in CI or
tool config, and a test switched off by renaming its function.

Usage: weakened-checks.py <diff.patch>   (from git diff --no-ext-diff --no-color)
Exit:  0 nothing listed, 1 listed (one file:line each), 2 the check didn't run:
       no argument, unreadable, not a git diff, a hunk cut short or overlong, or a crash.
Needs Python 3.7 or later.
"""
import os
import re
import sys

TEST_DIR = re.compile(r"(^|/)(__tests__|tests?|[\w-]*Tests?|spec)/")  # tests/, __tests__/, AppTests/, spec/
TEST_NAME = re.compile("|".join([  # most runners pick test files by name
    r"(^|/)(tests?|test_[^/]*|conftest)\.py$",     # Python: tests.py, test_x.py, conftest.py
    r"[._-](test|spec)\.[^/.]+$|\.cy\.[jt]sx?$",   # x_test.go, x.test.ts, x_spec.rb, x.cy.ts
    r"Spec\.[cm]?[jt]sx?$|Tests?\.swift$",         # Jasmine: xSpec.js; Swift: XTests.swift
]))
SKIP = {  # by language, so one stack's words can't trip another's tests; bounded: no ".*"
    "js": re.compile("|".join([
        r"\b(it|test|describe|suite|context|bench|this|t)(\.\w+)*?\.(skip\w*|only|todo|fixme)(\(|\.each\b)",
        r"\b(it|test)(\.\w+)*?\.(fails?|failing)\(",   # expected failure: it.fails( test.failing( test.fail(
        r"(?<![\w.$])[fx](it|describe|test)\(",        # xit( fdescribe(, not model.fit(
        r"\b(it|test|describe|suite)\s*\(\s*(\"[^\"]*\"|'[^']*'|`[^`]*`)\s*,\s*\{[^}]*\b(skip|only|todo)\s*:",
    ])),
    "py": re.compile("|".join([
        r"\bpytest\.mark\.(skip\w*|xfail)|@mark\.(skip\w*|xfail)|pytest\.(skip|xfail)\(",
        r"^@(unittest\.)?(skip|skipIf|skipUnless|expectedFailure)\b|\bskipTest\(|\bSkipTest\b",
    ])),
    "go": re.compile(r"\bt\.Skip\w*\(|^//\s*(go:build|\+build)\b"),  # t.Skip(, a build tag that drops the file
    "swift": re.compile("|".join([
        r"XCTSkip\w*|\bXCTExpectFailure\b|\bwithKnownIssue\b",
        r"@(Test|Suite)\([^)]*\.disabled\(|^\.disabled\((\)|\"|if:)",  # a trait, also on its own line
    ])),
}
LANGUAGE = {".js": "js", ".jsx": "js", ".mjs": "js", ".cjs": "js", ".ts": "js", ".tsx": "js", ".mts": "js",
            ".cts": "js", ".py": "py", ".go": "go", ".swift": "swift"}
SILENCE = re.compile("|".join([
    r"@ts-(ignore|nocheck|expect-error)|eslint-disable|biome-ignore|deno-lint-ignore",
    r"(istanbul|c8|v8) ignore",                    # JS/TS coverage
    r"#\s*((ruff|flake8):\s*)?(noqa|NOQA|nosec)\b|#\s*type:\s*ignore|pylint:\s*(disable|skip-file)",
    r"pyright:\s*ignore|mypy:\s*ignore|pragma:?\s*no\s*cover",  # Python
    r"//\s*(nolint|lint:ignore)|swiftlint:disable",  # Go, Swift
]))
ASSERTION = re.compile("|".join([
    r"\b(assert\w*|expect)\b|\bpytest\.raises\(|\b(self|pytest)\.fail\(",  # also #expect, expect(
    r"\bt\.(Error|Fatal|Fail)\w*\(|\brequire\.\w+\(|\bExpect\(",          # Go: testing, testify, Gomega
    r"\.(Require|Assert)\(\)\.\w+\(|\bs\.(Equal|NotEqual|NoError|Error\w*|True|False|Nil|NotNil|Len|Contains|Empty)\w*\(",
    r"XCTAssert\w*|XCTFail|XCTUnwrap\(|#require\b",  # Swift
]))
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
DIFF_PATHS = re.compile(r'^diff --git (?:a/(.+) b/\1|("a/.+") ("b/.+"))$')


def is_test(path):
    return bool(TEST_DIR.search(path) or TEST_NAME.search(path))


def skip_pattern(path):
    return SKIP.get(LANGUAGE.get(os.path.splitext(path)[1]))


def unquote(path):
    """Git quotes a path with special characters, in C escapes: "caf\\303\\251.py" is café.py."""
    if len(path) > 1 and path[0] == path[-1] == '"':
        path = path[1:-1].encode("utf-8").decode("unicode_escape")  # escapes become bytes, kept as Latin-1
        path = path.encode("latin-1").decode("utf-8", "replace")
    return path


def path_of(header):
    """'--- a/src/x.py' gives 'src/x.py'. Git ends a name that holds a space with a tab."""
    path = unquote(header[4:].split("\t")[0])
    return path[2:] if path.startswith(("a/", "b/")) else path


def scan(lines):
    hits = []
    old = new = ""
    files = old_no = new_no = old_left = new_left = 0  # *_left: lines the hunk header still promises
    deleted = renamed = in_header = False

    def end_hunk():
        if old_left or new_left:
            raise ValueError(f"a hunk in {new or old} has fewer or more lines than its header says")

    def end_file():
        if deleted and is_test(old):
            hits.append(f"{old}: test file deleted")
        left_dir = TEST_DIR.search(old) and not TEST_DIR.search(new)
        lost_name = TEST_NAME.search(old) and not TEST_NAME.search(new)
        new_ext = is_test(old) and os.path.splitext(old)[1] != os.path.splitext(new)[1]
        if renamed and (left_dir or lost_name or new_ext):
            hits.append(f"{old}: test file renamed to {new}, which test runners may not collect")

    for line in lines:
        if line.startswith("diff --git "):
            end_hunk()
            if files:
                end_file()
            files += 1
            paths = DIFF_PATHS.match(line)
            old = new = ""
            if paths and paths[1]:
                old = new = paths[1]
            elif paths:
                old, new = unquote(paths[2])[2:], unquote(paths[3])[2:]
            deleted = renamed = False
            in_header = True
        elif line.startswith("@@"):
            numbers = HUNK.match(line)
            if not files or not numbers:
                raise ValueError(f"unexpected hunk header: {line[:60]}")
            end_hunk()
            in_header = False
            old_no, old_left = int(numbers[1]), int(numbers[2] or 1)
            new_no, new_left = int(numbers[3]), int(numbers[4] or 1)
        elif in_header:
            if line.startswith("deleted file mode"):
                deleted = True
            elif line.startswith("rename from "):
                old, renamed = unquote(line[len("rename from "):]), True
            elif line.startswith("rename to "):
                new = unquote(line[len("rename to "):])
            elif line.startswith("--- "):
                old = path_of(line)
            elif line.startswith("+++ "):
                new = path_of(line)
        elif not (old_left or new_left):
            if line[:1] in ("+", "-", " "):
                raise ValueError(f"a line outside any hunk in {new or old}: {line[:60]}")
        elif line.startswith("+"):
            text = line[1:].strip()
            skip = skip_pattern(new) if is_test(new) else None
            if skip and skip.search(text):
                hits.append(f"{new}:{new_no}: test skipped: {text[:100]}")
            if SILENCE.search(text):
                hits.append(f"{new}:{new_no}: checker silenced: {text[:100]}")
            new_no, new_left = new_no + 1, new_left - 1
        elif line.startswith("-"):
            text = line[1:].strip()
            if not deleted and is_test(old) and ASSERTION.search(text):
                hits.append(f"{old}:{old_no}: assertion removed: {text[:100]}")
            old_no, old_left = old_no + 1, old_left - 1
        elif line.startswith(" ") or not line:  # a context line; editors may strip a lone space
            old_no, old_left = old_no + 1, old_left - 1
            new_no, new_left = new_no + 1, new_left - 1
    end_hunk()
    if not files:
        raise ValueError("no 'diff --git' line, so it isn't plain git diff output")
    end_file()
    return hits


def main():
    if len(sys.argv) != 2:
        print("usage: weakened-checks.py <diff.patch>", file=sys.stderr)
        return 2
    try:
        sys.stdout.reconfigure(errors="backslashreplace")  # a console without a character can't crash it
        with open(sys.argv[1], encoding="utf-8", errors="replace", newline="") as f:
            lines = f.read().split("\n")  # split on \n only: a lone \r or a form feed stays inside its line
        hits = scan(line[:-1] if line.endswith("\r") else line for line in lines)
        print("\n".join(hits) if hits else "No weakened checks.")
    except Exception as e:  # any failure means the check didn't run: never a pass, never a finding
        print(f"weakened-checks: couldn't check {sys.argv[1]}: {e}", file=sys.stderr)
        return 2
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
