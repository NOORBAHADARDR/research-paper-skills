# Scientific and accessibility checks

Separate checks of the evidence, design and delivered file. For a quick correction, check the affected panel and anything that depends on it. For publication or an audit, keep one row per panel or material claim, with source location and version, figure location, transformation, observation, consequence, status and repair. Use verified, discrepancy, unresolved or inapplicable. Tell the author which files or sources were unavailable. Keep working notes outside clean captions.

## Check scientific meaning

- Read the figure without the manuscript. State the conclusion it appears to support. Compare that with the evidence and with the strongest competing interpretation. Limit claims to the study design and documented uncertainty. Reconcile abstract, Results, table, drawing and legend against the same analysis version.
- Recompute simple totals and plotted positions independently where possible. Check signs, units, reference groups, analysis population, time points and exclusions. Confirm uncertainty type and level. An estimate on the original ratio scale has its equality reference at one, including on a log axis. A difference or a log-transformed ratio on a linear axis has its equality reference at zero.
- Compare each quantitative mark with its printed value. Check missing groups, a hidden or clipped interval, mistaken pooling and overplotting. If a marker obscures an endpoint, separate the point and interval vertically on the same horizontal scale, give the exact limits and explain the convention. Never widen a confidence interval to make it visible.
- For pathways, trace all arrows and state changes against references. For review figures, reconcile the count unit, study overlap and pending cells. For image panels, compare with the original, including crop, orientation, calibration, joins and any processing. If these cannot be verified, mark the precise limitation.
- Flag a result-changing mismatch before visual refinements. Rebuild affected panels from the authoritative version and repeat the check. A source file hash alone cannot confirm the orientation in Word.

## Inspect the final design

Inspect the complete render and each panel for headings, including template banners, subtitles, result summaries next to letters and text embedded in imported images. Check for stray title space, duplicate text and clipped labels. Preserve non-visible SVG title and description metadata, Word alt text and accessible chart names.

For an audit, identify the exact panel, the text to move and its destination or the applicable journal exception. If editing is in scope, fix the editable source and inspect the export again. For insertion alone, retain the original and report the issue. Never crop away data to remove a heading. If the render is unavailable, mark this check unverified. A file or metadata scan cannot confirm the absence of visible titles.

At the smallest intended size, check glyphs, line widths, alignment, collision, margins, reading order, legend, panel labels and source credits. Read all shared variables across the series. Match colours, symbols, arrow endings, abbreviations, units, rounding and axis directions. Compare every panel letter to its caption and the callout. Do not let the same cue indicate measured change in one panel and a hypothesis in another.

## Check accessibility

Use redundant cues such as shape plus direct label, line style, pattern or a printed value. Compare the reference rendering with grayscale, protan, deutan and tritan simulations. Trace the most similar pair in each view. If the distinction fails, change the encoding and repeat. Simulations approximate perception. Inspect the full-size and reduced outputs separately.

As a screen-design check, use the W3C reference levels of [4.5 to 1 for ordinary text](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) and [3 to 1 for essential graphical distinctions](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) against the relevant adjacent colour. Check every relevant background, including fills under text. Journal and web compliance require separate checks. A decorative boundary or a redundant fill may carry no information.

Write alt text explaining the comparison, direction, uncertainty and important exceptions. “Chart” and filenames are inadequate. For complex panels include an [extended description or data table](https://www.w3.org/WAI/tutorials/images/complex/). Do not include private identifiers or infer a result from a decorative illustration.

## Return the result

For an audit, lead with the most important scientific error and the location, evidence and specific repair. For final artwork, include the requested files, caption, alt text and unresolved publication checks. For a significant change identify what was regenerated and verified. Never certify a venue, accessibility or accuracy from a single automated check.

### Local diagnostic previews

Run [the colour vision checker](../scripts/check_accessibility.py) with Python, Pillow and NumPy on a single rendered sRGB PNG. Use a fresh directory. Repeat the text and graphic options for each actual foreground and adjacent colour pair. Replace the demonstration colours with those of the delivered figure.

```sh
python3 -B scripts/check_accessibility.py Figure1.png check-01 --background '#FFFFFF' --text '#172D36' '#FFFFFF' --graphic '#086762' '#FFFFFF'
```

The four diagnostic PNGs are for inspection only. The JSON measures the specified pairs in the original design. Empty contrast results mean no pairs were tested. It uses full-severity linear-light approximations from [Machado, Oliveira and Fernandes](https://doi.org/10.1109/TVCG.2009.113) with the [tabulated coefficients](https://github.com/njsmith/colorspacious/blob/master/colorspacious/cvd.py). Review the previews visually and record what you checked.
