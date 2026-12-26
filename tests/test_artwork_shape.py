"""Offline placement checks using a fictional raster and minimal Word XML."""
from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


CHECKER = Path(__file__).resolve().parents[1] / 'skills/create-research-figures/scripts/check_artwork.py'
SCHEMA = 'http://schemas.openxmlformats.org'
RELS = f'{SCHEMA}/officeDocument/2006/relationships'


@unittest.skipUnless(find_spec('PIL'), 'The artwork checker requires Pillow')
class ArtworkShapeTests(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.png = self.root / 'sample.png'
        Image.new('RGB', (1200, 600), 'white').save(self.png, dpi=(600, 600))

    def check(self, file, *args):
        result = subprocess.run([sys.executable, '-B', str(CHECKER), str(file), *args],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)['items'][0]

    def word(self, width, height, crop='', fill='<a:stretch><a:fillRect/></a:stretch>', transform=''):
        dims = f'cx="{round(width * 36000)}" cy="{round(height * 36000)}"'
        file = self.root / 'sample.docx'
        with ZipFile(file, 'w') as doc:
            doc.write(self.png, 'word/media/sample.png')
            doc.writestr('word/_rels/document.xml.rels', f'''
                <Relationships xmlns="{SCHEMA}/package/2006/relationships">
                  <Relationship Id="rId1" Type="{RELS}/image" Target="media/sample.png"/>
                </Relationships>''')
            doc.writestr('word/document.xml', f'''
                <w:document xmlns:w="{SCHEMA}/wordprocessingml/2006/main"
                    xmlns:wp="{SCHEMA}/drawingml/2006/wordprocessingDrawing"
                    xmlns:a="{SCHEMA}/drawingml/2006/main" xmlns:r="{RELS}"
                    xmlns:pic="{SCHEMA}/drawingml/2006/picture">
                  <w:body><w:p><w:r><w:drawing><wp:inline>
                    <wp:extent {dims}/><wp:docPr id="1" name="Test" descr="A fictional sample"/>
                    <a:graphic><a:graphicData><pic:pic>
                      <pic:blipFill><a:blip r:embed="rId1"/>{crop}{fill}</pic:blipFill>
                      <pic:spPr><a:xfrm {transform}><a:ext {dims}/></a:xfrm></pic:spPr>
                    </pic:pic></a:graphicData></a:graphic>
                  </wp:inline></w:drawing></w:r></w:p></w:body>
                </w:document>''')
        return self.check(file, '--min-ppi', '600')

    def test_wide_original_with_rounded_word_height_is_proportional(self):
        from PIL import Image
        Image.new('RGB', (3686, 826), 'white').save(self.png)
        row = self.word(156, 34.958, crop='<a:srcRect l="0" t="0%"/>')
        self.assertEqual(row['review'], [])
        self.assertAlmostEqual(row['source_aspect_ratio'], 3686 / 826, places=5)
        self.assertAlmostEqual(row['placed_aspect_ratio'], 156 / 34.958, places=5)
        self.assertAlmostEqual(row['aspect_change_pct'], 0, places=2)

    def test_distortion_is_independent_of_resolution(self):
        row = self.word(50.8, 20.32)
        self.assertEqual(row['effective_ppi'], [600, 750])
        self.assertEqual(row['aspect_change_pct'], 25)
        self.assertEqual(row['proportional_height_mm'], 25.4)
        self.assertEqual(len(row['review']), 1)
        self.assertIn('Check aspect ratio', row['review'][0])
        row = self.word(50.8, 31.75)
        self.assertEqual(row['aspect_change_pct'], -20)
        self.assertIn('Below requested resolution at placed size', row['review'])
        self.assertIn('Check aspect ratio', ' '.join(row['review']))

    def test_threshold_uses_the_original_ratio_as_baseline(self):
        for width, flagged in [(99, False), (101, False), (101.005, True), (98.995, True)]:
            with self.subTest(width=width):
                row = self.word(width, 50)
                self.assertEqual('Check aspect ratio' in ' '.join(row['review']), flagged)

    def test_exif_orientation_swaps_the_source_axes(self):
        from PIL import Image
        exif = Image.Exif()
        exif[274] = 6
        Image.new('RGB', (1200, 600), 'white').save(self.png, exif=exif)
        row = self.word(25.4, 50.8)
        self.assertTrue(row['orientation_swaps_axes'])
        self.assertEqual(row['source_aspect_ratio'], 0.5)
        self.assertEqual(row['effective_ppi'], [600, 600])
        self.assertEqual(row['review'], [])

    def test_crop_rotation_and_nonuniform_fills_require_manual_checks(self):
        for params in [dict(crop='<a:srcRect l="50000"/>'), dict(transform='rot="5400000"'),
                       dict(fill='<a:stretch><a:fillRect r="25000"/></a:stretch>'),
                       dict(fill='<a:tile/>')]:
            with self.subTest(params=params):
                row = self.word(25.4, 25.4, **params)
                self.assertNotIn('aspect_change_pct', row)
                self.assertNotIn('effective_ppi', row)
                self.assertIn('manually', ' '.join(row['review']))
                self.assertNotIn('Check aspect ratio', ' '.join(row['review']))

    def test_zero_word_height_is_not_a_width_only_request(self):
        row = self.word(50.8, 0)
        self.assertNotIn('effective_ppi', row)
        self.assertTrue(row['review'])
        standalone = self.check(self.png, '--width-mm', '50.8')
        self.assertEqual(standalone['placed_mm'], [50.8, 25.4])
        self.assertNotIn('aspect_change_pct', standalone)


if __name__ == '__main__':
    unittest.main()
