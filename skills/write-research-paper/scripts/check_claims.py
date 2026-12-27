#!/usr/bin/env python3
"""Read-only English claim-strength screen for DOCX and UTF-8 prose. Python 3.9+."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile

from check_word_refs import W, projected, visible_text


# Patterns identify wording for review. A match never decides whether evidence is adequate.
RULES = {
    "causality": (
        r"\b(?:caused?|causes|led to|resulted in|driven by|attributable to|due solely to|"
        r"completely explained by|causal (?:impact|effect|relationship)|"
        r"directly (?:improv\w*|reduc\w*|prevent\w*|mitigat\w*)|prevented|eliminated)\b",
        "Which comparison separates the proposed cause from other changes or confounding?"),
    "equivalence": (
        r"\b(?:no (?:meaningful|relevant|important|practical|material|clinical(?:ly meaningful)?) "
        r"differences?|no differences?|no effect|(?:is|are|was|were|proved|shown to be) "
        r"(?:statistically |clinically )?(?:equivalent|interchangeable|non[- ]?inferior)|"
        r"(?:demonstrat\w*|establish\w*|confirm\w*) (?:equivalence|non[- ]?inferiority)|"
        r"near[- ](?:human|perfect)|indistinguishable from|as effective as|just as good as)\b",
        "Check the effect, interval and decision margin. A large p-value alone cannot establish equivalence."),
    "scope": (
        r"\b(?:always|never|universal(?:ly)?|invariant|regardless of|across all|"
        r"every (?:single )?[\w-]+|all (?:patients|participants|groups|populations|settings)|"
        r"generali[sz]\w* (?:to|across)|perfect (?:accuracy|agreement|performance))\b|"
        r"(?<![\d.])100(?:\.0+)?\s*%",
        "Does the statement retain the actual sample, threshold, uncertainty and unit of analysis?"),
    "logic": (
        r"\b(?:prove[sd]?|proven|proof that|must (?:be|imply|follow)|necessarily|"
        r"if and only if|converse|(?:equation|theorem|lemma|identity|formula) "
        r"(?:\(?[\w.]+\)? )?(?:shows?|establish\w*|demonstrat\w*|impl\w*))\b|⇒|⇔",
        "Distinguish a sufficient condition from a necessary one. Does the argument establish each direction?"),
    "population": (
        r"\b(?:outperform\w*|superior\w*|more effective|greater benefit|largest (?:gain|effect)|"
        r"(?:stronger|larger|smaller|lower|higher) (?:effect|improvement|benefit|error))"
        r"[^.!?;\n]{0,90}?\b(?:among|in|for|on|within)\b|"
        r"\b(?:subgroup|subpopulation|restricted to|especially (?:in|among)|only (?:in|among))\b",
        "Trace the estimate to this subset and denominator. A difference between groups needs a direct comparison."),
    "precision": (
        r"\b(?:halv(?:ed|es|ing)\b|doubled|tripled|cut in half|more than half|"
        r"(?:avoids?|avoided|avoiding|prevents?|preventing) (?:the )?\d+(?:\.\d+)?\s*%)",
        "Recalculate the change. Distinguish group rates, percentage points, relative changes and paired transitions."),
    "support": (
        r"\b(?:unprecedented|groundbreaking|revolutionary|definitive(?:ly)?|conclusive(?:ly)?|"
        r"first (?:ever |known )?(?:study|report|demonstration|analysis) to|"
        r"experts (?:believe|agree)|widely (?:accepted|known)|"
        r"must (?:therefore |always )?(?:use|adopt|verify|enforce|implement)|"
        r"(?:clinical|routine|widespread) (?:use|deployment) requires)\b",
        "What evidence supports priority, consensus or a recommendation beyond the evaluated conditions?"),
}
PATTERNS = {name: re.compile(expr, re.I) for name, (expr, _) in RULES.items()}
# Limit the scope of a qualifying phrase so it cannot silence a later independent claim.
BREAK = re.compile(r"(?:[.!?;:]\s+|,\s+|\b(?:but|yet|however|whereas)\b)", re.I)
QUALIFIER = re.compile(
    r"\b(?:not|cannot|can['’]t|no evidence|no proof|insufficient evidence|unlikely|"
    r"unclear|uncertain|whether|might|may|could|possibly|hypothes\w*|"
    r"failed to|unable to|without|avoid claiming|doesn['’]t|didn['’]t)\b"
    r"(?:[\s-]+\w+){0,4}[\s-]+$", re.I)
COUNTED = re.compile(r" (?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b", re.I)
RATIO = re.compile(r"(?:\b([1-9]\d*)\s*/\s*\1|\bn\s*=\s*[1-9]\d*)[ (,]*$", re.I)
SELECTION = re.compile(r"\b(?:within|inside|on|for|sampled|audited|assessed|screened|included) $", re.I)
REF = re.compile(r"(?:\d+[.)]?\s+)?(?:references|bibliography|literature cited|works cited):?", re.I)
SECTION = re.compile(r"(?:abstract|introduction|background|methods|results|discussion|"
                     r"conclusions?|limitations|appendix|supplement(?:ary material)?)(?:\s+[A-Z0-9])?:?", re.I)


def cues(text, excerpts):
    for name, pattern in PATTERNS.items():
        for match in pattern.finditer(text):
            start, end = match.span()
            lead = BREAK.split(text[max(0, start-100):start])[-1]
            if QUALIFIER.search(lead) or re.match(r"[^.?!]{0,200}\?", text[end:end+201]):
                continue
            if name == "scope":
                wording = match.group().lower()
                if wording == "across all" and COUNTED.match(text, end):
                    continue
                if wording.startswith("every ") and SELECTION.search(lead):
                    continue
                if wording.endswith("%") and RATIO.search(text[max(0, start-32):start]):
                    continue
            item = dict(rule=name, start=start, end=end)
            if excerpts:
                item["phrase"] = match.group()
                item["context"] = text[max(0, start-65):end+70]
            yield item


def paragraphs(path, limits):
    """Return stable locations, paragraph style and text without opening embedded objects."""
    if path.suffix.lower() in (".txt", ".md"):
        for i, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            text = line.strip()
            yield "line:"+str(i), "heading" if text.startswith("#") else "", text
        return
    if path.suffix.lower() != ".docx":
        raise ValueError("Expected .docx, .md or .txt")
    with ZipFile(path) as archive:
        part = "word/document.xml"
        if archive.getinfo(part).file_size > 64 * 1024 * 1024:
            raise ValueError("Document XML exceeds 64 MiB. Screen smaller sections.")
        body = ET.fromstring(archive.read(part)).find(W+"body")
    if body is None:
        raise ValueError("No Word body")
    projected(body, limits)
    if body.find(".//"+W+"instrText") is not None:
        limits.add("Fields use cached text. Inspect live results in the authoring application.")
    if sum(1 for _ in body.iter(W+"p")) != len(body.findall(W+"p")):
        limits.add("Nested paragraphs, including table cells or content controls, require separate review.")
    for i, node in enumerate(body.findall(W+"p"), 1):
        style = node.find(W+"pPr/"+W+"pStyle")
        yield "body:p"+str(i), style.get(W+"val", "") if style is not None else "", visible_text(node)


def screen(path, excerpts=True):
    limits = {"English wording cues only. Check evidence and unflagged claims manually."}
    if path.suffix.lower() == ".docx":
        limits.add("Top-level Word body only. Inspect equations, graphics, notes, headers and other parts separately.")
    section, in_refs = "", False
    counts = Counter(total=0, empty=0, bibliography=0, screened=0)
    findings = []
    for location, style, raw in paragraphs(path, limits):
        counts["total"] += 1
        text = " ".join(raw.split())
        if not text:
            counts["empty"] += 1
            continue
        label = text.strip("# ")
        if REF.fullmatch(label):
            in_refs = True
        elif style.lower().startswith("heading") or SECTION.fullmatch(label):
            section = label
            in_refs = False
        if in_refs or style.lower().startswith("bibliography"):
            counts["bibliography"] += 1
            continue
        counts["screened"] += 1
        matches = sorted(cues(text, excerpts), key=lambda m: m["start"])
        if matches:
            finding = dict(location=location, cues=matches)
            if section and excerpts:
                finding["section"] = section
            findings.append(finding)
    if not counts["screened"]:
        raise ValueError("No eligible prose found. Inspect source coverage.")
    return dict(scope="Local review prompts, not confirmed errors or evidence of authorship.",
                limits=sorted(limits), coverage=dict(counts), flagged_locations=len(findings),
                cue_counts=dict(Counter(m["rule"] for f in findings for m in f["cues"])),
                review_questions={k: q for k, (_, q) in RULES.items()}, findings=findings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, help="Write to a new local JSON file instead of stdout.")
    parser.add_argument("--no-excerpts", action="store_true", help="Omit headings, matched phrases and context.")
    args = parser.parse_args()
    try:
        result = screen(args.source, excerpts=not args.no_excerpts)
        encoded = json.dumps(result, indent=2, ensure_ascii=True)
        if args.output:
            with args.output.open("x", encoding="utf-8") as out:
                out.write(encoded+"\n")
        else:
            print(encoded)
        return int(bool(result["findings"]))
    except (OSError, KeyError, BadZipFile, ET.ParseError, ValueError, RuntimeError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    raise SystemExit(main())
