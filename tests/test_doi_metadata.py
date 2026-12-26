"""Offline tests for DOI screening. No requests are sent to external services."""
import csv
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/write-research-paper/scripts"
sys.path.insert(0, str(SCRIPTS))
import check_doi_metadata as doi

# Two distinct publications listed by PRISMA at https://www.prisma-statement.org/prisma-2020
STATEMENT = "The PRISMA 2020 statement: an updated guideline for reporting systematic reviews"
GUIDANCE = "PRISMA 2020 explanation and elaboration: updated guidance and exemplars for reporting systematic reviews"
N71, N160 = "10.1136/bmj.n71", "10.1136/bmj.n160"


def work(key=N71, title=STATEMENT):
    return {"DOI": key, "title": [title], "author": [{"family": "Page"}],
            "published": {"date-parts": [[2021, 3, 29]]}}


def response(data):
    return BytesIO(json.dumps({"message": data}).encode())


class CheckDOI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.entries = Path(tmp.name) / "private.csv"
        self.records = Path(tmp.name) / "metadata.json"
        opener = patch.object(doi, 'build_opener')
        self.addCleanup(opener.stop)
        self.opener = opener.start()
        self.request = self.opener.return_value.open
        wait = patch.object(doi.time, 'sleep')
        self.addCleanup(wait.stop)
        wait.start()
        self.write(("A", STATEMENT, N71))

    def write(self, *rows, headings=("id", "title", "doi")):
        with self.entries.open('w', newline='', encoding='utf-8-sig') as f:
            csv.writer(f).writerows([headings, *rows])

    def local(self, metadata):
        self.records.write_text(json.dumps(metadata), encoding="utf-8")
        return doi.check(self.entries, self.records)["rows"]

    def test_same_lead_author_year_and_journal_different_doi(self):
        self.write(("1", STATEMENT, N160, 2021, "Page"), ("2", STATEMENT, N71, 2021, "Page"),
                   headings=("id", "title", "doi", "year", "first_author"))
        rows = self.local({"message": {"items": [work(), work(N160, GUIDANCE)]}})
        self.assertEqual([r["status"] for r in rows], ["mismatch", "consistent"])
        self.assertEqual(rows[0]["issues"], ["Different title"])
        self.assertEqual(rows[0]["metadata"]["title"], [GUIDANCE])
        self.opener.assert_not_called()

    def test_missing_or_conflicting_record_does_not_guess(self):
        self.assertEqual(doi.check(self.entries)["rows"][0]["status"], "unverified")
        self.assertEqual(self.local([work(N160, GUIDANCE)])[0]["status"], "unverified")
        self.assertEqual(self.local([work(), work(title="Another report")])[0]["status"], "unverified")
        self.assertEqual(self.local({"DOI": N71})[0]["status"], "incomplete")
        self.write(("B", "", N71), ("C", STATEMENT, ""))
        self.assertEqual([r["status"] for r in self.local(work())], ["incomplete", "unverified"])
        self.opener.assert_not_called()

    def test_secondary_fields_and_publication_dates(self):
        self.write(("1", "Effect: −5%", N71, 2020, "page"), ("2", "Effect: 5%", N71, 2019, "Peterson"),
                   headings=("id", "title", "doi", "year", "first_author"))
        metadata = work(title="<i>Effect</i>")
        metadata.update({"subtitle": ["−5%"], "published-online": {"date-parts": [[2020]]}})
        first, second = self.local({"message": metadata})
        self.assertEqual(first["status"], "consistent")
        self.assertEqual(set(second["issues"]), {"Different title", "Different year", "Different first_author"})
        del metadata["author"]
        self.assertEqual(self.local(metadata)[0]["status"], "incomplete")

    def test_flag_notice_in_both_directions_without_judging_support(self):
        for field in ("update-to", "updated-by"):
            with self.subTest(field=field):
                metadata = work("10.5555/test", "Example")
                self.write(("A", "Example", "10.5555/test"))
                metadata[field] = [{"type": "correction", "DOI": "10.5555/other"}]
                row = self.local(metadata)[0]
                self.assertEqual(row["metadata"][field], metadata[field])
                self.assertTrue(row["issues"])
                self.assertNotIn("support", row)

    def test_online_opt_in_no_private_text_and_separate_repeated_uses(self):
        self.write(("private", "Unpublished claim", "DOI: 10.1136/BMJ.N71"),
                   ("private", STATEMENT, "https://doi.org/" + N71))
        self.request.return_value = response(work())
        rows = doi.check(self.entries, online=True)["rows"]
        self.request.assert_called_once()
        request = self.request.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.crossref.org/works/" + N71)
        self.assertIsNone(request.data)
        self.assertNotIn("private", str(request.headers))
        self.assertNotIn("Unpublished", str(request.headers))
        self.assertTrue(self.request.call_args.kwargs["timeout"] > 0)
        self.assertEqual([(r["row"], r["status"]) for r in rows], [(1, "mismatch"), (2, "consistent")])

    def test_reject_uncertain_tokens_and_paths(self):
        values = ["10.5555/abc?draft", "https://example.org/10.5555/item", "10.5555/abc/notes.docx",
                  "10.5555/x%2Fsecret", "/private/file", "10.5555/title text", "10.5555/aaa#note"]
        self.write(*[(str(n), "Sensitive draft", value) for n, value in enumerate(values)])
        self.assertTrue(all(r["status"] == "unverified" for r in doi.check(self.entries, online=True)["rows"]))
        self.request.assert_not_called()
        self.assertIsNone(doi.NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.org"))

    def test_timeout_throttling_or_server_failure_preserves_rows(self):
        self.write(("A", STATEMENT, N71), ("B", GUIDANCE, N160))
        for err in [TimeoutError(), HTTPError("", 429, "", {}, BytesIO()), HTTPError("", 503, "", {}, BytesIO())]:
            self.request.reset_mock()
            self.request.side_effect = err
            result = doi.check(self.entries, online=True)
            self.assertEqual([r["status"] for r in result["rows"]], ["unverified", "unverified"])
            self.request.assert_called_once()

    def test_bad_record_or_wrong_returned_doi(self):
        self.request.side_effect = [BytesIO(b"html"), response(work(key=N160))]
        self.assertEqual(doi.check(self.entries, online=True)["rows"][0]["status"], "unverified")
        self.assertIn("Different DOI", doi.check(self.entries, online=True)["rows"][0]["issues"])

    def test_malformed_inputs_stop_before_lookups(self):
        self.write(("1", "Draft", N71), ("2", "Only two columns"))
        with self.assertRaises(ValueError):
            doi.check(self.entries, online=True)
        self.write(("A", STATEMENT, N71))
        with self.assertRaises(ValueError):
            self.local({"unexpected": "format"})
        self.opener.assert_not_called()

    def test_offline_cli_preserves_both_files(self):
        self.records.write_text(json.dumps([work()]), encoding="utf-8")
        files = [self.entries, self.records]
        original = [p.read_bytes() for p in files]
        raw = subprocess.check_output([sys.executable, "-B", doi.__file__, self.entries, "--records", self.records])
        checked = json.loads(raw)
        self.assertEqual(checked["mode"], "offline")
        self.assertEqual(checked["rows"][0]["status"], "consistent")
        self.assertEqual(original, [p.read_bytes() for p in files])


if __name__ == "__main__":
    unittest.main()
