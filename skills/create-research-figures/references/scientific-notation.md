# Scientific notation and equations

Apply these defaults whenever scientific notation occurs in a manuscript, abstract, table, caption, supplement, figure, axis, legend, graphical abstract or diagram. Include text added to supplied artwork. For an insertion-only request preserve the source and report defects separately. Respect the author's scope, the required journal template and verified rules for each setting. Keep these defaults where the venue is silent. If the instructions cannot be checked, say what remains unverified.

## Preserve meaning before formatting

Identify the quantity, species or entity, unit, precision and source first. Carry one consistent spelling and notation through the paper and artwork. Check signs, case, indices, reference scales and exponents against the source. Leave ambiguous strings such as `CO` versus `Co`, `m` versus `M`, `O` versus `0` and `Fe3+` for a context check. Do not apply a global replacement to identifiers, gene symbols, DOIs, citations, software, code, data or verbatim quotations. Never convert units or change the value to fit a layout.

| Context | Default treatment |
| --- | --- |
| Symbols and numbers | Use α, β, μ, Δ, ±, ≤, ≥, ≈, × and − where their meaning is established. Use a true minus for negatives and subtraction. Separate binary operators with spaces, as in −2.5 ± 0.3. Define what ± represents. Preserve significant zeros. Distinguish the multiplication sign from the variable *x*. |
| Scientific notation | Typeset 1.25 × 10⁻⁶ with the entire signed exponent raised. Preserve the precision of 1.250 × 10⁻⁶. Keep machine-readable inputs unchanged. Preserve a journal's requested exponential form. On a scaled axis, apply the multiplier exactly once. |
| Quantities and units | Italicise quantity variables. Keep unit symbols and prefixes upright, with the source case. Use a nonbreaking space between a value and its unit where possible, as in 25 °C, 8 µm or 0.5 m². Attach plane-angle symbols as in 45°. Prefer mg L⁻¹, kg m⁻² and mmol g⁻¹ in compound units. Use one unambiguous solidus if the venue prefers mg/L. Avoid repeated division without grouping. Preserve the journal or discipline's percent convention. |
| Chemistry | Upright element symbols, baseline coefficients, right subscripts for atom counts and right superscripts for total charge. Examples include H₂O, CO₂, H₂SO₄, CaCO₃, NH₄⁺, Ca²⁺ and SO₄²⁻. Keep the magnitude before the charge sign. Distinguish a superscript charge from a subscript count and an oxidation state. Check nested groups and hydrates against the source. |
| Isotopes | Put mass numbers at upper left as in ¹³C and ¹⁵N. Preserve the δ in δ¹³C. Retain the reported ratio, reference scale, sign, precision and ‰ or % as supplied. Never substitute isotope abundance for a delta value. |
| Reactions | Preserve stoichiometry, states and atom and charge balance. Use → for a net forward reaction, ⇄ for both directions and ⇌ for equilibrium when established. Preserve supplied conditions, labels and the specific meaning of Δ. Do not infer heat, equilibrium, causation or activation from layout. |
| Statistics | Default to italic Latin statistical symbols such as *p*, *n*, *N*, *t*, *F* and *R*², with upright digits, operators and units. Keep Greek statistical symbols upright in APA style, as in χ². Preserve group versus total sample size. Use *n* = 30, *p* = 0.032 or *p* < 0.05 according to the evidence. Preserve exact values and inequalities. Use *p* = .032 when full APA statistical style applies. APA 7 citation formatting alone does not settle journal conventions for statistics. |
| Biology | Italicise genus and species, capitalise the genus and keep the specific epithet lowercase, as in *Homo sapiens*. Keep strain identifiers upright. Verify organism-specific conventions. For human genes use the approved italic symbol, e.g. *TP53*, and distinguish its upright protein symbol TP53. Preserve gene digits at baseline. Do not apply the human convention indiscriminately to other organisms or viruses. |

## Equations and numbering

Define variables, indices, constants and units at first use. Use italic variables and upright function names (sin, log, exp), unit symbols and descriptive subscripts. Keep variable indices italic. Distinguish vectors and matrices consistently with the discipline. Check fractions, roots, grouping, bounds of integrals and sums, differentials, matrix dimensions, index ranges and minus signs against the source. Preserve conditions and dimensional consistency. Flag uncertainty instead of guessing a missing term.

Default to automatic, consecutive, right-aligned parenthesised numbers for displayed manuscript equations. Use live cross-references for every mention. Keep inline expressions and figure labels unnumbered unless required. Preserve existing numbering, appendix schemes and references in scoped edits. For LaTeX use structured math with appropriate delimiters, equation environments, labels and references. Preserve valid source code. For plain text use unambiguous Unicode scripts where available, or explicit grouped text if necessary. In alt text describe ambiguous symbols and powers in words.

## Final check

Compare labels, signs and exponents with the evidence after every conversion. Check captions, tables, abstract, supplemental files and the rendered manuscript at final size. Test any unsupported glyph in the actual output font. Inspect actual superscript and subscript positions, line breaks, equation numbering and cross-references. Resolve discrepancies with the source or flag them. If a check cannot be performed, identify the affected material.

These defaults draw on [NIST unit typography](https://www.nist.gov/pml/special-publication-811/nist-guide-si-chapter-6-rules-and-style-conventions-printing-and-using), [NIST quantity formatting](https://www.nist.gov/pml/special-publication-811/nist-guide-si-chapter-7-rules-and-style-conventions-expressing-values), [IUPAC notation](https://iupac.org/wp-content/uploads/2019/05/IUPAC-GB3-2012-2ndPrinting-PDFsearchable.pdf), [reaction symbols](https://goldbook.iupac.org/terms/view/C01034/1000), [isotope deltas](https://goldbook.iupac.org/terms/view/12551), [APA statistics](https://apastyle.apa.org/instructional-aids/numbers-statistics-guide.pdf), [HGNC guidance](https://hgnc.genenames.org/help/faq/) and [ICZN conventions](https://www.iczn.org/outreach/faqs).

### Local notation check

For a new or revised final file containing scientific notation, run [the read-only checker](../scripts/check_notation.py) on the editable DOCX, SVG or UTF-8 text when available. Check the exported image visually as well. Run from the skill directory. Supply expected expressions from the source, including high-risk items, to catch a missing or flattened script. Choose expectations in the journal's requested form. Omit unrelated examples.

```sh
python3 -B scripts/check_notation.py paper.docx --expect 'SO₄²⁻' --expect '¹³C' --expect 'mg L⁻¹'
python3 -B scripts/check_notation.py panel.svg --expect '1.25 × 10⁻⁶'
```

Exit 0 means no candidates in the checked text, 1 requests inspection and 2 signals a failed run. Inspect each location in context. The checker never changes the file. A legitimate identifier or journal-specific style can trigger a warning. Check a complex equation, an italic distinction and the final appearance manually. The checker cannot infer chemical identity or recognise pixels, outlined text or the semantic correctness of an equation.
