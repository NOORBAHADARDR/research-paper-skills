"""Offline checks using minimal WordprocessingML fixtures. No live Word or EndNote."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.sax.saxutils import escape
from zipfile import ZipFile

SCRIPT = Path(__file__).resolve().parents[1]/'skills/write-research-paper/scripts/check_word_refs.py'
SPEC = importlib.util.spec_from_file_location('word_refs', SCRIPT)
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)
NS = f'xmlns:w="{checker.W[1:-1]}" xmlns:r="{checker.RID[1:].split("}")[0]}"'
SMITH = 'Smith, A. (2021). Fictional source.'
JONES = 'Jones, B. (2020). Fictional source.'


def run(text):
    return '<w:r><w:t>'+escape(text)+'</w:t></w:r>'


def para(text):
    return '<w:p>'+run(text)+'</w:p>'


def bib(*entries):
    return para('References')+''.join(map(para, entries))


class WordReferenceTests(unittest.TestCase):
    def screen(self, xml, extra=None, cli=False):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'synthetic.docx'
            with ZipFile(path, 'w') as archive:
                archive.writestr('word/document.xml',f'<w:document {NS}><w:body>{xml}</w:body></w:document>')
                for name, data in (extra or {}).items():
                    archive.writestr('word/'+name, data)
            before = sha256(path.read_bytes()).digest()
            if cli:
                result = json.loads(subprocess.check_output([sys.executable, '-B', str(SCRIPT), str(path)]))
            else:
                result = checker.check(path)
            self.assertEqual(before,sha256(path.read_bytes()).digest())
            return result

    def test_cli_missing_bibliography(self):
        r = self.screen(para('See (Smith, 2021).'), cli=True)
        self.assertEqual(r['reference_paragraphs'],0)
        self.assertTrue(any('bibliography' in n['issue'] for n in r['review']))

    def test_grouped_and_repeated_uses(self):
        r = self.screen(para('(Smith, 2021, 2022; Jones, 2020). Again Smith (2021).') +
                        bib(SMITH, JONES, SMITH.replace('2021','2022')))
        uses = r['occurrences']
        self.assertEqual([u['key'] for u in uses],['smith 2021','smith 2022','jones 2020','smith 2021'])
        self.assertEqual(len({u['id'] for u in uses}),4)
        self.assertEqual(len({u['group'] for u in uses}),2)
        self.assertEqual(uses[0]['marker'],'(Smith, 2021, 2022; Jones, 2020)')
        self.assertEqual(r['review'],[])

    def test_both_sides_checked(self):
        r = self.screen(para('Smith (2021).') + bib(JONES))
        self.assertEqual({n['key'] for n in r['review']},{'smith 2021','jones 2020'})

    def test_numeric_gaps_multiple_formats(self):
        r = self.screen(para('Work [3–5, 7] and [3].') + bib('[3] Three','5. Five','7) Seven','(9) Nine'))
        self.assertEqual([u['key'] for u in r['occurrences']],['3','4','5','7','3'])
        self.assertEqual([n['key'] for n in r['review']],['4','9'])
        self.assertEqual([n['number'] for n in r['references']],[3,5,7,9])

    def test_split_range(self):
        r = self.screen(para('See [3]–[5].') + bib('3. Three','4. Four','5. Five'))
        self.assertEqual([u['key'] for u in r['occurrences']],['3','4','5'])
        self.assertEqual({u['marker'] for u in r['occurrences']},{'[3]–[5]'})
        self.assertFalse(r['review'])

    def test_no_guessing_at_bad_ranges(self):
        r = self.screen(para('See [9–3], [1–9000] and [3–4–5].'))
        self.assertFalse(r['occurrences'])
        self.assertEqual(len(r['review']),3)

    def test_ambiguous_reference_number(self):
        r = self.screen(para('See [2].') + bib('[2] Earlier','[2] Later'))
        self.assertEqual(r['review'][0]['paragraphs'],[3,4])

    def test_numbers_that_are_not_citations(self):
        r = self.screen(para('95% CI [2, 5]. Range [1–10]. Years [2020–2024]. Probability [0,1].'))
        self.assertFalse(r['occurrences'])

    def test_automatic_numbering_remains_unresolved(self):
        r = self.screen(para('See [2].') + bib() +
                        '<w:p><w:pPr><w:numPr/></w:pPr>'+run(SMITH)+'</w:p>')
        self.assertTrue(any('automatic' in s for s in r['limitations']))
        self.assertIsNone(r['references'][0]['number'])

    def test_footnotes_endnotes_and_deleted_anchor(self):
        extra = {}
        for note in ('footnote','endnote'):
            extra[note+'s.xml']=(f'<w:{note}s {NS}><w:{note} w:id="1">'+para('See Jones (2020).')+
                f'</w:{note}><w:{note} w:id="2">'+para('See Lost (1990).')+f'</w:{note}></w:{note}s>')
        r = self.screen('<w:p>'+run('Smith (2021).')+
                        '<w:r><w:footnoteReference w:id="1"/><w:endnoteReference w:id="1"/></w:r>'
                        '<w:del><w:r><w:footnoteReference w:id="2"/></w:r></w:del></w:p>'+
                        bib(SMITH,JONES),extra)
        self.assertEqual(r['review'],[])
        self.assertEqual([u['location'] for u in r['occurrences']],
                         ['body:p1','footnote:1:p1','endnote:1:p1'])

    def test_missing_note_is_reported(self):
        r = self.screen('<w:p><w:r><w:endnoteReference w:id="4"/></w:r></w:p>')
        self.assertTrue(any('endnotes' in s for s in r['limitations']))

    def test_proposed_reading_and_source_preserved(self):
        body = ('<w:p><w:del>'+run('(Deleted, 2022).')+'</w:del><w:ins>'+run('Smith (2021). ')+
                '</w:ins><w:moveFrom>'+run('Jones (2020). ')+'</w:moveFrom><w:moveTo>'+
                run('Jones (2020).')+'</w:moveTo></w:p>')
        deleted_row = ('<w:tbl><w:tr><w:trPr><w:del/></w:trPr><w:tc>'+para('Gone (2020).')+
                       '</w:tc></w:tr></w:tbl>')
        r = self.screen(body+deleted_row+bib(SMITH,JONES))
        self.assertEqual([u['key'] for u in r['occurrences']],['smith 2021','jones 2020'])
        self.assertTrue(any('Tracked' in s for s in r['limitations']))

    def test_temporary_endnote_records_keep_local_library_ids_separate(self):
        r=self.screen(para('See {Fox, 2021 #31;West, 2020 #24}. Again {#31}.'))
        self.assertEqual([u['key'] for u in r['occurrences']],['31','24','31'])
        self.assertEqual(r['temporary_endnote_records'],2)
        self.assertEqual(r['numeric_candidates']['cited_keys'],0)
        self.assertEqual(len(r['review']),2)

    def test_endnote_cache_and_broken_field(self):
        r = self.screen(
            '<w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/>'
            '<w:instrText> ADDIN EN.</w:instrText><w:instrText>CITE PRIVATE</w:instrText>'
            '<w:fldChar w:fldCharType="separate"/></w:r>'+run('(Smith, 2021)')+
            '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'
            '<w:p><w:r><w:fldChar w:fldCharType="begin"/>'
            '<w:instrText>ADDIN ZOTERO_ITEM PRIVATE</w:instrText></w:r></w:p>'+bib(SMITH))
        self.assertEqual([f['cached'] for f in r['fields']],[True,False])
        self.assertEqual(r['fields'][0]['kind'],'EndNote citation')
        self.assertTrue(r['fields'][0]['dirty'])
        self.assertNotIn('PRIVATE',json.dumps(r))
        self.assertTrue(any('Unclosed' in n['issue'] for n in r['review']))
        self.assertEqual(len(r['occurrences']),1)

    def test_link_conflict_and_duplicate_doi(self):
        link = '<w:hyperlink r:id="rId1">'+run('10.1234/example')+'</w:hyperlink>'
        rels = '<Relationships><Relationship Id="rId1" Type="urn/rel/hyperlink" Target="https://doi.org/10.1234/other"/></Relationships>'
        r = self.screen(bib('First 10.1234/example.')+'<w:p>'+link+'</w:p>',
                        {'_rels/document.xml.rels':rels})
        self.assertEqual(r['references'][1]['visible_dois'],['10.1234/example'])
        self.assertEqual(r['references'][1]['linked_dois'],['10.1234/other'])
        self.assertEqual({n['issue'] for n in r['review']},
                         {'DOI text and hyperlink differ','DOI in multiple reference entries'})

    def test_matching_doi_text_does_not_verify_target(self):
        link = '<w:hyperlink r:id="rId1">'+run('10.1234/example')+'</w:hyperlink>'
        rels = '<Relationships><Relationship Id="rId1" Type="urn/rel/hyperlink" Target="https://doi.org/10.1234/example"/></Relationships>'
        r = self.screen(para('Smith (2021).')+bib()+'<w:p>'+run(SMITH+' ')+link+'</w:p>',
                        {'_rels/document.xml.rels':rels})
        self.assertFalse(r['review'])
        self.assertTrue(any('DOIs' in s for s in r['limitations']))

    def test_figures_tables_and_panel_labels(self):
        r = self.screen(para('Figures 1–2, Table 1. See Figure 1C.')+
                        para('Figure 1. Panels A and B.')+para('Figure 2. More results.'))
        self.assertEqual(set(r['callouts']),{'Figure 1','Figure 2','Table 1'})
        self.assertEqual({n['issue'] for n in r['review']},
                         {'Panel absent from explicit caption list','No matching caption found'})


if __name__=='__main__':
    unittest.main()
