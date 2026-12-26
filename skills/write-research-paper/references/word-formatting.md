# Academic Word formatting

## Choose the applicable settings

Use these defaults for new Word research papers and when formatting a complete manuscript. For a new document, work from a copy of the [blank Word starter](../assets/manuscript.docx). It contains editable styles and automatic page numbers. Add the first paragraph with the Title style. If the starter is unavailable, reproduce the settings below.

Follow the author's explicit instructions and any required template. For a named journal, consult the supplied guidance or check the journal's official instructions for the article type and submission stage. Apply each specified requirement and retain the defaults for unspecified settings. For example, a journal that requires double spacing and numbered citations changes those two settings. If guidance cannot be verified, use the known requirements and identify what remains unchecked.

For an audit or review, inspect the supplied document read-only. Report proposed changes separately and skip all file changes, field refreshes and formatting fixes unless authorised. Follow [Citation audits](citation-audit.md) for tracked text and live references. For a local edit, match the surrounding styles and leave unrelated formatting intact. When reformatting an existing paper, preserve citation fields, comments, tracked changes, equations, bookmarks, and cross-references.

## Set up the document

Use Times New Roman and black text throughout. Apply native Word styles so later edits inherit the formatting. Remove theme colours, decorative rules, and direct formatting that conflicts with the chosen styles. Preserve meaningful emphasis and notation.

| Word style or element | Default |
| --- | --- |
| Title | 16 pt, bold, centred |
| Heading 1 | 14 pt, bold, left aligned |
| Heading 2 through Heading 9 | 12 pt at every level, left aligned. Use bold for level 2, bold italic for level 3, and italic for deeper levels. Retain the native outline levels. |
| Normal and Body Text | 12 pt, justified on both sides with the last line left aligned, 0 pt before and 6 pt after each paragraph |
| Line spacing | 1.5 lines throughout, including headings, references, and table text |
| Page setup | A4 (210 × 297 mm), portrait, 1-inch margins on all sides |
| Page numbers | A single centred Word PAGE field at the bottom of every page, starting at 1. Keep headers empty. The page number is the only footer content. |

Justify body paragraphs, including the abstract. Keep captions and reference entries left aligned and follow the separate alignment rules for titles, headings, and tables. Keep headings with the next paragraph and use paragraph spacing for separation. Avoid empty lines between paragraphs. Use heading numbering or continuous line numbering only when requested or required. Include authors, affiliations, an abstract, and keywords where appropriate for the paper. Respect anonymous review requirements.

## Cite sources and format references

Default to [APA 7th edition](apa7.md) for in-text citations and reference entries, including sources in captions and notes. Apply a specified journal style where required. Keep the configured A4 layout, justified body text, and 1.5 spacing unless the author or venue specifies otherwise. Preserve live citation-manager fields. Verify the rendered output against the chosen edition even if a tool labels its style “APA”.

Use Heading 1 for References. Apply the **Bibliography** paragraph style with a 0.5-inch hanging indent. Follow the ordering rules of the chosen citation style. Match every recoverable citation to its entry and check entries against the text.

## Format tables, figures, and symbols

- Use editable Word tables with a white background, descriptive headings, and only the horizontal rules needed to separate the header and frame the data. Use the starter's **Manuscript Table** style with the header row enabled and **Table Text** for cell paragraphs. Avoid vertical gridlines, coloured fills, and banded rows. Align labels left and comparable numbers right or on their decimals. Put units in the headings and repeat header rows across pages.
- Put numbered table titles above tables and figure captions below figures. Use the Caption style and keep each caption with its exhibit. Define abbreviations and symbols in notes where needed. Keep numbering and cross-references consistent after edits.
- Cite each figure in order of first mention. Place the image inline, preserve its aspect ratio, and add meaningful alt text. With the default A4 margins the text width is 159.2 mm. Treat the available width as a limit. Centre a compact figure at its intended print width and let the height follow proportionally. Recompose a crowded figure at the required size. Check the source and placed proportions, including after PDF export. Keep the figure number, title and caption editable outside the image. Disable visible chart titles and subtitles in native Word charts unless required by the journal. Keep axis labels and units. Verify source credits and any reuse requirements for adapted figures.
- Follow [Scientific notation and equations](scientific-notation.md). In all Word text including captions, headings, notes and table cells, use native subscript or superscript formatting on ordinary digits and signs for H₂O, SO₄²⁻, ¹³C and m². A font may lack the Unicode script characters. Use the manuscript font for normal text and a suitable fallback for unsupported symbols. Avoid double shifting a raised or lowered character.

## Typeset editable equations

Use native Word equations (Office Math, OMML) for structured expressions. Build fractions, sums, integrals, grouped indices, roots and matrices with real equation structures. Keep the math font needed for layout. Preserve existing editable equations, bookmarks, fields and reference schemes. Do not leave raw LaTeX, literal caret syntax or screenshot substitutes in a finished Word manuscript.

For new numbered displays, centre the equation with the parenthesised number at the right margin. Use a SEQ Equation field, bookmark the number, and cite it through a REF field. Keep cached numbers in step with the fields. Refresh and check references after reordering. Follow the journal for exceptions. Check fraction bars, limits, scripts, and equation numbers at the actual column width. Break long equations at meaningful operators before reducing type.

### Local Word equation tools

The [Word math helper](../scripts/word_math.py) works with python-docx for new single-column documents. Run Python with the skill's scripts directory on the import path. Supply verified expressions explicitly. This example shows the sample mean.

```python
from word_math import inline, display, reference, symbol, indexed, nary, fraction, overbar
inline(doc.add_paragraph(), 'SO₄²⁻ at 2.5 mg L⁻¹')
x, i, n = [symbol(ch, italic=True) for ch in ('x','i','n')]
total = nary('∑', [i, '=', '1'], n, indexed(x, sub=i))
target = display(doc, [overbar(x), '=', fraction(total, n)], 'Mean')
p = doc.add_paragraph('See Equation ')
reference(p, target)
p.add_run('.')
```

For a definite integral use `nary('∫', lower, upper, body)` with the differential included in the body. Use `matrix([['1','0'],['0','1']])` for a two-row identity matrix. Pass no bookmark key only for an intentionally unnumbered display. Use the template's native workflow for existing numbering, other layouts and special schemes. The checker accepts `--equations N` to compare the count of native math objects with a known total, including inline objects. Inspect the actual equations as well.

## Check the final Word file

For a complete manuscript with figures, use the companion `$create-research-figures` artwork check when available. Compare the embedded image with the approved export at its placed width. In a submission review, also check [captions, callouts, and reference identifiers](manuscript-review.md). Keep technical reports separate from the clean paper.

Inspect the saved styles, automatic page field, citation links, and actual formatting of representative text. Render the final document and inspect all pages. Verify the rendered font where possible. If the renderer substitutes a font, point it to the installed Times New Roman fonts and render again, or disclose the substitution if those fonts are unavailable. Check heading sizes, line spacing, page numbers, symbol rendering, table alignment, caption placement, and page breaks. Fix any issues and check the affected pages again.
