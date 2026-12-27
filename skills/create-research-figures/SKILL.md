---
name: create-research-figures
description: "Plan, create, revise and audit research figures. Use for BioRender illustrations, FigSmith reviews, pathways, graphical abstracts, review maps and frameworks, PRISMA diagrams, plots, scientific notation and formulas in labels, journal panels, scale bars, panel evidence, denominator and export comparisons, accessibility, captions and Word artwork."
metadata:
  version: "0.3.0"
---

# Research figures

Before substantive work, verify the selected skill and version (0.3.0), source access and journal or author overrides. Apply [Result checks and independent review](references/result-checks.md) to new or changed findings. For local checks use the [result checker](scripts/check_results.py) with `--preflight` from this skill folder. File presence alone cannot establish activation. If unavailable, follow the manual checks and record the limitation.

Map each quantitative panel to its source, sample, comparator, unit, uncertainty and repeated manuscript claims. Recompute flow totals only after confirming the exclusion rules. Apply the same evidence standard to the caption and alt text. Keep observed data separate from causal or equivalence claims.

Start with the question the reader should be able to answer. Inspect the supplied data, manuscript text, existing figures, and target journal instructions. Respect the author's scope, figure numbering, and output format. Check the journal's official artwork instructions when submission compliance matters. Apply its requirements to the settings it specifies.

Use [Journal composition](references/journals.md) before choosing the canvas, including for Nature, Science and Cell. Distinguish a style request from verified compliance. Check permissions, confidentiality and the venue's AI policy before using external services or generative illustration.

## Account for what reaches the figure

Before transforming supplied material, identify the expected panels, series, groups or evidence cells from the source and requested scope. Keep the original intact. Compare the final rendering with that independent list and check the values, units, denominators, uncertainty and missingness within each item. Matching totals or agreement between a figure and its own caption can hide a substitution. Check the effect of filters, joins, grouping, axis limits and export on what readers see.

For quantitative figures, follow [Panel evidence and visibility](references/panel-evidence.md). Carry each analysis population, counting unit and comparator through the plot and manuscript. Re-read the proof independently. Check overlapping marks, clipped intervals and subgroup labels at the smallest intended size. The [local panel checker](scripts/check_panel_evidence.py) compares source records with separately observed marks and optional measured bounds.

Keep a short record of material exclusions or combinations and their reasons. If a requested element is skipped, refused, redacted, truncated or unreadable, identify the gap and consequence using safe labels and counts where known. Avoid guessing the cause or filling a gap with zero. Deliver the supported parts, mark affected comparisons incomplete and flag what needs review separately from the caption. Disclose scientifically relevant exclusions in the figure or caption as appropriate.

## Keep titles outside the artwork

By default, put no visible figure title, panel title or subtitle on the canvas. Apply this to plots, diagrams, review figures, graphical abstracts, BioRender work and supplements. Give multiple panels standalone bold uppercase letters **A**, **B**, **C** in reading order, preferably aligned at the upper left of each panel. Leave a single panel unlettered. Keep labels needed to read the data, including axes, units, legends, scale bars and scientific annotations.

Put the figure number, descriptive heading, panel explanations and verified summary statements in the separate caption. Reclaim unused title space. Follow the target journal for each setting it specifies. A requirement for lowercase letters or an external title does not introduce on-canvas headings. Inspect the rendered artwork before delivery.

## Choose and build the figure

- **BioRender and molecular pathways.** Follow [BioRender and pathway illustrations](references/biorender.md) for template or file search, Leo drafting, requested revisions, molecular notation, provenance and publication rights. Use the connected tools when appropriate. Keep quantitative panels in plotting software.
- **Review papers.** Use [Review figures](references/review-figures.md) to choose an evidence map, comparison matrix, conceptual framework or study flow. Identify the study behind each count and the evidence behind each connection.
- **Plots.** Read [Plotting research data](references/plots.md). Identify the original values, analysis population, units, and meaning of uncertainty before drawing. Generate marks and labels from the actual numbers with plotting code or a charting tool. Keep the code or editable chart. For point estimates with supplied intervals, the bundled [interval plot script](scripts/interval_plot.py) can create an editable SVG from CSV.
- **Diagrams and graphical abstracts.** Read [Diagrams and panels](references/diagrams.md). Extract the documented sequence or relationships before drawing. Keep components editable. Distinguish observed results, hypothesised mechanisms, and illustrations. Check that arrows convey only the intended relationships.
- **Composite figures or supplied images.** Use the same [panel guidance](references/diagrams.md) for consistent scales, labels, provenance, and image integrity. Protect the originals. Preserve meaningful details and never create or reconstruct observational evidence with generated imagery.

