"""Tests for the arch-diagram builder, checker and export.

    python3 -m unittest discover -s <skill>/tests -p 'test_*.py'

The export test needs the draw.io CLI and is skipped without it.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / 'scripts'))
from ddio import Diagram  # noqa: E402
from export import find_drawio  # noqa: E402

CHECK = SKILL / 'scripts' / 'check_drawio.py'


def small(**kw) -> Diagram:
    """A minimal diagram that passes every check: two boxes, one labelled arrow."""
    d = Diagram('t', 480, 240, page_name='Architecture: test', **kw)
    d.title('Test', eyebrow='Architecture · test')
    d.a = d.node('a', 40, 104, 128, 56, 'Order API', sub='Java', tag='API')
    d.b = d.node('b', 312, 104, 128, 56, 'Orders DB', sub='Postgres', kind='store', tag='DB')
    return d


class Builder(unittest.TestCase):
    def test_stamps_today_by_default(self):
        self.assertIn(f'UPDATED {datetime.date.today().isoformat()}', small().xml())

    def test_fixed_date_and_no_stamp(self):
        self.assertIn('UPDATED 2026-01-31', small(updated='2026-01-31').xml())
        self.assertNotIn('UPDATED', small(updated=False).xml())

    def test_bad_date_is_refused(self):
        for bad in ('31/01/2026', '2026-02-30', '2026-13-01'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                small(updated=bad)

    def test_labels_keep_their_case(self):
        d = small()
        d.edge(d.a, d.b, 'Writes orders (SQL)')
        self.assertIn('value="Writes orders (SQL)"', d.xml())

    def test_system_fonts_only(self):
        d = small()
        d.edge(d.a, d.b, 'Writes orders (SQL)')
        xml = d.xml()
        self.assertNotIn('fontSource', xml)
        self.assertEqual(set(re.findall(r'fontFamily=([^;]+);', xml)), {'Geist', 'Geist Mono'})

    def test_owner_step_is_filled_ink(self):
        d = small()
        d.step('s1', 240, 120, 1, owner=True)
        d.step('s2', 240, 160, 2, owner=False)
        cells = {m.group(1): m.group(2) for m in re.finditer(r'id="t-(s\d)" value="\d" style="([^"]+)"', d.xml())}
        ink = d.skin.color('ink')[0]
        self.assertIn(f'fillColor={ink}', cells['s1'])
        self.assertNotIn(f'fillColor={ink}', cells['s2'])


class Checker(unittest.TestCase):
    def check(self, d) -> tuple[int, str]:
        """Run the checker on a Diagram, or on an XML string."""
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'x.drawio'
            path.write_text(d if isinstance(d, str) else d.xml(), encoding='utf-8')
            r = subprocess.run([sys.executable, str(CHECK), str(path), '--no-export'], capture_output=True, text=True)
            self.assertNotIn('Traceback', r.stderr, r.stderr)
            return r.returncode, r.stdout

    def assertFlags(self, d, level, word):
        code, out = self.check(d)
        self.assertTrue(re.search(rf'^{level} +(\[[^\]]*\] )?{word}\b', out, re.M), out)
        if level == 'FAIL':
            self.assertEqual(code, 1, out)

    def test_off_palette_colour_fails_without_crashing(self):
        d = small()
        d.shape('x', 200, 40, 40, 20, fill='#dae8fc')
        self.assertFlags(d, 'FAIL', 'palette')

    def test_step_badges_are_not_boxes(self):
        d = small()
        d.edge(d.a, d.b, 'Writes orders (SQL)')
        for i in range(8):
            d.step(f's{i}', 200 + 16 * (i % 4), 40 + 20 * (i // 4), i + 1)
        code, out = self.check(d)
        self.assertEqual(code, 0, out)
        self.assertNotIn('budget', out)

    def test_page_named_after_the_slug_fails(self):
        d = Diagram('orders', 480, 240)
        d.node('a', 40, 104, 128, 56, 'Order API')
        self.assertFlags(d, 'FAIL', 'page')

    def test_labelled_cell_without_a_font_fails(self):
        d = small()
        d.text(200, 40, 80, 16, 'note', id='note')
        xml = re.sub(r'(id="t-note" value="note" style="[^"]*?)fontFamily=[^;]*;', r'\1', d.xml())
        self.assertNotRegex(xml, r'id="t-note"[^>]*fontFamily')
        code, out = self.check(xml)
        self.assertEqual(code, 1, out)
        self.assertIn('no fontFamily', out)

    def test_vertical_text_direction_fails(self):
        d = small()
        d.text(200, 40, 80, 16, 'axis', extra={'textDirection': 'vertical-lr'})
        self.assertFlags(d, 'FAIL', 'fonts')

    def test_page_shadow_fails(self):
        d = small()
        d.edge(d.a, d.b, 'Writes orders (SQL)')
        self.assertFlags(d.xml().replace('shadow="0"', 'shadow="1"'), 'FAIL', 'flat')

    def test_free_accent_messages_count_toward_focal(self):
        d = small()
        d.edge(d.a, d.b, 'Writes orders (SQL)')
        for i, y in enumerate((60, 180, 220)):
            d.edge(None, None, f'Message {i}', src_point=(40, y), dst_point=(400, y), kind='accent')
        self.assertFlags(d, 'WARN', 'focal')

    def test_er_cardinality_ends_are_not_two_way(self):
        d = small()
        d.edge(d.a, d.b, 'has', extra={'startArrow': 'ERmandOne', 'endArrow': 'ERmany'})
        code, out = self.check(d)
        self.assertEqual(code, 0, out)
        self.assertNotIn('arrowheads at both ends', out)

    def test_every_page_is_checked(self):
        d = small()
        d.edge(d.a, d.b, 'Writes orders (SQL)')
        second = Diagram('p2', 480, 240, page_name='Page-2', updated=False).xml()
        page2 = second[second.index('<diagram'):second.index('</diagram>') + len('</diagram>')]
        both = d.xml().replace('</mxfile>', page2 + '</mxfile>')
        code, out = self.check(both)
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"FAIL \[Page-2\] page")
        self.assertRegex(out, r"FAIL \[Page-2\] date")

    def test_clean_diagram_passes(self):
        d = small()
        d.edge(d.a, d.b, 'Writes orders (SQL)')
        code, out = self.check(d)
        self.assertEqual(code, 0, out)
        self.assertNotIn('WARN', out)

    def test_every_example_passes(self):
        for path in sorted((SKILL / 'examples').glob('example-*.drawio')):
            r = subprocess.run([sys.executable, str(CHECK), str(path), '--no-export'], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f'{path.name}\n{r.stdout}')

    def test_missing_date_fails(self):
        d = small(updated=False)
        d.edge(d.a, d.b, 'Writes orders (SQL)')
        self.assertFlags(d, 'FAIL', 'date')

    def test_default_page_name_fails(self):
        d = Diagram('t', 480, 240, page_name='Page-1')
        d.node('a', 40, 104, 128, 56, 'Order API')
        self.assertFlags(d, 'FAIL', 'page')

    def test_edge_attached_at_one_end_fails(self):
        d = small()
        d.edge(d.a, None, 'Writes orders (SQL)', dst_point=(300, 132))
        self.assertFlags(d, 'FAIL', 'edges')

    def test_unlabelled_edge_warns(self):
        d = small()
        d.edge(d.a, d.b)
        self.assertFlags(d, 'WARN', 'labels')

    def test_two_way_edge_warns(self):
        d = small()
        d.edge(d.a, d.b, 'Syncs orders (SQL)', both=True)
        self.assertFlags(d, 'WARN', 'labels')

    def test_shadow_fails(self):
        d = small()
        d.node('c', 40, 176, 128, 40, 'Cache', extra={'shadow': '1'})
        self.assertFlags(d, 'FAIL', 'flat')

    def test_rotated_text_fails(self):
        d = small()
        d.text(200, 40, 80, 16, 'axis', rotation=90)
        self.assertFlags(d, 'FAIL', 'flat')

    def test_foreign_font_fails(self):
        d = small()
        d.text(200, 40, 80, 16, 'note', extra={'fontFamily': 'Arial'})
        self.assertFlags(d, 'FAIL', 'fonts')

    def test_three_accent_elements_warn(self):
        d = small()
        c = d.node('c', 176, 176, 128, 40, 'Queue', kind='focal')
        d.node('e', 312, 176, 128, 40, 'Worker', kind='focal')
        d.edge(d.a, d.b, 'Writes orders (SQL)', kind='accent')
        d.edge(c, d.b, 'Reads orders (SQL)', exit=(1, 0.5), entry=(0.25, 1), points=[(344, 196)])
        self.assertFlags(d, 'WARN', 'focal')


    def test_each_decoration_and_font_rule_fails(self):
        cases = [({'glass': '1'}, 'flat'), ({'sketch': '1'}, 'flat'), ({'flowAnimation': '1'}, 'flat'),
                 ({'gradientColor': '#bf4520'}, 'flat'), ({'horizontal': '0'}, 'fonts'),
                 ({'fontSource': 'https%3A%2F%2Ffonts.example'}, 'fonts')]
        for extra, word in cases:
            with self.subTest(extra=extra):
                d = small()
                d.text(200, 40, 80, 16, 'note', extra=extra)
                self.assertFlags(d, 'FAIL', word)

    def test_accent_rule_lines_are_not_counted(self):
        d = small()
        c = d.node('c', 176, 176, 128, 40, 'Orders', kind='focal')
        d.line(176, 196, 304, 196, color='accent@0.40', id='c-hline', layer='nodes')
        d.edge(c, d.b, 'Reads orders (SQL)', kind='accent', exit=(1, 0.5), entry=(0.25, 1), points=[(344, 196)])
        code, out = self.check(d)
        self.assertNotIn('focal', out)

    def test_a_box_whose_id_ends_in_tag_is_still_a_box(self):
        d = small()
        d.edge(d.a, d.b, 'Writes orders (SQL)')
        d.node('tag', 80, 120, 128, 56, 'Tag')
        self.assertFlags(d, 'WARN', 'overlap')

    def test_marked_legend_samples_are_not_counted(self):
        d = small()
        c = d.node('c', 176, 176, 128, 40, 'Queue', kind='focal')
        d.edge(c, d.b, 'Reads orders (SQL)', kind='accent', exit=(1, 0.5), entry=(0.25, 1), points=[(344, 196)])
        d.edge(None, None, src_point=(40, 228), dst_point=(68, 228), kind='accent', mark=True)
        code, out = self.check(d)
        self.assertNotIn('focal', out)

    def test_a_legend_slug_hides_nothing(self):
        d = Diagram('map-legend', 480, 240, page_name='Architecture: map legend')
        for i, x in enumerate((40, 176, 312)):
            d.node(f'n{i}', x, 104, 112, 56, f'Service {i}', kind='focal')
        self.assertFlags(d, 'WARN', 'focal')

    def test_example_scripts_rebuild_the_shipped_examples(self):
        with tempfile.TemporaryDirectory() as td:
            for src in sorted((SKILL / 'examples' / 'src').glob('[a-z]*.py')):
                r = subprocess.run([sys.executable, str(src), '--out', td], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, f'{src.name}: {r.stderr}')
                built = Path(r.stdout.strip())
                shipped = SKILL / 'examples' / built.name
                self.assertEqual(built.read_bytes(), shipped.read_bytes(), f'{src.name} no longer builds {shipped.name}')


class ExportGuards(unittest.TestCase):
    """These run without draw.io: a stub stands in for its CLI through $DRAWIO."""
    EXPORT = SKILL / 'scripts' / 'export.py'
    STUB = (f'#!{sys.executable}\n'
            'import json, os, sys\n'
            'from pathlib import Path\n'
            'Path(os.environ["STUB_LOG"]).write_text(json.dumps(sys.argv[1:]))\n'
            'if os.environ.get("STUB_MODE") == "fail":\n'
            '    sys.exit(1)\n'
            'Path(sys.argv[sys.argv.index("-o") + 1]).write_bytes(b"new")\n'
            'if os.environ.get("STUB_MODE") == "partial":\n'
            '    sys.exit(1)\n')

    def export(self, td, src, out, mode='ok'):
        stub = Path(td) / 'drawio-stub'
        stub.write_text(self.STUB)
        stub.chmod(0o755)
        env = dict(os.environ, DRAWIO=str(stub), STUB_LOG=str(Path(td) / 'stub.log'), STUB_MODE=mode)
        return subprocess.run([sys.executable, str(self.EXPORT), str(src), str(out)], capture_output=True, text=True, env=env)

    def source(self, td, name='x.drawio'):
        src = Path(td) / name
        src.write_text(small().xml(), encoding='utf-8')
        return src

    def test_embeds_and_keeps_the_sandbox(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'x.drawio.png'
            r = self.export(td, self.source(td), out)
            self.assertEqual(r.returncode, 0, r.stderr)
            argv = json.loads((Path(td) / 'stub.log').read_text())
            self.assertIn('-e', argv)
            self.assertNotIn('--no-sandbox', argv)
            self.assertEqual(out.read_bytes(), b'new')
            self.assertEqual(list(Path(td).glob('.export-*')), [])

    def test_failed_export_keeps_the_old_output(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'x.drawio.png'
            out.write_bytes(b'old')
            r = self.export(td, self.source(td), out, mode='fail')
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertEqual(out.read_bytes(), b'old')
            self.assertEqual(list(Path(td).glob('.export-*')), [])

    def test_partial_write_with_an_error_keeps_the_old_output(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'x.drawio.png'
            out.write_bytes(b'old')
            r = self.export(td, self.source(td), out, mode='partial')
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertEqual(out.read_bytes(), b'old')
            self.assertEqual(list(Path(td).glob('.export-*')), [])

    def test_install_paths_are_absolute(self):
        import export
        self.assertTrue(all(p.is_absolute() for p in export._KNOWN), export._KNOWN)

    def test_missing_source_keeps_the_old_output(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'x.drawio.png'
            out.write_bytes(b'old')
            r = self.export(td, Path(td) / 'typo.drawio', out)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('no such file', r.stderr)
            self.assertFalse((Path(td) / 'stub.log').exists())
            self.assertEqual(out.read_bytes(), b'old')

    def test_output_onto_the_source_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            src = self.source(td, 'x.drawio.png')
            before = src.read_bytes()
            r = self.export(td, src, src)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('overwrite the source', r.stderr)
            self.assertFalse((Path(td) / 'stub.log').exists())
            self.assertEqual(src.read_bytes(), before)

    def test_same_file_in_another_case_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            src = self.source(td, 'Flow.drawio.png')
            if not (Path(td) / 'flow.drawio.png').exists():
                self.skipTest('case-sensitive file system')
            r = self.export(td, src, Path(td) / 'flow.drawio.png')
            self.assertIn('overwrite the source', r.stderr)
            self.assertFalse((Path(td) / 'stub.log').exists())


@unittest.skipUnless(find_drawio(), 'draw.io CLI not installed')
class Export(unittest.TestCase):
    def test_drawio_png_reopens_as_the_diagram(self):
        d = small()
        d.edge(d.a, d.b, 'Writes orders (SQL)')
        exe = find_drawio()
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / 'x.drawio'
            d.save(src)
            png = Path(td) / 'x.drawio.png'
            subprocess.run([sys.executable, str(SKILL / 'scripts' / 'export.py'), str(src), str(png)], check=True,
                           capture_output=True)
            back = Path(td) / 'back.drawio'
            subprocess.run([exe, '-x', '-f', 'xml', '-o', str(back), str(png)], capture_output=True)
            self.assertEqual(src.read_text().count('<mxCell '), back.read_text().count('<mxCell '))


if __name__ == '__main__':
    unittest.main()
