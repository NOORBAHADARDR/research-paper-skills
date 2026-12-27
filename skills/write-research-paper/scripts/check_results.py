#!/usr/bin/env python3
"""Read-only numeric reconciliation for either Research Paper Skill, Python 3.9+."""
import argparse
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP, localcontext
import hashlib
import html
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
import zipfile

VERSION = "0.3.0"
SKILLS = {"write-research-paper": "check_claims.py",
          "create-research-figures": "check_panel_evidence.py"}
FINAL = ("activation", "populations", "numbers", "claims", "citations",
         "figures", "supplements", "rendering", "omissions")
FIELDS = ("outcome", "population", "n", "unit", "comparator", "value")
CONTEXT = ("interval", "threshold", "time", "denominator_unit", "method", "direction")
MAX = 32 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    require(isinstance(value, str) and value.strip(), "Expected non-empty text")
    return value.strip()


def number(value):
    require(type(value) in (str, int, float, Decimal), "Expected a number")
    x = Decimal(str(value).replace("−", "-"))
    require(x.is_finite() and abs(x.adjusted()) <= 100 and len(x.as_tuple().digits) <= 50,
            "Number out of range")
    return x


def count(value):
    n = number(value)
    require(0 <= n <= 10**18 and n == int(n), "Use a non-negative integer count")
    return int(n)


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, "Duplicate JSON field: " + key)
        result[key] = value
    return result


def check_install(root):
    content = (root / "SKILL.md").read_text(encoding="utf-8")
    front = content.split("---", 2)
    require(len(front) == 3 and not front[0].strip(), "Missing skill frontmatter")
    name = re.search(r"(?m)^name:\s*([\w-]+)\s*$", front[1])
    require(name and name[1] in SKILLS, "Unrecognised skill name")
    require(re.search(r'(?m)^ +version: "0\.3\.0"$', front[1]), "Version mismatch")
    files = {"scripts/check_results.py", "scripts/" + SKILLS[name[1]],
             "assets/results-example.json", "references/result-checks.md"}
    if name[1] == "create-research-figures":
        files.update(("assets/panel-source.json", "assets/panel-proof.json"))
    files.update(re.findall(r"\]\(((?:scripts|assets|references)/[^)#]+)", content))
    missing = sorted(f for f in files if not (root / f).is_file())
    return dict(skill=name[1], version=VERSION, folder=str(root), missing=missing,
                scope="File availability only. Verify invocation in the active session.")


def paragraphs(path):
    if path.suffix.lower() == ".docx":
        with zipfile.ZipFile(path) as archive:
            names = [i for i in archive.infolist() if i.filename == "word/document.xml"]
            require(len(names) == 1 and names[0].file_size <= MAX, "Invalid or large DOCX body")
            xml = archive.read(names[0])
        require(b"<!DOCTYPE" not in xml.replace(b"\0", b"").upper(), "Unsupported XML declaration")
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        body = ET.fromstring(xml).find(ns + "body")
        require(body is not None, "Unsupported Word namespace or missing body")
        def plain(p):
            return "".join(t.text or "" for t in p.iter(ns + "t"))
        pnum = tnum = 0
        for element in body:
            if element.tag == ns + "p":
                pnum += 1
                yield f"¶{pnum}", plain(element)
            if element.tag == ns + "tbl":
                tnum += 1
                for j, row in enumerate(element.findall(ns + "tr"), 1):
                    for k, cell in enumerate(row.findall(ns + "tc"), 1):
                        yield f"T{tnum} R{j} C{k}", " ".join(plain(p) for p in cell.findall(ns + "p"))
    else:
        require(path.suffix.lower() in (".txt", ".md") and path.stat().st_size <= MAX,
                "Expected a DOCX, TXT or Markdown draft")
        for i, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            yield f"Line {i}", line


FRACTION = re.compile(r"(?<![\d.,/+-])(\d+)\s*/\s*(\d+)\s*[\[(]\s*(\d+(?:\.\d+)?)\s*%")
HALF = re.compile(r"\bhalved\b[^.()\n]{0,65}?\(?\s*([+]?\d+(?:\.\d+)?)\s*(?:[a-zµ%]+)?\s+"
                  r"(?:to|→)\s*([+]?\d+(?:\.\d+)?)", re.I)
HEADER = re.compile(r"\bn\s*=\s*(\d+)\b", re.I)
PART = re.compile(r"^\s*(\d+)\s*\(\s*(\d+(?:\.\d+)?)\s*%")


