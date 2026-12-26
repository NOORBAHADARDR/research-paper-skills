"""Offline tests for the audit record. Evidence judgements are supplied by the reviewer."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / 'skills/write-research-paper'
sys.path.insert(0, str(SKILL/'scripts'))
import audit_ledger as ledger

EXAMPLE = SKILL/'assets/citation-audit-example.json'


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.a = json.loads(EXAMPLE.read_text(encoding='utf-8'))
        self.u = self.a['units']
        self.first, self.second = self.u[0]['claims']
        self.checked, self.unread = self.first['checks']

    def run_check(self):
        return ledger.reconcile(self.a)

    def test_separate_denominators_for_expanded_citations(self):
        r = self.run_check()
        self.assertEqual((r['sentences'],r['objects'],r['exempt']), (4,1,1))
        self.assertEqual((r['citation_groups'],r['citation_uses'],r['evidence_checks']), (2,3,6))
        self.assertEqual((r['identified_works'],r['bibliography_entries']),(2,2))
        self.assertEqual(r['claims_requiring_evidence'],sum(r['inspection'].values()))
        self.assertEqual(r['inspection'],{'complete':2,'partial':2,'none':1})
        self.assertEqual(r['evidence_basis_by_claim'],{'full text':1,'limited':2,'unchecked':1,'internal only':1})
        self.assertEqual(r['decisions'],{'supported':2,'contradicted':1,'unresolved':2})
        self.assertEqual(r['missing_citations'],['D'])
        self.assertEqual(r['inspection_by_claim']['A'],'partial')
        self.assertEqual(r['inspection_by_claim']['F'],'complete')

    def test_renumbering_does_not_close_a_finding(self):
        self.a['history'][0]['now']='7'
        self.assertEqual(self.run_check()['open_prior_findings'],['F1'])
        self.a['history'][0]['status']='renumbered'
        with self.assertRaises(ValueError):
            self.run_check()

    def test_paywall_or_metadata_cannot_imply_negative_evidence(self):
        self.unread['access']='inaccessible'
        self.unread['support']='unsupported'
        with self.assertRaises(ValueError):
            self.run_check()
        self.unread.update(access='abstract',inspection='complete',locator='Abstract')
        with self.assertRaises(ValueError):
            self.run_check()
        self.unread.update(inspection='partial')
        self.assertEqual(self.run_check()['inspection_by_claim']['A'],'partial')

    def test_missing_supplement_limits_an_available_paper(self):
        check=self.u[1]['claims'][0]['checks'][0]
        check.update(access='full text',inspection='partial')
        self.assertEqual(self.run_check()['inspection_by_claim']['C'],'partial')
        del check['locator']
        with self.assertRaises(ValueError):
            self.run_check()

    def test_mixed_support_not_silently_promoted(self):
        self.unread.update(access='full text',inspection='complete',support='contradicted',
                           locator='Table 4',evidence='Opposite result on the same endpoint.')
        with self.assertRaises(ValueError):
            self.run_check()
        self.first['decision']='mixed'
        self.assertEqual(self.run_check()['decisions']['mixed'],1)

    def test_correction_changes_outcome_without_losing_original(self):
        self.a['references'][1]['notices']='Correction reduced the sample from 300 to 250.'
        self.unread.update(access='full text',inspection='complete',support='contradicted',
                           locator='Notice, paragraph 1',evidence='Correct count is 250.')
        self.first.update(decision='mixed',finding='Original and corrected values differ.')
        html=ledger.render(self.a,self.run_check())
        self.assertIn('300 to 250',html)
        self.assertIn('Notice, paragraph 1',html)

    def test_none_inspected_requires_unresolved(self):
        self.u[2]['claims'][0]['decision']='supported'
        with self.assertRaises(ValueError):
            self.run_check()

    def test_uncited_replacement_does_not_erase_missing_marker(self):
        claim=self.u[2]['claims'][0]
        claim['checks']=[dict(type='external',uncited=True,source='Proposed source',inspection='complete',
                              support='direct',access='full text',evidence='Costs halved.',locator='Table 1')]
        self.assertEqual(self.run_check()['missing_citations'],['D'])
        claim['exception']='Journal prohibits citations in this section.'
        self.assertEqual(self.run_check()['missing_citations'],[])

    def test_unmatched_marker_and_unresolved_work(self):
        self.unread['ref']='?'
        self.second['checks'][1]['ref']='?'
        self.a['references'][1]['identity']='unresolved'
        r=self.run_check()
        self.assertEqual(r['unmatched_occurrences'],['C5'])
        self.assertEqual(r['entries_without_matched_use_in_scope'],['5'])
        self.assertEqual(r['identified_works'],1)
        self.assertEqual(r['missing_citations'],['D'])

    def test_partial_inventory_requires_gap_and_resume(self):
        self.a.update(inventory='partial',gaps=[])
        with self.assertRaises(ValueError):
            self.run_check()
        self.a.update(gaps=['Missing supplement'],resume='')
        with self.assertRaises(ValueError):
            self.run_check()

    def test_occurrence_integrity(self):
        for key,val in [('ref','4'),('group','X'),('marker','[8]')]:
            with self.subTest(key=key):
                a=copy.deepcopy(self.a)
                a['units'][0]['claims'][1]['checks'][1][key]=val
                with self.assertRaises(ValueError):
                    ledger.reconcile(a)
        self.first['checks'].append(copy.deepcopy(self.checked))
        with self.assertRaises(ValueError):
            self.run_check()

    def test_duplicate_entries_distinct_from_duplicate_ids(self):
        other=copy.deepcopy(self.a['references'][0])
        self.a['references'].append(other)
        with self.assertRaises(ValueError):
            self.run_check()
        other['id']='9'
        r=self.run_check()
        self.assertEqual((r['bibliography_entries'],r['identified_works']),(3,2))

    def test_escaped_html_has_local_reference_links(self):
        self.u[0]['text']='<script>bad()</script>'
        self.a['references'][0]['url']='javascript:bad()'
        h=ledger.render(self.a,self.run_check())
        self.assertNotIn('<script>bad()',h)
        self.assertNotIn('href="javascript:',h)
        self.assertIn('&lt;script&gt;',h)
        self.assertIn('href="#entry-1"',h)
        self.assertIn('id="entry-1"',h)

    def test_cli_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'sample.json'
            src.write_bytes(EXAMPLE.read_bytes())
            dest=Path(tmp)/'report.html'
            cmd=[sys.executable,'-B',str(SKILL/'scripts/audit_ledger.py'),str(src),'--html',str(dest)]
            self.assertEqual(json.loads(subprocess.check_output(cmd))['citation_uses'],3)
            self.assertIn('higher marks',dest.read_text(encoding='utf-8'))
            dest.write_bytes(b'my previous report')
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertEqual(dest.read_bytes(),b'my previous report')
            self.assertEqual(src.read_bytes(),EXAMPLE.read_bytes())


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.base = ledger.read_record(EXAMPLE)
        self.new = copy.deepcopy(self.base)
        self.claims = self.new['units'][0]['claims']

    def differences(self):
        ledger.reconcile(self.base)
        ledger.reconcile(self.new)
        return ledger.compare(self.base, self.new)

    def test_equal_totals_can_hide_a_missing_link(self):
        self.claims[0]['checks'].pop()
        before, after = map(ledger.reconcile, (self.base, self.new))
        for key in ('sentences','objects','classified_items','citation_uses','identified_works'):
            self.assertEqual(before[key],after[key])
        self.assertEqual(before['inspection_by_claim']['A'],'partial')
        self.assertEqual(after['inspection_by_claim']['A'],'complete')
        self.assertEqual(len(self.differences()),1)
        self.assertTrue(any('Claim A' in s and 'absent' in s and 'Report-5' in s
                            for s in self.differences()))

    def test_replaced_claim_and_changed_cell(self):
        self.claims[1]['id'] = 'Z'
        self.new['units'][-1]['text'] = 'Attendees analysed (n = 90)'
        changes = self.differences()
        self.assertIn('Claim B · absent',changes)
        self.assertIn('Claim Z · added',changes)
        self.assertIn('Unit T1 · changed text',changes)

    def test_lost_finding_and_shortened_scope(self):
        self.new['history'].clear()
        self.new['units'].pop()
        self.new['scope'] = 'Sentences only'
        self.new['gaps'].clear()
        changes = self.differences()
        for expected in ['Prior finding F1 · absent','Unit T1 · absent','Claim F · absent','Record · changed gaps']:
            self.assertIn(expected,changes)
        self.assertTrue(any('Scope' in s for s in changes))

    def test_work_renumbering_is_distinct_from_link_loss(self):
        self.new['references'][1]['id'] = '9'
        for c in self.claims:
            c['checks'][1]['ref'] = '9'
        changes = self.differences()
        self.assertTrue(changes)
        self.assertFalse(any('evidence link absent' in s for s in changes))
        self.new['references'][1]['version'] = 'revised report'
        self.assertEqual(sum('evidence link absent' in s for s in self.differences()),2)

    def test_equal_count_source_swap_and_repeated_use(self):
        self.claims[0]['checks'][1].update(ref='4',occurrence='C7')
        changes = self.differences()
        self.assertTrue(any('Report-4' in s and 'added' in s for s in changes))
        self.assertTrue(any('Report-5' in s and 'absent' in s for s in changes))

    def test_permutation_of_checks_does_not_hide_changed_evidence(self):
        self.claims[0]['checks'].reverse()
        self.new['references'].reverse()
        self.assertEqual(self.differences(),[])
        self.claims[0]['checks'][1]['locator'] = 'Table 3'
        self.assertIn('Claim A · changed checks', self.differences())

    def test_cli_status_read_only_and_escaped_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            before, after, report = (Path(tmp)/name for name in ['before.json','after.json','report.html'])
            self.base['document'] = '<img src=x>'
            before.write_text(json.dumps(self.base),encoding='utf-8')
            after.write_bytes(before.read_bytes())
            cmd = [sys.executable,'-B',str(SKILL/'scripts/audit_ledger.py'),str(after),'--compare',str(before)]
            self.assertEqual(json.loads(subprocess.check_output(cmd))['changes'],[])
            self.claims[0]['checks'].pop()
            after.write_text(json.dumps(self.new),encoding='utf-8')
            inputs = [p.read_bytes() for p in (before,after)]
            run = subprocess.run(cmd+['--html',str(report)],capture_output=True)
            self.assertEqual(run.returncode,1)
            self.assertTrue(json.loads(run.stdout)['changes'])
            html = report.read_text(encoding='utf-8')
            self.assertIn('evidence link absent',html)
            self.assertNotIn('<img src=x>',html)
            self.assertIn('&lt;img src=x&gt;',html)
            self.assertEqual(inputs,[p.read_bytes() for p in (before,after)])
            self.assertEqual(subprocess.run(cmd[:-1]+[str(after)],capture_output=True).returncode,2)

    def test_duplicate_json_field_rejected_before_silent_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/'duplicate.json'
            src.write_text('{"record":{"checks":[1],"checks":[]}}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'Repeated JSON field'):
                ledger.read_record(src)


if __name__=='__main__':
    unittest.main()