For panel revisions, source comparisons, scale bars, FigSmith projects or submission audits, use [Checking a figure set](references/figure-set.md). Reconcile the source, drawing, caption and final placement. Report incomplete checks explicitly.

Never invent points, group sizes, uncertainty, significance, scale bars, or experimental images. If a needed value is missing, complete the supported parts and identify the precise gap. A labelled draft layout can be useful when a figure cannot yet be drawn. Keep illustrative data separate from real findings.

## Make the figure usable

Choose proportions from the evidence and final placement. Follow any specified journal or author dimensions. Otherwise start a simple plot at single-column width and give denser comparisons more room. Reflow labels, rearrange panels or split a long sequence before filling the page. Keep images, symbols and text in proportion. Preserve meaningful scales and calibrated geometry. Inspect the whole composition and each panel at the final size, including the actual export or manuscript copy.

Match the manuscript's terminology and voice in captions, legends, annotations and alt text. Say what the reader can see and what the comparison measures. Distinguish the authors' interpretation from observed results. Avoid promotional claims and unnecessary em dashes (—) or en dashes (–) for emphasis or asides. Use direct labels and short sentences. Preserve meaningful ranges, established names, hyphens, minus signs and exact quotations. Apply the journal's specific conventions.

Apply [Scientific notation and equations](references/scientific-notation.md) by default to all relevant figure text, including axes, ticks, legends, labels, insets, captions, graphical abstracts and supplements. Follow the target journal for each convention it specifies. Match the paper's quantities and symbols, keep labels editable and verify the exported notation at final size.

Work at the intended printed size. Use legible labels and redundant cues such as shapes, line styles or direct labels. Check grayscale and colour contrast. Keep source credits outside the artwork unless the journal or licence requires another placement.

Read [Export and manuscript integration](references/delivery.md) for sizing, editable files, Word placement, captions, alt text, and the optional [SVG export helper](scripts/export_svg.cjs). Default to an editable figure and a high-resolution PNG when no format is specified. Supply the actual files when asked to create a figure. A prompt or description alone is sufficient only when that is the requested deliverable.

For BioRender work, deliver the returned preview and editor link when available. Identify outstanding source, export and licence checks. A preview cannot establish editability, publication rights or print resolution.

## Verify before delivery

Use [Scientific and accessibility checks](references/quality.md) for final figures, figure audits and multi-panel work. Trace evidence first, inspect the rendered figure separately, and fix errors before export. Include unresolved limits in a short author note separate from the caption.

For final raster exports or Word manuscripts with embedded figures, use the local [artwork checker](scripts/check_artwork.py) when available. Follow the [delivery guide](references/delivery.md) to check the dimensions and effective resolution at the actual placement. Keep a record of how the plotted values and exported files relate to the original data.

Compare each value, direction, denominator, interval, label, and panel reference with the input. Check the final exported file at print size for clipping, legibility, unit errors, and unexpected substitutions. For a manuscript, check the figure, caption, callout, and reported result together. Flag unresolved conflicts and distinguish a checked draft from artwork verified against a specific journal's requirements.

Before handing off a complete figure or figure set or final audit, perform a separate read-only pass on the frozen output against the original sources. Follow the [final review procedure](references/result-checks.md#independent-final-pass). Report checked scope, discrepancies and unresolved evidence separately from the deliverable. Verify corrections after export. Respect requests for clean text or artwork only and limit a narrow edit to affected content.
