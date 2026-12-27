# Review the strength of scientific claims

Use this pass when drafting or reviewing results, captions, abstracts and conclusions. Apply it to claims introduced by edits, including summaries of prior work. A journal can change presentation. It cannot make the evidence stronger.

## Work backwards from the claim

Read the strongest claim a reader could take away. Find its original result and any cited passage. Compare the exact population, unit of observation, denominator, endpoint, comparator, direction, magnitude, uncertainty and time window. Check whether a qualifier disappears between the table, caption, abstract and conclusion. Check null findings and limitations too. Compare each changed estimate with the source independently of the draft narrative.

| Claim type | Test against the evidence |
| --- | --- |
| Cause or mechanism | Which comparison isolates the proposed cause? If the intervention and selection process changed together, report the observed difference and acknowledge both changes. Keep plausible explanations conditional. |
| Equivalence, noninferiority or absence | Find the decision margin, suitable analysis and interval for the relevant contrast. A large p-value on its own cannot establish equivalence. Similar group means can conceal substantial uncertainty. |
| Universal effect or invariance | Retain the tested conditions, sample size, threshold and uncertainty. Consistent direction across a few settings supports a statement about those settings. Check for a direct comparison before claiming equal effects. |
| Mathematical implication | Write out assumptions and conclusion. Check each direction separately. A sufficient condition can explain an observation without being its only possible cause. Look for a counterexample to the converse. Verify any claim about all observed cases separately against those cases. |
| Subgroup or population | Trace each estimate to the actual subset. Distinguish participants from visits, observations and repeated model runs. Check subgroup membership, the number analysed and prespecification. For effect modification, look for a direct interaction or contrast. |
| Magnitude | Recompute words such as “doubled” from the relevant baseline. Distinguish absolute from relative change, marginal rates from paired transitions, and each group’s interval from uncertainty in the difference. |
| Novelty or recommendation | Find the supporting evidence for priority, consensus or general applicability. Distinguish a protocol choice from a requirement that applies in other settings. |

For example, suppose two fictional classrooms have average scores of 81 and 82 and a difference interval from −7 to +5. A claim that both methods are equally effective needs an appropriate margin and analysis. Report the difference and uncertainty first. A sentence about new learners also needs an estimate from that subgroup.

In the independent final review, record the location, precise claim, source row or passage, decision, minimal correction and residual uncertainty. Keep unresolved questions in the separate review report. Preserve defensible strong claims. If the evidence is unavailable, make the gap visible and avoid supplying a replacement value by inference.

## Optional local screen

From the writing skill directory, run the following command using Python 3.9 or later.

```sh
python3 scripts/check_claims.py draft.docx --output claim-review.json
```

This tool uses the Python standard library and the sibling `check_word_refs.py` file. It reads the source locally. With no output path it prints JSON. It refuses to overwrite an existing file. Keep reports private. Add `--no-excerpts` to omit matched wording, context and headings. Exit 0 means no cues found, 1 means review cues were found and 2 means an input or output error.

- **DOCX** · `body:p12` is the twelfth top-level body paragraph, counting headings, blanks and drawing paragraphs. Table cells do not advance this counter. The script approximates the proposed reading of tracked edits and uses cached field results. Check Word, tables, notes, drawings, equations, embedded content, supplements and rendered output separately.
- **UTF-8 text or Markdown** · `line:12` is the twelfth physical line including blank lines. Review claims split across lines manually.
- **Coverage** · Check the screened, empty and bibliography totals against the input. Recognised English reference headings suspend scanning until the next recognised section. Unusual layouts, hidden text, styles and heading names can affect coverage. Check the reported limits.
- **Locations** · Each flagged location can have several cues. Offsets are zero-based and end-exclusive in text after trimming and collapsing whitespace. A heading is supplied when recognised.
- **Interpretation** · This is an English wording screen. Local qualifications and some scoped counts are suppressed. Questions, quotations, long-distance negation, abbreviations and section breaks can still produce false alarms or missed claims. A cue can be justified. No matches cannot certify a manuscript. The tool does not recalculate results, establish causation, verify a proof, detect authorship or determine source support. Read unflagged claims as well.