def rounded(x, places):
    require(type(places) is int and 0 <= places <= 12, "places must be 0 through 12")
    with localcontext() as ctx:
        ctx.prec = 240
        return x.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def screen(path, rows, denominators=None):
    # Only an inferred header n can be qualified. Never suppress a printed discrepancy.
    overrides = dict(denominators or {})
    stats = Counter()
    headers = {}
    for where, content in paragraphs(path):
        if not content.strip():
            continue
        stats["text_blocks"] += 1
        cell = re.fullmatch(r"T(\d+) R(\d+) C(\d+)", where)
        if cell:
            key = cell[1], cell[3]
            ns = HEADER.findall(content)
            if cell[2] == "1" and len(ns) == 1:
                headers[key] = ns[0]
            match = PART.match(content)
            if match and key in headers:
                finding = percent_row(where, match[1], headers[key], match[2], True)
                if where in overrides:
                    spec = overrides.pop(where)
                    require(isinstance(spec, dict) and set(spec) == {"n", "basis"},
                            "Each row denominator needs n and basis")
                    n = count(spec["n"])
                    require(n > 0, "Eligible denominator must be positive")
                    result = percent_row(where, match[1], n, match[2])
                    finding["test"] = "documented row denominator"
                    finding["status"] = "conditional" if result["status"] == "match" else "review"
                    finding["detail"] = (f"Header n = {headers[key]}. " + text(spec["basis"])
                                         + " " + result["detail"])
                rows.append(finding)
        for match in FRACTION.finditer(content):
            rows.append(percent_row(where, *match.groups()))
        for match in HALF.finditer(content):
            before, after = map(number, match.groups())
            if before <= 0:
                rows.append(item(where, "halving", "review", "Check sign and baseline."))
                continue
            change = 100 * (before - after) / before
            caveat = re.search(r"\b(nearly|almost|roughly|approximately|not|about|around)\s*$",
                                content[max(0, match.start()-25):match.start()], re.I)
            status = "match" if change == 50 else ("qualified" if caveat else "review")
            rows.append(item(where, "halving", status, f"{before} to {after} gives {change:.2f}% reduction."))
    require(not overrides, "Row denominator does not match a screened cell. Check location and input")
    require(stats["text_blocks"], "No visible body text detected. Check the input format.")
    return stats["text_blocks"]


def item(where, test, status, note):
    return dict(where=where, test=test, status=status, detail=note)


def percent_row(where, a, b, reported, inferred=False):
    a, b, x = count(a), count(b), number(reported)
    scope = "inferred header n" if inferred else "printed ratio"
    if not b:
        return item(where, scope, "review", "Zero denominator. Check the eligible group.")
    exact = Decimal(100) * a / b
    same = rounded(exact, max(0, -x.as_tuple().exponent)) == x
    status = ("conditional" if same else "review") if inferred else ("match" if same else "review")
    note = f"{a}/{b} gives {exact:.4f}% vs {x}%."
    if inferred:
        note += " Confirm the row denominator, missing values and unit of analysis."
    return item(where, scope, status, note)


def calculate(op, values):
    require(isinstance(values, list) and len(values) >= 2, "At least two inputs required")
    x = [number(v) for v in values]
    if op == "sum":
        return sum(x)
    if op == "flow":
        start, *excluded = map(count, x)
        return Decimal(start - sum(excluded))
    require(len(x) == 2, "Expected two inputs for " + op)
    a, b = x
    if op == "difference":
        return a - b
    if op == "percent":
        require(b > 0, "Undefined percentage denominator")
        return 100 * a / b
    if op == "reduction":
        require(a > 0, "Reduction requires a positive baseline")
        return 100 * (a - b) / a
    if op == "min_ordered_pairs":
        total, units = count(a), count(b)
        require(units > 0, "Need at least one unit")
        q, r = divmod(total, units)
        return Decimal((units-r)*q*(q-1) + r*q*(q+1))
    raise ValueError("Unknown operation: " + op)


