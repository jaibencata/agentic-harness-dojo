#!/usr/bin/env python3
"""Tests for new_deck.py and the parts of shoot.py that need no browser.

  python3 <skill>/tools/test_tools.py

Python 3.8 or later, standard library only; no Chrome and no network. The engine and the checks that need a
browser are tested by the gallery: shoot.py <skill> --page patterns/index.html --check.
"""
import copy
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import shoot  # noqa: E402

PASSED = {'forward': True, 'back': True, 'grid': True, 'presenter': True, 'keys': {'help': True, 'remote': True},
          'errors': []}


def failed(*names, errors=()):
    """A self-test result with these items failed: 'forward', 'back', 'grid', 'presenter', or a key such as 'remote'.
    As in the engine, a failed presenter leaves remote untested, so remote is left out."""
    st = {**PASSED, 'keys': dict(PASSED['keys']), 'errors': list(errors)}
    for n in names:
        if n in st['keys']:
            st['keys'][n] = False
        else:
            st[n] = False
    if not st['presenter']:
        del st['keys']['remote']
    return st


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)


class NewDeck(Tmp):
    def new_deck(self, deck):
        return subprocess.run([sys.executable, str(TOOLS / 'new_deck.py'), str(deck)], capture_output=True, text=True)

    def test_refuses_a_folder_with_a_file_it_would_copy_and_changes_nothing(self):
        deck = self.tmp / 'talk'
        deck.mkdir()
        (deck / 'facts.json').write_text('my facts')
        r = self.new_deck(deck)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('facts.json', r.stderr)
        self.assertEqual((deck / 'facts.json').read_text(), 'my facts')
        self.assertEqual([p.name for p in deck.iterdir()], ['facts.json'])

    def test_refuses_a_folder_with_an_engine_before_copying_anything(self):
        deck = self.tmp / 'talk'
        (deck / 'engine').mkdir(parents=True)
        r = self.new_deck(deck)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('engine', r.stderr)
        self.assertEqual([p.name for p in deck.iterdir()], ['engine'])

    def test_printed_command_keeps_a_path_with_a_space_as_one_argument(self):
        deck = self.tmp / 'Q3 review'
        r = self.new_deck(deck)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((deck / 'index.html').exists())
        line = next(x for x in r.stdout.splitlines() if 'shoot.py' in x and '--check' in x)
        self.assertEqual(shlex.split(line, comments=True), ['python3', str(TOOLS / 'shoot.py'), str(deck.resolve()), '--check'])


class LeftoverTodos(Tmp):
    def test_finds_todo_in_the_decks_own_files_too(self):
        (self.tmp / 'index.html').write_text('<!-- replace every TODO -->\n<h1>Done</h1>\n')
        (self.tmp / 'facts.json').write_text('{\n  "facts": [{"id": "TODO-example"}]\n}\n')
        (self.tmp / 'deck.css').write_text('.a { color: red; }\n')
        (self.tmp / 'deck.js').write_text('// fine\n// TODO: timing on slide 4\n')
        self.assertEqual(shoot.leftover_todos(self.tmp, 'index.html'),
                         ['facts.json still has TODO on lines 2', 'deck.js still has TODO on lines 2'])

    def test_skips_comments_in_the_page_only_and_missing_files(self):
        (self.tmp / 'index.html').write_text('<!--\nTODO in a comment\n-->\n<p>TODO: a line</p>\n')
        self.assertEqual(shoot.leftover_todos(self.tmp, 'index.html'), ['index.html still has TODO on lines 4'])

    def test_a_file_that_is_not_utf8_is_still_read(self):
        (self.tmp / 'deck.css').write_bytes(b'/* \xa9 2026, a Latin-1 byte */\n/* TODO: colours */\n')
        self.assertEqual(shoot.leftover_todos(self.tmp, 'index.html'), ['deck.css still has TODO on lines 2'])


class Background(unittest.TestCase):
    def run_check(self, bg_ready, dom):
        problems, warnings = [], []
        shoot.check({'slides': [], 'bg': 'polyhedra', 'bgReady': bg_ready}, dom, problems, warnings)
        return problems, warnings

    def test_no_webgl_is_a_warning_that_names_it(self):
        problems, warnings = self.run_check('no-webgl', '<html data-bg="dots" data-bg-ready="no-webgl">')
        self.assertEqual(problems, [])
        self.assertEqual(len(warnings), 1)
        self.assertIn('no WebGL', warnings[0])

    def test_a_blank_polyhedra_background_is_still_a_problem(self):
        problems, warnings = self.run_check('', '<html data-bg="polyhedra">')
        self.assertEqual(len(problems), 1)
        self.assertIn('drew nothing', problems[0])


