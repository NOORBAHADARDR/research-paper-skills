"""Offline figure checks using fictional education data."""
from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/create-research-figures/scripts'
GRID = 'row,column,status,study_ids\n'
ESTIMATES = 'label,estimate,lower,upper\n'
MAP = ['--expected-row', 'Tutorials', '--expected-row', 'Mentoring',
       '--expected-column', 'Attendance', '--expected-column', 'Marks']
PLOT = ['--axis', 'Difference in marks', '--interval', '95% CI',
        '--ticks', '-2', '0', '2', '4', '6', '--null', '0']


class FigureCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def run_script(self, script, *args, status=0):
        result = subprocess.run([sys.executable, '-B', str(SCRIPTS / script), *args],
                                cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, status, result.stderr or result.stdout)
        return result


class FigureTests(FigureCLI):
    def draw(self, data, *options, status=0):
        (self.root / 'data.csv').write_text(data, encoding='utf-8')
        if data.startswith(GRID):
            script, defaults = 'evidence_map.py', []
        else:
            script, defaults = 'interval_plot.py', PLOT
        dest = self.root / 'figure.svg'
        prior = dest.read_bytes() if dest.exists() else None
        result = self.run_script(script, 'data.csv', dest, *defaults, *options, status=status)
        if status:
            self.assertEqual(dest.read_bytes() if dest.exists() else None, prior)
            return result.stderr
        return dest.read_text(encoding='utf-8')

    def test_plot_checks_names_without_changing_the_artwork(self):
        data = ESTIMATES + '"Tutorials, year 1",1,0,2\nMentoring,2,1,4\n'
        original = self.draw(data)
        checked = self.draw(data, '--expected-label', 'Mentoring', '--expected-label', 'Tutorials, year 1')
        self.assertEqual(checked, original)
        self.assertEqual(checked.count('id="estimate-'), 2)
        self.assertIn('95% CI 1 to 4', checked)
        error = self.draw(data, '--expected-label', 'Seminars', '--expected-label', 'Mentoring', status=2)
        self.assertIn('Seminars', error)
        self.assertIn('Tutorials, year 1', error)

    def test_partial_intervals_identify_the_affected_record(self):
        for row, field in [('2,,4', 'lower'), ('2,1', 'upper'), ('2,1,NaN', 'upper')]:
            with self.subTest(row=row):
                error = self.draw(ESTIMATES + 'Tutorials,1,0,2\nMentoring,' + row, status=2)
                self.assertIn('Row 3 (Mentoring)', error)
                self.assertIn(field, error)

    def test_grid_missing_an_entire_row_or_column(self):
        first = 'Tutorials,Attendance,included,S1|S2\n'
        second = 'Tutorials,Marks,unreported,\n'
        third = 'Mentoring,Attendance,pending,\n'
        data = GRID + first + second + third + 'Mentoring,Marks,none,\n'
        self.assertEqual(self.draw(data), self.draw(data, *MAP))
        self.assertIn('Mentoring', self.draw(GRID + first + second, *MAP, status=2))
        self.assertIn('Marks', self.draw(GRID + first + third, *MAP, status=2))
        self.assertIn('entire grid', self.draw(GRID + first + second + third, *MAP, status=2))
        self.assertIn('Mentoring', self.draw(data, '--expected-row', 'Tutorials', status=2))

    def test_duplicate_or_empty_expectations_fail(self):
        data = GRID + 'Tutorials,Marks,included,S1\n'
        self.assertIn('distinct', self.draw(data, '--expected-row', 'Tutorials',
                                            '--expected-row', 'Tutorials', status=2))
        self.assertIn('nonempty', self.draw(data, '--expected-column', ' ', status=2))

    def test_bad_quotes_cannot_absorb_the_next_record(self):
        for data in [GRID + 'Tutorials,Marks,included,"S1\nMentoring,Marks,included,S2\n',
                     GRID + 'Tutorials,Marks,included,"S1\nMentoring,Marks,included,S2"\n',
                     ESTIMATES + '"Tutorials,1,0,2\nMentoring",2,1,4\n',
                     ESTIMATES + 'Tutorials,1,0,"2\n']:
            with self.subTest(data=data):
                self.assertIn('CSV', self.draw(data, status=2))


@unittest.skipUnless(find_spec('PIL'), 'The figure-set checker requires Pillow')
class PanelTests(FigureCLI):
    def inventory(self, ids, *options, status=0, **fields):
        (self.root / 'marks.csv').write_text(ESTIMATES + 'Tutorials,1,0,2\n', encoding='utf-8')
        panels = []
        for key in ids:
            name = key + '.svg'
            (self.root / name).write_text(f'<svg><text>{key}</text></svg>', encoding='utf-8')
            panels.append(dict(id=key, file=name, sources=['marks.csv']))
        (self.root / 'panels.json').write_text(json.dumps(dict(panels=panels, **fields)), encoding='utf-8')
        result = self.run_script('check_figure_set.py', 'panels.json', *options, status=status)
        return json.loads(result.stdout) if status != 2 else result.stderr

    def test_scoped_checks_and_shared_omission(self):
        scoped = ['1A', '1C']
        self.assertFalse(self.inventory(scoped, caption_ids=scoped)['issues'])
        report = self.inventory(scoped, caption_ids=scoped, expected_ids=['1A', '1B', '1C'], status=1)
        self.assertEqual([(i['action'], i['location']) for i in report['issues']], [('correct', '1B')])
        report = self.inventory(scoped, expected_ids=['1A'], status=1)
        self.assertEqual(report['issues'][0]['location'], '1C')

    def test_reordered_panels_need_review_only(self):
        ids = ['1A', '1B']
        self.inventory(ids, '--save', 'first.json', expected_ids=ids)
        report = self.inventory(ids[::-1], '--compare', 'first.json', expected_ids=ids,
                                caption_ids=ids, status=1)
        self.assertEqual(len(report['issues']), 3)
        for issue in report['issues']:
            self.assertEqual(issue['action'], 'review')
            self.assertIn('order', issue['finding'])
        report = self.inventory(ids, '--compare', 'first.json', status=1)
        self.assertEqual(report['issues'][0]['action'], 'incomplete')

    def test_expected_panel_ids_must_be_distinct(self):
        self.assertIn('expected_ids', self.inventory(['1A'], expected_ids=['1A', '1A'], status=2))


if __name__ == '__main__':
    unittest.main()
