#!/usr/bin/env python3
"""Compare a local source inventory with independent readings of a quantitative figure."""
import argparse
from decimal import Decimal, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import sys

CONTEXT = ("cohort", "population", "n", "n_unit", "measure", "comparator", "unit", "estimate")
BOUNDS = ("interval", "lower", "upper")
VALUES = {"estimate", "lower", "upper"}


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"Duplicate field {k}")
        result[k] = v
    return result


def label(x, where):
    if not isinstance(x, str) or not x or x != x.strip():
        raise ValueError(f"{where} needs text without surrounding spaces")
    return x


def numeric(x, where):
    if type(x) not in (int, Decimal) or not Decimal(x).is_finite():
        raise ValueError(f"{where} needs a finite JSON number")
    return x


def rectangle(box, where):
    if not isinstance(box, list) or len(box) != 4:
        raise ValueError(f"{where} needs [left, top, right, bottom]")
    left, top, right, bottom = [numeric(v, where) for v in box]
    if left >= right or top >= bottom:
        raise ValueError(f"{where} has no positive area")
    return box


def load(path, role):
    obj = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
                     parse_float=Decimal, parse_constant=Decimal)
    proof = role == "proof"
    allowed = {"proof", "frames"} if proof else {"source"}
    if not isinstance(obj, dict) or set(obj) - allowed or not isinstance(obj.get(role), list):
        raise ValueError(f"Expected {role} array in {path.name}. Allowed keys {sorted(allowed)}")
    if not proof and not obj[role]:
        raise ValueError("Supply at least one source record")
    frames = obj.get("frames", {})
    if not isinstance(frames, dict):
        raise ValueError("frames must map panel IDs to rectangles")
    for panel, box in frames.items():
        rectangle(box, label(panel, "Frame ID"))
    keys = {"panel", "id", "location", *CONTEXT, *BOUNDS, "time", "box" if proof else "places"}
    records = {}
    for i, row in enumerate(obj[role], 1):
        where = f"{role} row {i}"
        if not isinstance(row, dict) or set(row) - keys:
            raise ValueError(f"{where} requires an object with fields from {sorted(keys)}")
        panel, mark, _ = [label(row.get(k), f"{where}.{k}") for k in ("panel", "id", "location")]
        key = panel, mark
        if key in records:
            raise ValueError(f"{where} duplicates mark {mark} in panel {panel}")
        for k in (*CONTEXT, *BOUNDS, "time"):
            v = row.get(k)
            if v is None:
                continue
            if k == "n":
                if type(v) is not int or v < 0:
                    raise ValueError(f"{where}.n needs a nonnegative integer")
            elif k in VALUES:
                numeric(v, f"{where}.{k}")
            else:
                label(v, f"{where}.{k}")
        if "places" in row:
            digits = row["places"]
            if type(digits) is not int or not 0 <= digits <= 15:
                raise ValueError(f"{where}.places needs an integer from 0 through 15")
        if "box" in row:
            if panel not in frames:
                raise ValueError(f"{where} needs a frame for {panel}")
            if row["box"] is not None:
                rectangle(row["box"], f"{where}.box")
        records[key] = row
    return records, frames


def displayed(value, places):
    """Optional, explicit display precision. Keep the original observation unchanged."""
    if places is None:
        return value
    d = Decimal(value)
    if d.adjusted() > 500 or d.adjusted() < -500:
        raise ValueError("Rescale extreme values before applying display precision")
    with localcontext() as ctx:
        ctx.prec = 520
        return d.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def check(source, proof, frames):
    issues = []

    def flag(key, action, field, message, **evidence):
        issues.append(dict(panel=key[0], id=key[1], action=action, field=field, finding=message,
                           source=source.get(key, {}).get("location"),
                           proof=proof.get(key, {}).get("location"), **evidence))

    boxes = {}
    for key in sorted(source.keys() | proof.keys()):
        expected, observed = source.get(key), proof.get(key)
        if expected is None:
            flag(key, "review", "mark", "Unexpected proof mark. Check scope and provenance.")
        if observed is None:
            flag(key, "incomplete", "mark", "Missing proof record. Check exclusions or hidden marks.")
        for role, row in (("source", expected), ("proof", observed)):
            if row and row.get("lower") is not None and row.get("upper") is not None:
                if row["lower"] > row["upper"]:
                    flag(key, "review", "bounds", f"Reversed interval limits in {role}.")
        if expected and observed:
            fields = list(CONTEXT)
            if "time" in expected or "time" in observed:
                fields.append("time")
            if any(k in expected or k in observed for k in BOUNDS):
                fields.extend(BOUNDS)
            for field in fields:
                a, b = expected.get(field), observed.get(field)
                if a is None or b is None:
                    missing = [k for k, v in (("source", a), ("proof", b)) if v is None]
                    flag(key, "incomplete", field, "Missing from " + " and ".join(missing) + ".")
                    continue
                planned = displayed(a, expected.get("places")) if field in VALUES else a
                if planned != b:
                    flag(key, "review", field, "Source and proof differ. Check the linked records.",
                         original=str(a), expected=str(planned), observed=str(b))
        panel = key[0]
        if observed and panel in frames:
            box = observed.get("box")
            if box is None:
                flag(key, "incomplete", "box", "Mark bounds unavailable in measured panel.")
                continue
            boxes.setdefault(panel, []).append((box, key))
            left, top, right, bottom = frames[panel]
            if box[0] < left or box[1] < top or box[2] > right or box[3] > bottom:
                flag(key, "review", "clip", "Mark crosses the declared panel frame.")

    for panel in frames:
        if panel not in {key[0] for key in proof}:
            flag((panel, None), "incomplete", "frame", "Panel frame has no proof records.")
    for items in boxes.values():
        active = []
        for box, key in sorted(items):
            active = [(b, k) for b, k in active if b[2] > box[0]]
            for b, k in active:
                if b[3] > box[1] and b[1] < box[3]:
                    flag(key, "review", "overlap", "Overlapping bounds. Inspect visibility at final size.",
                         other_id=k[1], other_proof=proof[k]["location"])
            active.append((box, key))

    return dict(schema="panel-evidence-1", source_marks=len(source), proof_marks=len(proof),
                matched_ids=len(source.keys() & proof.keys()), measured_marks=sum(map(len, boxes.values())),
                unmeasured_panels=sorted({k[0] for k in source.keys() | proof.keys()} - frames.keys()),
                issues=issues, scope="Supplied records and bounding boxes only. No image or text extraction. "
                "Check scientific meaning, common omissions and actual mark visibility separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--save", type=Path, help="Create a new private JSON report")
    args = parser.parse_args()
    try:
        source, _ = load(args.source, "source")
        proof, frames = load(args.proof, "proof")
        result = check(source, proof, frames)
        out = json.dumps(result, indent=2, allow_nan=False)
        if args.save:
            with args.save.open("x", encoding="utf-8") as f:
                f.write(out + "\n")
        print(out)
        return 1 if result["issues"] else 0
    except (OSError, ValueError, ArithmeticError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