class ControlsSelftest(unittest.TestCase):
    def run_selftest(self, *results):
        runs = copy.deepcopy(list(results))  # the function updates the result it returns
        warnings = []
        st = shoot.controls_selftest(lambda: runs.pop(0), warnings)
        return st, warnings, len(results) - len(runs)

    def test_a_pass_runs_once(self):
        st, warnings, calls = self.run_selftest(PASSED, failed('remote'))
        self.assertEqual((shoot.controls_failed(st), warnings, calls), ([], [], 1))

    def test_a_failure_only_the_first_run_had_is_a_warning(self):
        st, warnings, calls = self.run_selftest(failed('remote'), PASSED)
        self.assertEqual((shoot.controls_failed(st), calls), ([], 2))
        self.assertEqual(len(warnings), 1)
        self.assertIn('remote failed on the first run and passed on the second', warnings[0])

    def test_a_failure_in_both_runs_stays_a_failure(self):
        st, warnings, calls = self.run_selftest(failed('remote'), failed('remote', 'grid'))
        self.assertEqual((shoot.controls_failed(st), warnings, calls), (['the grid', 'remote'], [], 2))

    def test_a_first_run_that_wrote_nothing_is_retried(self):
        st, warnings, calls = self.run_selftest(None, PASSED)
        self.assertEqual((shoot.controls_failed(st), calls), ([], 2))
        self.assertEqual(len(warnings), 1)
        self.assertIn('the first run wrote nothing', warnings[0])
        st, warnings, calls = self.run_selftest(None, failed('presenter'))
        self.assertEqual(shoot.controls_failed(st), ['the presenter window'])
        self.assertEqual(len(warnings), 1)
        self.assertIn('the first run wrote nothing', warnings[0])
        self.assertNotIn('passed on the second', ' '.join(warnings))
        st, warnings, calls = self.run_selftest(None, None)
        self.assertEqual((st, warnings, calls), (None, [], 2))

    def test_an_item_the_second_run_never_reached_is_not_called_passed(self):
        st, warnings, calls = self.run_selftest(failed('remote'), failed('presenter'))
        self.assertEqual(shoot.controls_failed(st), ['the presenter window'])
        self.assertEqual(len(warnings), 1)
        self.assertIn("remote failed on the first run, and the second run didn't get that far", warnings[0])

    def test_a_failure_that_does_not_wait_on_the_clock_is_never_retried(self):
        for first in (failed('grid'), failed('back'), failed('remote', 'grid')):
            st, warnings, calls = self.run_selftest(first, PASSED)
            self.assertEqual((shoot.controls_failed(st), warnings, calls), (shoot.controls_failed(first), [], 1))

    def test_both_runs_page_errors_stay(self):
        st, warnings, calls = self.run_selftest(failed('remote', errors=['E1']), failed(errors=['E2']))
        self.assertEqual((st['errors'], calls), (['E1', 'E2'], 2))

    def test_the_first_runs_failure_is_warned_even_when_the_second_fails_something_else(self):
        st, warnings, calls = self.run_selftest(failed('presenter'), failed('remote'))
        self.assertEqual(shoot.controls_failed(st), ['remote'])
        self.assertEqual(len(warnings), 1)
        self.assertIn('the presenter window failed on the first run and passed on the second', warnings[0])


class ChromeFiles(Tmp):
    def test_an_old_still_never_stands_in_for_one_chrome_did_not_write(self):
        still = self.tmp / 'slide-1.0.png'
        still.write_bytes(b'from an earlier run')
        real = subprocess.run
        subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 0, '', '')  # a Chrome that writes nothing
        try:
            shoot.chrome('chrome', self.tmp, 'http://127.0.0.1/', (1920, 1080), shot=str(still))
        finally:
            subprocess.run = real
        self.assertFalse(still.exists())

    def test_a_long_deck_gets_a_sheet_chrome_can_draw(self):
        sizes = []
        real = shoot.chrome
        shoot.chrome = lambda exe, profiles, url, size, **k: sizes.append(size)  # writes nothing
        try:
            sheet = shoot.contact_sheet('chrome', self.tmp, self.tmp, [(f'slide-{i}.png', str(i)) for i in range(230)])
        finally:
            shoot.chrome = real
        self.assertIsNone(sheet)  # Chrome wrote nothing, so there is no sheet to point to
        self.assertLessEqual(sizes[0][1], 15000)


if __name__ == '__main__':
    unittest.main()
