#!/usr/bin/env python3
"""Compare declared local artwork, source versions, scale bars and optional Word placements."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from PIL import Image
from check_artwork import inspect_docx, inspect_pixels


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Repeated JSON field {key}")
        obj[key] = value
    return obj


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def fields(value, allowed, context):
    if not isinstance(value, dict) or set(value) - set(allowed.split()):
        raise ValueError(f"Check {context}. Allowed fields are {allowed}")


def number(value, name, zero=False):
    if (type(value) not in (int, float) or not math.isfinite(value)
            or value < 0 or (not zero and value == 0)):
        raise ValueError(f"Check numeric value for {name}")
    return value


def local(base, name):
    if not isinstance(name, str) or not name.strip() or Path(name).is_absolute():
        raise ValueError("Use local relative filenames inside the inventory directory")
    path = (base / name).resolve()
    if not path.is_relative_to(base):
        raise ValueError("File is outside the inventory directory")
    return path


def fingerprint(path):
    if not path.is_file() or not path.stat().st_size:
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def scale(bar, result, width, raster_px, flag):
    fields(bar, "label um_per_px measured_px tolerance_px length_um", "scale_bar")
    needed = [k for k in ("label", "um_per_px", "measured_px") if bar.get(k) is None]
    if needed:
        flag("incomplete", "Supply " + ", ".join(needed) + " for the horizontal bar")
    recorded = number(bar["length_um"], "length_um") if "length_um" in bar else None
    step = number(bar["um_per_px"], "um_per_px") if "um_per_px" not in needed else None
    measured = number(bar["measured_px"], "measured_px") if "measured_px" not in needed else None
    tol = number(bar.get("tolerance_px", 0), "tolerance_px", zero=True)
    if measured and tol >= measured:
        raise ValueError("Tolerance must be smaller than the measured length")
    if "label" in needed:
        return
    label = re.fullmatch(r"(\d+(?:\.\d+)?|\.\d+)\s*(nm|µm|μm|um|mm)", str(bar["label"]).strip())
    if not label:
        raise ValueError("Use a numeric bar label with nm, µm, um or mm")
    factor = {"nm": .001, "µm": 1, "μm": 1, "um": 1, "mm": 1000}[label[2]]
    stated = number(float(label[1]) * factor, "label")
    result["bar"] = dict(label_um=stated, recorded_um=recorded, measured_px=measured,
                         um_per_px=step, tolerance_px=tol)
    if recorded and not math.isclose(recorded, stated):
        flag("correct", "Recorded length and supplied label disagree after unit conversion")
    if not step:
        return
    expected = number(stated / step, "expected length")
    result["bar"]["expected_px"] = expected
    if measured:
        result["bar"]["measured_um"] = number(step * measured, "measured length")
        if abs(measured - expected) > tol + 1e-9:
            flag("correct", "Bar label disagrees with the independently measured length and calibration")
    if raster_px is None:
        flag("incomplete", "Check the calibrated pixel frame against the actual panel")
    else:
        if max(measured or 0, expected) > raster_px + 1e-9:
            flag("correct", "Horizontal bar exceeds the raster width")
        if width:
            result["bar"]["expected_print_mm"] = number(expected * width / raster_px, "print length")


def check(args):
    base = args.inventory.resolve().parent
    spec = read(args.inventory)
    fields(spec, "panels expected_ids caption_ids word", "inventory")
    panels = spec.get("panels")
    if not isinstance(panels, list) or not panels:
        raise ValueError("Supply at least one panel")
    rows, issues, seen, placements = {}, [], {}, {}
    prior = {}
    if args.compare:
        old = read(args.compare)
        if (not isinstance(old, dict) or old.get("schema") != "figure-set-1"
                or not isinstance(old.get("panels"), dict) or not old["panels"]):
            raise ValueError("Use a previous figure set report for comparison")
        prior = old["panels"]
        if any(not isinstance(v, dict) or not {"sha256", "source_sha256", "settings_sha256"} <= v.keys()
               for v in prior.values()):
            raise ValueError("Previous report lacks comparison fields")

    def issue(level, where, message):
        issues.append(dict(action=level, location=where, finding=message))

    if "word" in spec:
        word = local(base, spec["word"])
        if word.is_file():
            limits = {p["drawing"]: number(p["min_ppi"], "min_ppi") for p in panels
                      if isinstance(p, dict) and type(p.get("drawing")) is int and "min_ppi" in p}
            placements = {r["drawing"]: r for r in inspect_docx(word, None, limits)}
        if not placements:
            issue("incomplete", "Word", "No main-body drawings available for comparison")

    mapped = set()
    for panel in panels:
        fields(panel, "id file sources width_mm min_ppi scale_bar drawing", "panel")
        key = panel.get("id")
        if not isinstance(key, str) or not key.strip() or key != key.strip() or key in rows:
            raise ValueError("Use distinct, nonempty panel IDs with no surrounding spaces")

        def flag(action, why):
            issue(action, key, why)

        path = local(base, panel.get("file"))
        files = panel.get("sources", [])
        if not isinstance(files, list):
            raise ValueError("Provide sources as a list of local filenames")
        sources = [local(base, s) for s in files]
        if path in sources or len(set(sources)) != len(sources):
            raise ValueError("List each distinct input once, separately from its export")
        hashes = [fingerprint(s) for s in sources]
        if not hashes:
            flag("incomplete", "No source files supplied")
        for i, digest in enumerate(hashes, 1):
            if not digest:
                flag("incomplete", f"Source {i} missing or empty")
        settings = json.dumps(panel, sort_keys=True, allow_nan=False).encode()
        digest = fingerprint(path)
        row = dict(sha256=digest, source_sha256=hashes,
                   settings_sha256=hashlib.sha256(settings).hexdigest())
        rows[key] = row
        if not digest:
            flag("incomplete", "Export missing or empty")
        elif digest in seen:
            flag("review", f"Same file bytes as {seen[digest]}. Confirm intended reuse")
        else:
            seen[digest] = key

        if prior and key not in prior:
            flag("review", "New panel since the previous report")
        if key in prior:
            before = prior[key]
            if row["settings_sha256"] != before["settings_sha256"]:
                flag("review", "Inventory settings changed. Confirm placement, labels and source mapping")
            if digest and digest != before["sha256"]:
                flag("review", "Export changed. Check the new rendering and all manuscript placements")
            if hashes and all(hashes) and hashes != before["source_sha256"]:
                if digest and digest == before["sha256"]:
                    flag("review", "Inputs changed with unchanged export. Check for an outdated panel")
                else:
                    flag("review", "Inputs changed. Reconcile the result and caption with the new version")

        width = number(panel["width_mm"], "width_mm") if "width_mm" in panel else None
        minimum = number(panel["min_ppi"], "min_ppi") if "min_ppi" in panel else None
        pixel_width = None
        if digest and path.suffix.lower() in (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"):
            try:
                info, flags = inspect_pixels(path.read_bytes(), (width, None) if width else None, minimum)
                row["pixels"] = info["pixels"]
                if info.get("orientation_swaps_axes"):
                    flag("review", "Orientation swaps axes. Confirm the axis used for calibration")
                else:
                    pixel_width = info["pixels"][0]
                if width:
                    row["effective_ppi"] = info["effective_ppi"]
                for msg in flags:
                    flag("correct", msg)
            except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
                flag("incomplete", "Raster could not be inspected")
        elif digest:
            row["inspection"] = "File fingerprint only"
            if minimum or width:
                flag("incomplete", "Inspect dimensions and any raster content in the native format")
        if minimum and not width and "drawing" not in panel:
            flag("incomplete", "Provide a placement width for the resolution check")
        if "scale_bar" in panel:
            scale(panel["scale_bar"], row, width, pixel_width, flag)

        if "drawing" in panel:
            n = panel["drawing"]
            if type(n) is not int or n < 1 or n in mapped:
                raise ValueError("Map each whole Word drawing once using its positive document-order number")
            mapped.add(n)
            placed = placements.get(n)
            if not placed or not placed.get("sha256"):
                flag("incomplete", f"Word drawing {n} unavailable or unsupported")
                continue
            row["drawing"] = n
            row["embedded_sha256"] = placed["sha256"]
            if digest and digest != placed["sha256"]:
                flag("review", f"Word drawing {n} differs from the export. Check replacement or re-encoding")
            for msg in placed["review"]:
                if msg == "Below requested resolution at placed size":
                    flag("correct", f"Word drawing {n} falls below the supplied resolution")
                else:
                    flag("review", f"Word drawing {n}. {msg}")
            if "effective_ppi" not in placed:
                flag("incomplete", "Verify transformed Word placement manually")
            else:
                row["word_ppi"] = placed["effective_ppi"]
                row["word_mm"] = placed["placed_mm"]
                if width and abs(width - row["word_mm"][0]) > .01:
                    flag("review", "Word width differs from intended width by more than 0.01 mm")

    for key in sorted(prior.keys() - rows.keys()):
        issue("review", key, "Previously listed panel is absent")
    if prior.keys() == rows.keys() and list(prior) != list(rows):
        issue("review", "Panels", "Panel order differs from the previous report")
    expected = spec.get("expected_ids")
    if "expected_ids" in spec:
        if (not isinstance(expected, list) or not expected
                or any(not isinstance(i, str) or not i or i != i.strip() for i in expected)
                or len(set(expected)) != len(expected)):
            raise ValueError("Use a nonempty array of distinct expected_ids with no surrounding spaces")
        planned = set(expected)
        for key in sorted(planned - rows.keys()):
            issue("correct", key, "Expected panel missing from panel list")
        for key in sorted(rows.keys() - planned):
            issue("review", key, "Panel outside the supplied expected IDs. Confirm scope")
        if planned == rows.keys() and expected != list(rows):
            issue("review", "Panels", "Panel order differs from the supplied plan")
    if args.compare and old.get("expected_ids") and expected != old["expected_ids"]:
        if expected is None:
            issue("incomplete", "Panels", "Earlier report checked expected IDs. This one does not")
        else:
            issue("review", "Panels", "Expected IDs or their order changed. Confirm scope")
    if args.compare and old.get("caption_list_checked") and "caption_ids" not in spec:
        issue("incomplete", "Caption", "Earlier report included a caption comparison. This one does not")
    if "caption_ids" in spec:
        refs = spec["caption_ids"]
        if not isinstance(refs, list) or not all(isinstance(i, str) and i.strip() for i in refs):
            raise ValueError("Use an array of IDs transcribed from the caption")
        if len(set(refs)) != len(refs):
            issue("review", "Caption", "Repeated panel ID in supplied caption list. Check the references")
        elif set(refs) == rows.keys() and refs != list(rows):
            issue("review", "Caption", "Caption order differs from the panel list")
        for key in sorted(set(refs) ^ rows.keys()):
            issue("correct", key, "Missing from supplied caption list" if key in rows else "Missing from panel list")
    if "word" in spec and not mapped:
        issue("incomplete", "Word", "No drawing numbers supplied")
    return dict(schema="figure-set-1", panels=rows, issues=issues, expected_ids=expected,
                caption_list_checked="caption_ids" in spec, compared=bool(prior),
                unmapped_word_drawings=sorted(placements.keys() - mapped),
                scope="Declared files and mappings only. Exact bytes, no search for crops or similar images. "
                      "Calibration and text are supplied. Inspect sources, rights and rendered output separately.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--compare", type=Path, help="Earlier JSON report from this checker")
    parser.add_argument("--save", type=Path, help="Save the report to a new file only")
    args = parser.parse_args()
    try:
        result = check(args)
        out = json.dumps(result, indent=2, allow_nan=False)
        if args.save:
            with args.save.open("x", encoding="utf8") as f:
                f.write(out + "\n")
        print(out)
        sys.exit(1 if result["issues"] else 0)
    except (OSError, KeyError, ValueError, OverflowError, ParseError, BadZipFile, RuntimeError) as exc:
        parser.error(str(exc))