def reconcile(record, rows):
    require(isinstance(record, dict) and not set(record)-{"sources", "reports", "checks", "final", "row_denominators"},
            "Unknown review record fields")
    sources, reports, checks = (record.get(k, []) for k in ("sources", "reports", "checks"))
    require(all(isinstance(v, list) for v in (sources, reports, checks)), "Expected record arrays")
    require(sources or reports or checks, "No numerical checks supplied")
    expected, seen, ids = {}, set(), set()
    for source in sources:
        validate(source, True)
        sid = source["id"]
        require(sid not in ids, "Duplicate source id: " + sid)
        ids.add(sid)
        targets = source.get("expected")
        require(isinstance(targets, list) and targets, "List the expected locations")
        for target in targets:
            key = sid, text(target)
            require(key not in expected, "Duplicate expected location")
            expected[key] = source
    for r in reports:
        validate(r, False)
        key = r["id"], r["where"]
        require(key not in seen, "Duplicate result at location: " + str(key))
        seen.add(key)
        if key not in expected:
            rows.append(item(key[1], key[0], "review", "No matching source and planned location."))
            continue
        s = expected[key]
        different = []
        for field in FIELDS + CONTEXT:
            if field not in s and field not in r:
                continue
            a, b = s.get(field), r.get(field)
            if field in ("value", "interval") and a is not None and b is not None:
                a = [number(a)] if field == "value" else list(map(number, a))
                b = [number(b)] if field == "value" else list(map(number, b))
                if "places" in r:
                    a = [rounded(v, r["places"]) for v in a]
            if a != b:
                different.append(f"{field}: {s.get(field, 'absent')} → {r.get(field, 'absent')}")
        rows.append(item(key[1], key[0], "review" if different else "match",
                         f"Source {s['where']}. " + (", ".join(different) or "Recorded fields agree.")))
    for sid, target in sorted(expected.keys()-seen):
        rows.append(item(target, sid, "review", "Missing planned occurrence. Check for omission."))
    for c in checks:
        require(isinstance(c, dict) and not set(c)-{"where","operation","inputs","reported","places","basis"},
                "Unexpected calculation fields")
        op, where, basis = text(c["operation"]), text(c["where"]), text(c["basis"])
        expected_value = calculate(op, c["inputs"])
        got = number(c["reported"])
        if op in ("flow", "min_ordered_pairs"):
            count(got)
            require(c.get("places", 0) == 0, "Counts cannot be rounded")
        if "places" in c:
            expected_value = rounded(expected_value, c["places"])
        bound = op == "min_ordered_pairs"
        good = got >= expected_value if bound else got == expected_value
        rows.append(item(where, op, "match" if good else "review",
                         f"{basis}. Inputs {c['inputs']}. {'Minimum' if bound else 'Computed'} "
                         f"{expected_value}, reported {got}."))
    return dict(sources=len(sources), planned=len(expected), reported=len(seen), calculations=len(checks))


def validate(row, source):
    allowed = set(FIELDS + CONTEXT + ("id", "where", "expected" if source else "places"))
    require(isinstance(row, dict) and not set(row)-allowed, "Invalid result fields")
    for f in ("id", "where"):
        require(text(row[f]) == row[f], "Remove leading or trailing ID/locator spaces")
    if source:
        require(all(f in row for f in FIELDS), "Source missing required context")
    for key in FIELDS + CONTEXT:
        if key not in row:
            continue
        val = row[key]
        if key == "n":
            require(type(val) is int and count(val) > 0, "n must be a positive integer")
        elif key == "value":
            number(val)
        elif key == "interval":
            require(isinstance(val, list) and len(val) == 2 and number(val[0]) <= number(val[1]),
                    "Expected [lower, upper] in increasing order")
        else:
            text(val)
    if "places" in row:
        rounded(Decimal(1), row["places"])


def final_review(record, digest, rows):
    proof = record.get("final", {})
    require(isinstance(proof, dict) and not set(proof)-set(FINAL)-{"sha256", "reviewer", "scope"},
            "Unknown final review fields")
    if not digest or proof.get("sha256") != digest:
        rows.append(item("Final", "version", "open", "Missing or stale proof digest. Recheck the frozen file."))
    for key in ("reviewer", "scope"):
        if not isinstance(proof.get(key), str) or not proof[key].strip():
            rows.append(item("Final", key, "open", "Document the review method, reviewer and scope."))
    if not record.get("sources"):
        rows.append(item("Final", "coverage", "open", "No source-to-output mapping for numerical findings."))
    for key in FINAL:
        field = proof.get(key, {})
        require(isinstance(field, dict) and not set(field)-{"status", "note"}, "Invalid final entry")
        status = field.get("status", "open")
        note = field.get("note", "")
        require(status in ("checked","open","na") and isinstance(note,str), "Invalid review status or note")
        if not note.strip() or (key in ("activation","numbers","populations","omissions") and status == "na"):
            status = "open"
            note = "Provide an applicable check and evidence. " + note
        rows.append(item("Final", key, status, note))
    return {k: text(proof[k]) for k in ("reviewer","scope") if proof.get(k) and str(proof[k]).strip()}


