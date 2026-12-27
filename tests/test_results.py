"""Regression tests for the two standalone result checkers. All data are fictional."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / "skills"
WRITING = ROOT / "write-research-paper"
FIGURE = ROOT / "create-research-figures"
SCRIPT = WRITING / "scripts/check_results.py"
spec = importlib.util.spec_from_file_location("results", SCRIPT)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class Results(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.data = json.loads((WRITING / "assets/results-example.json").read_text())
        self.draft = self.root / "draft.txt"
        self.draft.write_text("Responses 3/8 (37.5%)", encoding="utf-8")

    def run_tool(self, *args, expect=0):
        run = subprocess.run([sys.executable, "-B", str(SCRIPT), *map(str, args)],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, expect, run.stderr or run.stdout)
        if expect != 2:
            return json.loads(run.stdout)
        self.assertNotIn("Traceback", run.stderr)

    def ledger(self):
        file = self.root / "result.json"
        file.write_text(json.dumps(self.data), encoding="utf-8")
        return file

    def clean(self):
        s = self.data["sources"][0]
        self.data["reports"] = [dict(self.data["reports"][0], where=w) for w in s["expected"]]
        self.data["checks"][1]["reported"] = 50
        record = {k: dict(status="checked", note="Fictional complete review") for k in tool.FINAL}
        record.update(reviewer="second reading", scope="fictional exercise",
                      sha256=hashlib.sha256(self.draft.read_bytes()).hexdigest())
        self.data["final"] = record

    def test_copies_independent_and_equal(self):
        for rel in ("scripts/check_results.py", "assets/results-example.json", "references/result-checks.md"):
            self.assertEqual((WRITING/rel).read_bytes(), (FIGURE/rel).read_bytes())
        for folder in (WRITING, FIGURE):
            output = tool.check_install(folder)
            self.assertEqual(output["skill"], folder.name)
            self.assertFalse(output["missing"])

    def test_preflight_incomplete_and_wrong_version(self):
        content = (WRITING/"SKILL.md").read_text()
        (self.root/"SKILL.md").write_text(content)
        self.assertIn("scripts/check_claims.py", tool.check_install(self.root)["missing"])
        (self.root/"SKILL.md").write_text(content.replace(tool.VERSION, "0.0.0"))
        with self.assertRaises(ValueError):
            tool.check_install(self.root)

    def test_actual_example(self):
        info = self.run_tool("--ledger", self.ledger(), expect=1)
        self.assertEqual(info["counts"], {"review":3, "match":2})
        self.assertEqual({r["where"] for r in info["rows"] if r["status"]=="review"},
                         {"panel B","discussion","summary"})

    def test_swapped_or_lost_context_with_identical_totals(self):
        self.clean()
        self.data["reports"][0].update(comparator="other direction", interval=[-2,-1])
        self.data["reports"][1].pop("n")
        self.data["reports"][2]["where"] = "extra"
        out = self.run_tool("--ledger",self.ledger(),expect=1)
        self.assertEqual(out["counts"]["review"],4)
        self.assertIn("comparator",out["rows"][0]["detail"])
        self.assertIn("interval",out["rows"][0]["detail"])

    def test_arithmetic(self):
        for op, numbers, answer in [("percent",[2,8],25),("flow",[90,25,7],58),
                                    ("reduction",[20,14],30),("sum",[11,13,9],33),
                                    ("difference",["−1.3","0.5"],"-1.8"),
                                    ("min_ordered_pairs",[13,5],22)]:
            self.assertEqual(tool.calculate(op,numbers),tool.number(answer))
        for op, numbers in [("flow",[8,-1]), ("percent",[1,0]),("reduction",[0,1]),
                            ("min_ordered_pairs",[1,0]), ("difference",[3,2,1])]:
            with self.assertRaises(ValueError):
                tool.calculate(op,numbers)

    def test_rounding_is_explicit(self):
        self.clean()
        self.data["reports"][0].update(places=1,value=-1.3)
        self.run_tool("--ledger", self.ledger())
        self.data["reports"][0].pop("places")
        self.run_tool("--ledger", self.ledger(),expect=1)

    def test_screen_and_qualifier(self):
        self.draft.write_text("1/4 (25%)\n2/0 (100%)\nHalved from 20 to 12\nNearly halved (20 to 11).")
        data = self.run_tool(self.draft,expect=1)
        self.assertEqual(data["counts"], {"match":1, "review":2, "qualified":1})
        self.draft.write_text("A paragraph without any numbers")
        self.assertEqual(self.run_tool(self.draft,expect=1)["counts"], {"open":1})

    def test_body_and_tentative_table(self):
        draft = self.root / "table.docx"
        ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        with ZipFile(draft,"w") as z:
            z.writestr("word/document.xml", f'<document xmlns="{ns}"><body><p/><p><r><t>1/5 (40%)</t></r></p>'
                       '<tbl><tr><tc><p><r><t>n = 20 visits</t></r></p></tc></tr>'
                       '<tr><tc><p><r><t>5 (50%)</t></r></p></tc></tr></tbl></body></document>')
        out = self.run_tool(draft,expect=1)
        self.assertEqual([r["where"] for r in out["rows"]],["¶2","T1 R2 C1"])
        self.assertIn("inferred",out["rows"][-1]["test"])

    def test_verified_patient_denominator_and_stale_mapping(self):
        draft = self.root / "visits.docx"
        ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        with ZipFile(draft,"w") as z:
            z.writestr("word/document.xml", f'<document xmlns="{ns}"><body><tbl>'
                       '<tr><tc><p><r><t>n = 20 visits</t></r></p></tc></tr>'
                       '<tr><tc><p><r><t>5 (50%)</t></r></p></tc></tr></tbl></body></document>')
        self.clean()
        self.data["row_denominators"] = {"T1 R2 C1":{"n":10,"basis":"10 participants"}}
        stale = self.run_tool(draft, "--ledger", self.ledger(), expect=1)
        self.assertEqual(stale["counts"]["open"],1)
        self.assertEqual(stale["counts"]["review"],1)
        self.data["final"]["sha256"] = hashlib.sha256(draft.read_bytes()).hexdigest()
        current = self.run_tool(draft, "--ledger", self.ledger())
        self.assertEqual(current["counts"]["conditional"],1)
        self.assertIn("Header n = 20", current["rows"][0]["detail"])
        self.data["row_denominators"]["T1 R2 C1"]["n"] = 11
        self.run_tool(draft, "--ledger", self.ledger(), expect=1)

    def test_independent_review_and_changed_file(self):
        self.clean()
        args = [self.draft, "--ledger", self.ledger(),"--final"]
        self.run_tool(*args)
        self.draft.write_text("Updated 3/8 (37.5%)")
        output = self.run_tool(*args,expect=1)
        self.assertEqual([r["test"] for r in output["rows"] if r["status"]=="open"],["version"])

    def test_missing_or_skipped_review(self):
        self.clean()
        del self.data["final"]["rendering"]
        self.data["final"]["claims"]["note"] = ""
        self.data["final"]["populations"]["status"] = "na"
        self.assertEqual(self.run_tool(self.draft,"--ledger",self.ledger(),"--final",
                                       expect=1)["counts"]["open"],3)

    def test_bad_inputs(self):
        for contents in ('{}','[]','{"checks":[],"checks":[]}', '{"reports":[{}]}',
                         '{"checks":[{"operation":"percent","inputs":[true,2],"reported":5,'
                         '"where":"caption","basis":"fictional"}]}'):
            path = self.root/"invalid.json"
            path.write_text(contents)
            self.run_tool("--ledger",path,expect=2)
        self.run_tool("--final",self.draft,expect=2)

    def test_html_escape_and_preserve_file(self):
        target = self.root/"proof.html"
        self.data["checks"][0]["basis"] = "<script>alert(1)</script>"
        self.run_tool("--ledger",self.ledger(),"--html",target,expect=1)
        original = target.read_bytes()
        self.assertNotIn(b"<script>",original)
        self.assertIn(b"&lt;script&gt;",original)
        self.run_tool(self.draft,"--html",target,expect=2)
        self.assertEqual(original,target.read_bytes())


if __name__ == "__main__":
    unittest.main()
