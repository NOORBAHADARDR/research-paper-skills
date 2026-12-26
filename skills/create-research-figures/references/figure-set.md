# Checking a figure set

Use this for linked sources, multi-panel revisions, calibrated imagery, supplied FigSmith projects or a submission audit. For a single routine edit, check the affected element and its dependencies.

## Track what can change the result

Give each panel a stable identifier. Keep a private record linking that ID to the question it answers, evidence location and version, analysis or transformation, editable master, final export and manuscript location. Record the intended width and any verified limits. A plate assembled from several plots needs both the original panels and the assembled file. Reuse the existing research log where possible.

For borrowed components record the creator, original asset ID or URL, applicable terms or permission evidence, required wording and modifications. Keep illustration credits separate from the scientific references. If credit is required, check where it survives in the final submission, including an export that drops embedded metadata. Preserve third-party notices and remove private working details from public files. Follow the [BioRender workflow](biorender.md) for its specific exports.

## Inspect the drawing and the final page

- Keep each panel, plot series or map cell together in a named group with editable text. After interchange, reopen a copy and check that labels, arrows, groups, fonts and embedded imagery survived. A vector extension alone cannot establish editability.
- Record the IDs actually visible on the artwork and independently extract the IDs in the caption. Expand ranges. Reconcile missing, repeated, reordered or case-mismatched labels with in-text references. Avoid renumbering that changes which result the text describes.
- At the smallest intended placement, inspect crowded labels, clipped ink, thin lines, connector crossings, glyph substitution and units such as µm, nm and minus signs. Verify common legend meanings across panels, including uncertainty and missing values. Check the final exported file and the rendered manuscript page separately.
- For repeated images, inspect original files and locations. Reuse can be intentional, such as a shared control identified in the caption. An exact file match is a reason to check. A difference can reflect re-encoding. These observations cannot establish misconduct or rule out crops, rotations or partial reuse.

## Verify a horizontal scale bar

Use a documented calibration for the displayed image plane and axis. Record the original dimensions, crop and any resampling. For a cropped region resampled horizontally, multiply its source µm per pixel by the cropped pixel width divided by the exported image-region width in pixels. Exclude surrounding labels and margins. Print resolution cannot supply this calibration.

Convert the visible label to µm. Divide by the calibrated µm per pixel to get expected pixels. Measure the rendered bar independently in that same image frame. Compare the label and measured length with the source record. For example, a 0.2 µm bar labelled 200 nm should span 200 pixels at 0.001 µm per pixel. A label of 0.2 nm would be wrong by a factor of 1,000. Check existing bars before adding one. If calibration or the frame is uncertain, flag the missing evidence and leave the bar unresolved.

## Handle revisions

Compare against a reviewed earlier version. When an input changes and the export stays identical, determine whether the change affected the analysis. Rebuild affected artwork and reconcile the Results, captions, alt text, supplements and Word copy. Preserve the original. Recheck the final version after any repair, including a change to width or format. Classify each finding as a correction, a question for review or an incomplete check. State the scope when there are no findings. Avoid a combined score.

## When FigSmith is supplied

Use an available and authorised FigSmith installation for native work. Preserve the original project, linked inputs and credits. Inspect the actual version and available tools. For a requested audit, select the exact export target and read findings, warnings and incomplete checks even if the process succeeds. The [reviewed CLI](https://github.com/jameshyojaelee/FigSmith/blob/751b66c845f6bde7451896213f7948b900dc8167/crates/figsmith-cli/src/cli.rs#L518-L595) can modify files with `--fix`. Use read-only inspection first. Make requested revisions on a copy, then compare and inspect the export. Do not change host configuration or initiate external services to inspect a figure. If native tools are unavailable, identify what can be checked from the supplied project, exports or screenshots. Report unavailable checks.

### Local file comparison

Run [the figure set checker](../scripts/check_figure_set.py) with Python 3.10+ and Pillow in the skill directory. Prepare a private JSON inventory from available files, using relative paths under the inventory directory. Use one entry per standalone export or whole drawing. Use a separate inventory for subpanels in a flattened plate. This fictional example illustrates the fields.

```json
{
  "expected_ids": ["1A", "1B"],
  "caption_ids": ["1A", "1B"],
  "word": "paper.docx",
  "panels": [
    {"id": "1A", "file": "plot.png", "sources": ["data.csv", "plot.svg"],
     "width_mm": 85, "min_ppi": 600, "drawing": 1},
    {"id": "1B", "file": "image.png", "sources": ["original.tif"],
     "width_mm": 82, "drawing": 2,
     "scale_bar": {"length_um": 0.2, "label": "200 nm", "um_per_px": 0.001,
                   "measured_px": 200, "tolerance_px": 0.5}}
  ]
}
```

For the panels in scope, take optional `expected_ids` from the manuscript plan or approved source in reading order. List the observed panels in artwork order and transcribe `caption_ids` separately. This catches a panel missing from both artwork and caption. Review order changes before renumbering. Without an independent list or baseline, a shared omission can pass.

Omit optional checks that do not apply. Use Word drawing order from [the artwork checker](../scripts/check_artwork.py) and map whole pictures only. Omit unsupported resolution thresholds. For calibrated imagery supply the observed label, independently measured horizontal bar length in pixels and calibration for this raster. Use an empty scale_bar object when evidence is missing. The optional length_um is a separately recorded source length. Tolerance defaults to zero pixels. Set it only with a measurement rationale. Verify anisotropic, transformed or composite images manually.

```sh
python3 -B scripts/check_figure_set.py project/panels.json --save project/first.json
python3 -B scripts/check_figure_set.py project/panels.json --compare project/first.json --save project/revised.json
```

Use fresh report filenames. Exit 0 means no findings within declared checks, 1 means inspect findings, 2 means the run failed. Compare only with the intended baseline. Source order and settings changes are visible. Undeclared files, omitted panels, actual image labels, credit terms and scientific meaning need independent review. Only supported rasters receive pixel inspection. A vector or document can be tracked by its file fingerprint. The checker performs no optical recognition or similarity search. Keep reports private.