def render(report):
    def esc(s):
        return html.escape(str(s))
    out = ['<!doctype html><html lang="en"><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           '<title>Results review</title><style>body{margin:4% auto;padding:0 4%;max-width:1080px;',
           'font:16px/1.5 system-ui;color:#173543;overflow-wrap:anywhere}h1{margin:0}article{padding:12px;',
           'border-top:1px solid #c2d2d5;break-inside:avoid}article.review,article.open{background:#fff0de;',
           'border-left:5px solid #b5511e}p{margin:.5em 0}small{color:#38545e}</style><main>',
           '<h1>Results review · ' + esc(VERSION) + '</h1>',
           '<p>' + esc(report["scope"]) + '</p>',
           '<p><strong>' + esc(report["decision"]) + '</strong></p>']
    for k in ("sha256","reviewer","review_scope","inventory","counts"):
        if k in report:
            val = report[k]
            if isinstance(val, dict):
                val = " · ".join(f"{count} {name}" for name, count in val.items())
            out.append(f'<p><small>{esc(k)} · {esc(val)}</small></p>')
    for row in sorted(report["rows"], key=lambda r: r["status"] not in ("open","review")):
        out.append('<article class="{}"><b>{} · {} · {}</b><p>{}</p></article>'.format(
            *(esc(row[k]) for k in ("status","where","test","status","detail"))))
    return "".join(out) + "</main></html>"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("draft", type=Path, nargs="?", help="DOCX, TXT or MD for screening")
    ap.add_argument("--ledger", type=Path, help="Independently transcribed JSON evidence")
    ap.add_argument("--final", action="store_true", help="Also require review notes tied to the draft")
    ap.add_argument("--preflight", action="store_true", help="Check this skill's local files only")
    ap.add_argument("--html", type=Path, help="Write to a new private report")
    args = ap.parse_args()
    if args.preflight:
        require(not any((args.draft, args.ledger, args.final, args.html)), "Use --preflight alone")
        report = check_install(Path(__file__).resolve().parents[1])
        print(json.dumps(report, indent=2))
        return int(bool(report["missing"]))
    require(args.draft or args.ledger, "Supply a draft or --ledger")
    rows, record, inventory = [], {}, {}
    report = dict(version=VERSION, mode="final" if args.final else "screen",
                  scope="Checks cover recognised patterns and supplied records only. Header denominators "
                        "are tentative. Verify the original data, eligibility, images, calculations and "
                        "source coverage independently. Review notes are self-reported. No clearance is implied.")
    if args.ledger:
        require(args.ledger.stat().st_size <= MAX, "Record too large")
        record = json.loads(args.ledger.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
                            parse_float=Decimal, parse_constant=lambda v: number(v))
        require(isinstance(record, dict), "Invalid ledger")
    denominators = record.get("row_denominators", {})
    require(isinstance(denominators, dict) and (not denominators or args.draft),
            "Row denominators need a draft and cell locations")
    if args.draft:
        digest = hashlib.sha256()
        with args.draft.open("rb") as f:
            for chunk in iter(lambda: f.read(1024*1024), b""):
                digest.update(chunk)
        report["sha256"] = digest.hexdigest()
        if denominators:
            proof = record.get("final")
            if not isinstance(proof, dict) or proof.get("sha256") != report["sha256"]:
                rows.append(item("Draft", "row denominators", "open",
                                 "Stale or missing file digest. Used header assumptions only."))
                denominators = {}
        inventory["text_blocks"] = screen(args.draft, rows, denominators)
        inventory["pattern_checks"] = len(rows)
        if not rows:
            rows.append(item("Draft", "coverage", "open" if not args.ledger else "limited",
                             "No recognised text patterns. Inspect the source and record results explicitly."))
    if args.ledger:
        inventory.update(reconcile(record, rows))
    if args.final:
        require(args.draft and args.ledger, "--final requires both draft and --ledger")
        proof = final_review(record, report.get("sha256"), rows)
        report.update(reviewer=proof.get("reviewer", ""), review_scope=proof.get("scope", ""))
    counts = Counter(row["status"] for row in rows)
    needs_review = bool(counts["open"] + counts["review"])
    decision = ("Review required" if needs_review else
                "No discrepancies detected in the checks performed")
    report.update(inventory=inventory, counts=counts, decision=decision, rows=rows)
    if args.html:
        with args.html.open("x", encoding="utf-8") as f:
            f.write(render(report))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return int(needs_review)


if __name__ == "__main__":
    try:
        with localcontext() as ctx:
            ctx.prec = 360
            sys.exit(main())
    except (ValueError, TypeError, OSError, KeyError, ArithmeticError, ET.ParseError,
            zipfile.BadZipFile, RuntimeError, LookupError) as exc:
        print(f"Cannot run review: {exc}", file=sys.stderr)
        sys.exit(2)
