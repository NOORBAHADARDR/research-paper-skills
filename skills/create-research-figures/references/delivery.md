# Export and manuscript integration

## Decide the final size first

Use the journal's requirements for the specific figure type and submission stage. Check width, height, fonts, colour space, file type and resolution at final size. Without a set width, try 85 mm for a simple plot, 100 or 121 mm for several comparisons and up to 156 mm for a dense figure within the default A4 text area. These are starting points. A long timeline or a narrow column of estimates may justify different proportions.

Distinguish a sparse layout from distortion. If the shape matches the source but the figure feels stretched, compare a more compact layout at the same type size. Rebuild axes and label placement, keep the data limits and preserve comparable scales. If the shape changed after export, restore proportional scaling and check circles, text, scale bars and the source frame. Specify one dimension when resizing. When both dimensions are fixed, recompose within the frame. Avoid filling a box by pulling the artwork sideways, trimming evidence or adding large empty margins.

Use a plain background, consistent lettering, and strong contrast. Start with 9–11 pt labels at the intended width, then inspect the result. Match manuscript typography where appropriate. For full APA figure formatting, follow the [APA figure guide](https://apastyle.apa.org/style-grammar-guidelines/tables-figures/figures), including 8–14 pt sans serif text within the artwork. The author's APA 7 citation preference alone does not change the figure layout.

Follow [Scientific notation and equations](scientific-notation.md) across all panels. Enter text and signs in editable layers, even when an illustration service supplies the background. A generated approximation of a formula needs replacement from the source. For complex math keep the typesetting source with the figure. Check the smallest scripts, baselines, charge placement, isotope position, units, statistical italics, minus signs and font substitutions after export. Do not shrink a label to hide a collision.

## Produce the files

- Preserve an editable master such as an SVG with live text, a layered source, or a reproducible plotting script with a documented input schema. Check for unintended identifiers in embedded data, labels, and metadata before sharing.
- For plots or diagrams, prefer vector output where accepted. Supply a PNG for Word by default. A useful starting point for vector-to-raster export is 600 pixels per inch for plots and fine lines. For photographic material, check the actual pixel dimensions against the required size, often at least 300 ppi. Follow the target journal's limits. The [PLOS figure instructions](https://journals.plos.org/plosone/s/figures) illustrate how those limits vary with the artwork.
- Compute the required pixel width by multiplying width in millimetres by ppi, dividing by 25.4, and rounding up. Changing a file's resolution metadata alone cannot restore detail. For composite figures, check each raster component at its placed size.
- Use stable filenames that match the manuscript numbering. Export the requested formats only. If artwork preparation needs journal-specific colour conversion, preserve the original and verify the converted file before claiming compliance.

### Optional SVG renderer

The interval plot and evidence map accept explicit Unicode digits and signs such as CO₂, NH₄⁺ and mg L⁻¹ in labels. They create positioned SVG text spans automatically. Keep numeric data fields numeric. In custom SVGs use [the label helper](../scripts/svg_labels.py) inside a text element with matching numeric font size. For example, `label([('R', True), ('² = 0.81', False)], 12)` sets italic R with a raised 2. Render and inspect every label. A numeric prefix or gene name alone never requests conversion.

Use Node.js with the `sharp` module resolvable, for example through `NODE_PATH`. Run from the skill directory. Supply width in mm, resolution in ppi and optionally the required minimum type in points.

```sh
node scripts/export_svg.cjs Figure1.svg Figure1.png 85 600 8
node scripts/export_svg.cjs Figure1.svg Figure1.tiff 85 600 8
```

The helper takes self-contained vector SVGs with available fonts and makes a white-background sRGB PNG or lossless TIFF. The renderer checks the output frame against the root viewBox and rejects a material mismatch with nonuniform root scaling. Check internal transforms, nested artwork and any margins separately. Use a suitable native exporter for photographs, linked images, transparent backgrounds, other colour spaces, or complex effects. Check the printed dimensions, tick labels, and font rendering. Visually compare exported files with the master.

The type check estimates the physical size of simple, untransformed SVG text with numeric font sizes. It reports the smallest positioned script separately. An explicit minimum applies to both the main type and scripts. With no explicit minimum it warns about small scripts and checks base type against 8 pt or a smaller supported master setting. If shrinking fails, regenerate at the intended width. For paths, transformed text or inherited styles, inspect the actual render. Check the smallest type visually, including any script exceptions specified by the journal.

## Check the file at its placed size

Keep a brief record linking each panel to its analysis and export. Use [Checking a figure set](figure-set.md) to compare revisions, check calibrated bars and reconcile final Word placements. Leave private paths, identifiers and raw observations out of public metadata.

Use [check_artwork.py](../scripts/check_artwork.py) with Python and Pillow from the skill directory. Substitute the actual width and required minimum in these examples. Without a verified threshold, omit `--min-ppi` and report the measured resolution.

```sh
python3 scripts/check_artwork.py Figure1.png --width-mm 85 --min-ppi 600
python3 scripts/check_artwork.py paper.docx --min-ppi 600
```

The checker reads local raster files or embedded main-body Word pictures. It gives image dimensions, file properties, and a content fingerprint. Identical fingerprints confirm that the embedded bytes match the export. If they differ, investigate re-encoding or replacement before drawing conclusions. Word drawing numbers indicate document order and can differ from caption numbers.

Inspect each review flag. The tool uses the stored size of ordinary Word pictures. It flags missing descriptions, unexpected stretching, and insufficient effective resolution. A file tagged 600 dpi can print at 300 ppi if placed at twice its intended width. Where limits differ by figure type, compare each figure with its own threshold. Review charts, vectors, complex crops, groups, external links, and other unsupported artwork manually. A metadata check cannot judge whether alt text is useful, an image was previously upscaled, or a graph represents the evidence accurately.

For an ordinary embedded raster the checker compares the placed width-to-height ratio with the oriented pixel dimensions. It flags a change greater than 1% for review and gives the proportional height at the stored width. A positive percentage indicates a wider shape. The tolerance is a diagnostic choice. A width-only check cannot detect stretching. Verify crops, rotations, groups, tiling and offset fills manually.

Review the final render at the actual size. Check Word mirroring, missing or generic descriptions, readability and orientation even when the embedded image matches the original. If category colours merge in grayscale, add a different marker, line pattern or direct label. Check that this distinction survives reduction and that the legend still matches the marks. For a transparent image check it against its actual page background.

This approach draws on the inspection and reproducibility practices in K-Dense's [scientific visualisation skill](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/scientific-visualization/SKILL.md).

## Integrate and describe

Deliver the caption separately from the graphic. Use one concise heading for the whole figure followed by keyed explanations such as **(A)** and **(B)**. Match the case and order of the visible letters. For a standalone illustration, supply descriptive text alongside the file when useful. Keep alt text available separately.

Number figures in order of first mention. Write a descriptive caption explaining what was measured, the groups and units, panel meanings, and how to read any uncertainty or symbols. Include study counts only for the applicable analysis set. Keep interpretations consistent with the design. Write concise alt text that conveys the main comparison and its material uncertainty. Add a longer text description or data table if a complex figure needs one.

In the author's standard Word manuscript, use an inline image with preserved aspect ratio and an editable caption immediately below it. Keep the image and caption on the same page. Check the first callout, cross-references, and export at final size. For a journal requiring separate files or a different caption layout, follow that specification. For a full APA figure, put the bold number and italic title above the image, with explanatory notes below.

Attribute adapted or reproduced material in the caption or note as appropriate. Use APA 7 for citations and references unless the journal or author specifies another style. Verify the original source, applicable credits, and any required permissions. Preserve required provenance and disclosure statements.
