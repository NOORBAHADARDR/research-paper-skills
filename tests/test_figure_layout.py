"""Check physical proportions and data geometry under automatic and fixed sizing."""
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/create-research-figures/scripts'
FONT = ['--font', 'Arial, Helvetica, sans-serif']
AXIS = ['--axis','Adjusted risk ratio for late submission','--interval','95% CI',
        '--ticks','0.5','0.7','1','1.4','2','--null','1','--measure','ratio','--log']
DEMO = (ROOT/'examples/workshop.csv').read_text(encoding='utf-8')


class LayoutTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.src, self.out = self.dir/'data.csv', self.dir/'plot.svg'

    def run_plot(self, data=DEMO, *args, fail=False):
        is_map = data.startswith('row,')
        script = 'evidence_map.py' if is_map else 'interval_plot.py'
        self.src.write_text(data, encoding='utf-8')
        original = self.src.read_bytes()
        before = self.out.read_bytes() if self.out.is_file() else None
        cmd = [sys.executable,'-B',str(SCRIPTS/script),str(self.src),str(self.out)]
        result = subprocess.run(cmd+([] if is_map else AXIS+FONT)+list(args), text=True, capture_output=True)
        self.assertEqual(self.src.read_bytes(), original)
        self.assertEqual(result.returncode, 2 if fail else 0, result.stderr)
        self.warning = result.stderr
        if fail:
            self.assertEqual(self.out.read_bytes() if self.out.is_file() else None, before)
            return
        svg = ET.parse(self.out).getroot()
        self.width, self.height = (float(svg.get(k).removesuffix('mm')) for k in ('width','height'))
        _, _, w, h = map(float,svg.get('viewBox').split())
        self.assertAlmostEqual(w/h, self.width/self.height, places=5)
        return svg

    def test_published_demo_is_compact_and_reproducible(self):
        svg = self.run_plot()
        self.assertEqual(self.out.read_bytes(), (ROOT/'examples/workshop.svg').read_bytes())
        self.assertEqual(self.width,85)
        self.assertTrue(1.6 < self.width/self.height < 2.3)
        self.assertTrue(all(float(t.get('font-size'))>=9 for t in svg.findall('.//{*}text')))
        self.assertTrue(any('(log scale)' in ''.join(t.itertext()) for t in svg.findall('.//{*}text')))

    def test_estimate_limits_and_reference_follow_scale_at_every_width(self):
        for mm, pt in [(57,7),(85,10),(89,9),(121,10),(156,10),(183,7)]:
            with self.subTest(width=mm):
                svg=self.run_plot(DEMO,'--width-mm',str(mm),'--font-pt',str(pt))
                self.assertEqual(self.width,mm)
                axis=svg.find('.//{*}g[@id="axis"]/{*}line')
                left,right=map(float,(axis.get('x1'),axis.get('x2')))
                dot=svg.find('.//{*}circle')
                ref,interval=svg.findall('.//{*}line')[:2]
                for raw,value in [(dot.get('cx'),.86),(ref.get('x1'),1),
                                  (interval.get('x1'),.61),(interval.get('x2'),1.21)]:
                    self.assertAlmostEqual((float(raw)-left)/(right-left), math.log(value/.5)/math.log(4),places=5)
                self.assertIn('0.86 (95% CI 0.61 to 1.21)', ' '.join(svg.itertext()))

    def test_automatic_width_adapts_and_retains_every_series(self):
        for n,w in [(1,85),(2,100),(3,121),(6,156),(16,156)]:
            data='label,estimate,lower,upper\n'+''.join(f'Site {i},0.86,0.61,1.21\n' for i in range(n))
            svg=self.run_plot(data)
            self.assertEqual(self.width,w)
            self.assertEqual(len(svg.findall('.//{*}circle')),n)
            if n==16:
                self.assertIn('Tall figure',self.warning)

    def test_crowded_ticks_trigger_recomposition_unless_width_is_fixed(self):
        ticks=['--ticks','0.5','0.55','1','1.4','2']
        self.run_plot(DEMO,*ticks)
        self.assertGreater(self.width,85)
        self.run_plot(DEMO,*ticks,'--width-mm','85',fail=True)
        self.assertIn('tick density',self.warning)

    def test_map_preserves_study_counts_and_pending_cells(self):
        data=('row,column,status,study_ids\nTutorials,Attendance,included,A|B\n'
              'Tutorials,Marks,pending,\nMentoring,Attendance,unreported,\nMentoring,Marks,none,\n')
        for options in [[],['--width-mm','121']]:
            svg=self.run_plot(data,*options)
            self.assertEqual(self.width,121 if options else 85)
            values = [g.find('{*}text').text for g in svg.findall('.//{*}g') if g.get('id','').startswith('cell-')]
            self.assertEqual(values,['2','?','NR','0'])
            if not options:
                self.assertLess(self.width/self.height,2.2)
                for rect in svg.findall('.//{*}g/{*}rect'):
                    self.assertLess(float(rect.get('width'))/float(rect.get('height')),2.6)

    def test_wide_heading_expands_only_an_unconstrained_map(self):
        data=('row,column,status,study_ids\nA,Self-assessments,included,T1\nA,Other,pending,\n')
        self.run_plot(data)
        self.assertGreater(self.width,85)
        self.run_plot(data,'--width-mm','85', fail=True)
        self.assertIn('too wide',self.warning)

    def test_export_preserves_shape_and_rejects_nonuniform_scaling(self):
        if not shutil.which('node') or subprocess.run(
                ['node','-e',"require('sharp')"],cwd=SCRIPTS,capture_output=True).returncode:
            self.skipTest('Install Node and sharp to run the export check.')
        self.run_plot()
        out = self.dir/'demo.png'
        cmd = ['node',str(SCRIPTS/'export_svg.cjs'),str(self.out),str(out),'85','600']
        subprocess.run(cmd,capture_output=True,check=True)
        saved = out.read_bytes()
        w,h = struct.unpack('>II',saved[16:24])
        self.assertEqual(w,math.ceil(85*600/25.4))
        self.assertLess(abs(h-w*self.height/self.width),1.1)
        self.out.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="50mm" '
                            'viewBox="0 0 100 100" preserveAspectRatio="none">'
                            '<circle cx="50" cy="50" r="30"/></svg>', encoding='utf-8')
        failed=subprocess.run(cmd,capture_output=True,text=True)
        self.assertNotEqual(failed.returncode,0)
        self.assertIn('aspect ratio',failed.stderr)
        self.assertEqual(out.read_bytes(),saved)


if __name__=='__main__':
    unittest.main()
