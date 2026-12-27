"""Exercise source-to-figure checks without network, plotting or project dependencies."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "skills/create-research-figures"
CHECK = ROOT / "scripts/check_panel_evidence.py"


class PanelEvidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.mark = dict(id="west", panel="X", location="Survey row A", cohort="West",
                         population="all respondents", n=62, n_unit="schools", measure="Income",
                         comparator="absolute level", unit="USD", estimate=0.0)
        self.source = [self.mark.copy()]
        self.proof = [dict(self.mark, location="Printed row A")]
        self.frames = None

    def invoke(self, *options, code=0):
        result = subprocess.run([sys.executable, "-B", str(CHECK), *options],
                                cwd=self.folder, text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        if code == 2:
            return result.stderr
        return json.loads(result.stdout)

    def result(self, *options, code=0):
        src, obs = self.folder / "src.json", self.folder / "obs.json"
        proof = {"proof": self.proof}
        if self.frames is not None:
            proof["frames"] = self.frames
        src.write_text(json.dumps({"source": self.source}), encoding="utf-8")
        obs.write_text(json.dumps(proof), encoding="utf-8")
        before = src.read_bytes(), obs.read_bytes()
        result = self.invoke(str(src), str(obs), *options, code=code)
        self.assertEqual(before, (src.read_bytes(), obs.read_bytes()))
        return result

    def test_example_uses_real_cli_and_new_file_only(self):
        args = [str(ROOT / "assets" / f"panel-{side}.json") for side in ("source", "proof")]
        out = self.folder / "check.json"
        res = self.invoke(*args, "--save", str(out), code=1)
        self.assertEqual([i["field"] for i in res["issues"]], ["n", "overlap"])
        self.assertEqual(res["matched_ids"], 2)
        self.invoke(*args, "--save", str(out), code=2)
        self.assertEqual(res, json.loads(out.read_text(encoding="utf-8")))

    def test_empty_proof_explicit_missing_zero_valid(self):
        self.assertEqual(self.result()["unmeasured_panels"], ["X"])
        self.proof[0]["estimate"] = None
        self.assertEqual(self.result(code=1)["issues"][0]["action"], "incomplete")
        self.proof.clear()
        result = self.result(code=1)
        self.assertEqual(result["matched_ids"], 0)
        self.assertEqual(result["issues"][0]["id"], "west")
        self.source.clear()
        self.result(code=2)

    def test_wrong_population_unit_and_comparison_despite_equal_totals(self):
        self.proof[0].update(cohort="East", n_unit="respondents", population="paired",
                             unit="EUR", comparator="change", measure="Expense", time="March")
        issues = self.result(code=1)["issues"]
        self.assertEqual({i["field"] for i in issues},
                         {"cohort", "n_unit", "population", "unit", "comparator", "measure", "time"})
        self.assertEqual(issues[-1]["action"], "incomplete")
        self.assertEqual(issues[0]["observed"], "East")
        self.assertEqual((issues[0]["source"], issues[0]["proof"]), ("Survey row A", "Printed row A"))

    def test_intervals_partial_reversed_and_changed_method(self):
        for row in (self.source[0], self.proof[0]):
            row.update(lower=2, upper=5, interval="90% bootstrap CI")
        self.assertEqual(self.result()["issues"], [])  # The estimate can lie outside a bootstrap CI.
        self.proof[0].update(interval="95% bootstrap CI", upper=1)
        self.assertEqual({i["field"] for i in self.result(code=1)["issues"]},
                         {"bounds", "upper", "interval"})
        del self.proof[0]["upper"]
        self.assertIn("incomplete", [i["action"] for i in self.result(code=1)["issues"]])

    def test_round_only_if_explicit_on_source(self):
        self.source[0].update(estimate=-1.235, lower=-2.121, upper=-1.102, interval="IQR")
        self.proof[0].update(estimate=-1.24, lower=-2.12, upper=-1.10, interval="IQR")
        self.assertEqual(len(self.result(code=1)["issues"]), 3)
        self.source[0]["places"] = 2
        self.assertEqual(self.result()["issues"], [])
        self.proof[0]["places"] = 1
        self.result(code=2)

    def test_composite_identity_and_equal_count_substitution(self):
        self.proof[0]["panel"] = "Y"
        res = self.result(code=1)
        self.assertEqual((res["source_marks"], res["proof_marks"], res["matched_ids"]), (1, 1, 0))
        self.assertEqual({i["action"] for i in res["issues"]}, {"incomplete", "review"})
        self.source.append(self.proof[0].copy())
        self.proof.append(self.mark.copy())
        self.assertEqual(self.result()["matched_ids"], 2)
        self.proof.append(self.mark.copy())
        self.result(code=2)

    def test_geometry_frames_and_edges(self):
        self.frames = {"X": [0, 0, 120, 80], "Y": [0, 0, 120, 80]}
        self.source += [dict(self.mark, panel="Y"), dict(self.mark, id="new")]
        self.proof = copy.deepcopy(self.source)
        for row, box in zip(self.proof, ([5, 5, 10, 10], [5, 5, 10, 10], [10, 5, 15, 10])):
            row["box"] = box
        self.assertEqual(self.result()["measured_marks"], 3)
        self.proof[2]["box"] = [2, -1, 8, 8]
        findings = self.result(code=1)["issues"]
        self.assertEqual([i["field"] for i in findings], ["clip", "overlap"])
        self.assertEqual({findings[1]["id"], findings[1]["other_id"]}, {"west", "new"})
        self.proof[2]["box"] = None
        self.assertEqual(self.result(code=1)["issues"][0]["field"], "box")
        self.proof[2]["box"] = [0, 0, 0, 6]
        self.result(code=2)
        self.frames = {}
        self.result(code=2)

    def test_malformed_inputs_fail_closed(self):
        for field, value in [("n", True), ("n", -2), ("n", 2.5), ("estimate", float("inf")),
                             ("lower", float("nan")), ("unknown", 0), ("id", " "),
                             ("places", True), ("panel", None), ("measure", False)]:
            with self.subTest(field=field, value=value):
                self.source[0] = {**self.mark, field: value}
                self.result(code=2)
        (self.folder / "bad.json").write_text('{"source": [], "source": []}', encoding="utf-8")
        self.assertIn("Duplicate", self.invoke("bad.json", "obs.json", code=2))


if __name__ == "__main__":
    unittest.main()
