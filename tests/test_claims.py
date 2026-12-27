"""Fictional fixtures for the local claim review tool."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.sax.saxutils import escape
from zipfile import ZipFile

SCRIPT = Path(__file__).resolve().parents[1]/"skills/write-research-paper/scripts/check_claims.py"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def run_doc(path, *args, status=1):
    before = path.read_bytes()
    proc = subprocess.run([sys.executable, "-B", str(SCRIPT), str(path), *args],
                          text=True, capture_output=True)
    if proc.returncode != status or path.read_bytes() != before:
        raise AssertionError((proc.returncode, proc.stderr, "source must remain unchanged"))
    return proc


def para(text):
    return "<w:p><w:r><w:t>"+escape(text)+"</w:t></w:r></w:p>"


class ClaimReviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def txt(self, lines):
        path = self.folder/"draft.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        return path

    def word(self, body):
        path = self.folder/"draft.docx"
        with ZipFile(path, "w") as doc:
            doc.writestr("word/document.xml",
                         f'<w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>')
        return path

    def test_review_families_and_locations(self):
        draft = [
            "# Findings",
            "The intervention caused success.",
            "The procedures were equivalent (p = .62).",
            "Every district benefited.",
            "Theorem 2 implies stability.",
            "Tutoring outperformed reminders among older students.",
            "The response doubled.",
            "Experts agree that this policy is necessary.",
        ]
        report = json.loads(run_doc(self.txt(draft)).stdout)
        self.assertEqual(report["flagged_locations"], 7)
        expected = ["causality", "equivalence", "scope", "logic", "population", "precision", "support"]
        for i, (f, rule) in enumerate(zip(report["findings"], expected), 2):
            self.assertEqual(f["location"], f"line:{i}")
            self.assertEqual(f["section"], "Findings")
            m, = f["cues"]
            self.assertEqual(m["rule"], rule)
            self.assertEqual(m["phrase"], draft[i-1][m["start"]:m["end"]])

    def test_local_negation_cannot_hide_another_clause(self):
        path = self.txt(["We cannot prove mediation, but the policy caused higher uptake. "
                         "A survey confirmed equivalence."])
        report = json.loads(run_doc(path).stdout)
        self.assertEqual(report["flagged_locations"], 1)
        self.assertEqual(report["cue_counts"], {"causality": 1, "equivalence": 1})

    def test_only_clear_count_context_suppresses_a_percentage_cue(self):
        path = self.txt(["The response was 17/17 (100%).",
                         "The response was 6/8 (100%).",
                         "The result is 100% reliable."])
        report = json.loads(run_doc(path).stdout)
        self.assertEqual([r["location"] for r in report["findings"]], ["line:2", "line:3"])
        self.assertEqual(report["cue_counts"], {"scope": 2})

    def test_scoped_counts_questions_and_explicit_cautions(self):
        path = self.txt([
            "The analysis cannot establish equivalence.",
            "Does experience improve results across all schools?",
            "We observed agreement across all six teams.",
            "The sample included 9/9 (100.0%) participants.",
            "We tested whether the pattern was invariant.",
            "We do not claim that timing caused the change.",
            "We did not prove the converse.",
            "Attendance may have resulted in a change.",
            "The rates were similar (p = .31).",
        ])
        result = json.loads(run_doc(path, status=0).stdout)
        self.assertEqual(result["cue_counts"], {})
        self.assertEqual(result["coverage"]["screened"], 9)

    def test_proposed_reading_preserves_top_level_locators(self):
        path = self.word(
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
            '<w:r><w:t>Discussion</w:t></w:r></w:p>'
            '<w:p><w:r><w:drawing/></w:r></w:p>'
            '<w:tbl><w:tr><w:tc>'+para("Experts agree.")+'</w:tc></w:tr></w:tbl>'
            '<w:p><w:del><w:r><w:t>Never</w:t></w:r></w:del>'
            '<w:ins><w:r><w:t>We pr</w:t></w:r><w:r><w:t>oved it.</w:t></w:r></w:ins></w:p>'
            +para("References")+para("The first study to be cited.")
            +para("Appendix A")+para("All participants succeeded."))
        report = json.loads(run_doc(path).stdout)
        self.assertEqual(report["coverage"], {"total": 7, "screened": 4,
                                             "empty": 1, "bibliography": 2})
        first, second = report["findings"]
        self.assertEqual((first["location"], first["section"]), ("body:p3", "Discussion"))
        self.assertEqual((second["location"], second["section"]), ("body:p7", "Appendix A"))
        self.assertEqual(report["cue_counts"], {"logic": 1, "scope": 1})
        self.assertTrue(any("Tracked" in note for note in report["limits"]))
        self.assertTrue(any("table cells" in note for note in report["limits"]))

    def test_headings_reopen_review_after_reference_list(self):
        path = self.txt(["# Results", "No meaningful difference was reported.",
                         "## References", "1. We proved it.", "## Appendix", "Never use this."])
        report = json.loads(run_doc(path).stdout)
        self.assertEqual([r["location"] for r in report["findings"]], ["line:2", "line:6"])

    def test_redaction_and_exclusive_output(self):
        path = self.txt(["# Private heading", "Private content caused an effect."])
        out = self.folder/"out.json"
        self.assertEqual(run_doc(path, "--no-excerpts", "--output", str(out)).stdout, "")
        before = out.read_text(encoding="utf-8")
        self.assertNotIn("Private", before)
        row, = json.loads(before)["findings"]
        self.assertEqual(set(row["cues"][0]), {"rule", "start", "end"})
        run_doc(path, "--output", str(out), status=2)
        self.assertEqual(out.read_text(encoding="utf-8"), before)
        run_doc(path, "--output", str(path), status=2)

    def test_incomplete_inputs_are_not_clean_screens(self):
        for path in (self.txt(["References", "Smith et al."]), self.word("<w:p/>")):
            self.assertEqual(run_doc(path, status=2).stdout, "")
        path = self.folder/"broken.docx"
        path.write_bytes(b"not a zip")
        self.assertEqual(run_doc(path, status=2).stdout, "")


if __name__ == "__main__":
    unittest.main()
