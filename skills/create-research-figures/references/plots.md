# Plotting research data

## Match the comparison to the evidence

Check what one row represents and whether values are individual observations or summaries. Record the analysis set, exclusions, group labels, units, and transformations in the working source. Preserve missingness. Reconcile totals before calculating percentages. Keep independent samples distinct from repeated measurements.

| Question | Useful display | Important check |
| --- | --- | --- |
| How large is the estimated difference? | Point and interval plot | Label the reference group, interval type and level, and adjusted or unadjusted analysis. Use zero for a difference and one for a ratio. |
| How do observations vary? | Dot plot, box plot, or histogram | Show observations only when available and appropriate to share. Define box and whisker conventions. Do not invent distributions from summary statistics. |
| How does a quantity change over time? | Line plot with points at observed times | Use actual elapsed intervals. Preserve gaps and distinguish model predictions from measurements. |
| How do groups compare? | Aligned dots or bars | Start quantitative bars at zero. Keep the denominator visible for percentages. Preserve meaningful category order. |
| Are two measurements related? | Scatterplot with sensible treatment of overlap | Distinguish an observed association from an estimated trend. Show a fitted line only when the analysis supports it. |
| How are patterns distributed across a matrix? | Heat map | Identify the transformation and missing-value colour. Give comparable panels the same limits and place a diverging midpoint at a meaningful reference. |

For specialised displays, use an appropriate analysis output. Survival curves require event and censoring information or supplied curve estimates. A forest plot does not establish a pooled estimate. Draw one only when an appropriate analysis provides it.

## Make the analysis choices visible

Suppress chart titles, subplot headings, subtitles and automatically generated result banners. Keep variable names and units on the axes, category labels, data values, uncertainty keys and necessary annotations. If the only identification of a group, time point or condition is in a heading, retain that information as a direct label or a keyed legend. Preserve meaningful row and column labels in maps and matrices. Close excess space left by removed headings.

Keep a missing value distinct from a measured zero. Record how censoring, detection limits, or omitted observations affect what the reader sees. For a logarithmic axis, count nonpositive observations and resolve their treatment explicitly before plotting. Never hide those observations by adding an arbitrary constant. State the reference and transformation for normalised values. Keep bins and scales comparable across groups. When using jitter, retain original values for the analysis and make the visual displacement reproducible.

## Represent uncertainty correctly

Keep standard deviation, standard error, confidence intervals, credible intervals, and ranges distinct. Preserve asymmetric limits. Never derive a significance marker from visual overlap. If the input says only “error”, clarify the definition or omit the bars and flag the missing information. Avoid a second vertical axis when separate aligned panels would make the comparison clearer.

## Draw an interval plot from CSV

Run the bundled script relative to the skill directory. It uses only Python's standard library. The CSV header must be `label,estimate,lower,upper`. Each row supplies one estimate and its two interval endpoints in the same units. Use unique series labels and explicit ticks spanning all endpoints and the reference value.

```sh
python3 -B scripts/interval_plot.py estimates.csv Figure1.svg --axis "Adjusted difference in marks (points)" --interval "95% CI" --ticks -2 0 2 4 6 --null 0 --measure difference --width-mm 85 --font-pt 9
```

Keep each CSV record on one line. To check the series against an independent analysis plan, repeat `--expected-label` for every label in scope, for example `--expected-label Tutorials --expected-label Mentoring`. Missing or unexpected labels stop generation. Verify the meaning and level of `--interval` against the source. If either limit is unavailable, identify the affected series and missing limit in the draft or author note. Never discard the row silently or substitute zero.

Use `--measure ratio --log --null 1` for positive untransformed ratios on a log axis. For estimates already expressed as log ratios, use a linear axis with `--measure difference --null 0`. Use `--measure other` for a different scientifically justified reference. Specify the measure explicitly because automatic recognition covers only common English labels. Use a custom method when a reference is meaningless or the interval does not contain the point estimate.

Choose the final width at generation time. Without `--width-mm`, the helper starts at 85 mm for one estimate, 100 mm for two, 121 mm for three or four and 156 mm for larger series. It can widen the layout when labels or ticks would collide. A specified width stays fixed. Check tall plots against the available page height and split them into aligned panels if needed. Set `--font "Arial, Helvetica, sans-serif"` and a verified size for a sans serif venue. Check actual font availability. Long labels wrap. If the dot would obscure a limit, the helper offsets the dot above its interval and prints a warning. Keep the exact endpoints and explain the offset in the caption. Check the exported labels before delivery. The program performs no statistical estimation.
