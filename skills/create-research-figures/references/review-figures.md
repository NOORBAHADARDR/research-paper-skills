# Review figures

Start from the review question, eligibility rules, extraction table and closest prior synthesis. Identify the distinction the reader needs to see. For a proposal, supply a labelled layout and data requirements. Never fill an apparent gap from memory.

## Select a display

| Question | Display | Check before drawing |
| --- | --- | --- |
| Which combinations were studied? | Evidence map | Use one cell per defined population, intervention, context or outcome combination. Distinguish coverage from quality, direction and effect size. |
| Why might findings differ? | Comparison matrix | Compare study designs, definitions, comparators, follow-up, estimates, uncertainty and limitations on common terms. Keep incompatible metrics separate. |
| What explanation fits the evidence? | Conceptual framework | Separate observations, proposed mechanisms and competing explanations. Label the evidence for each connection and include a boundary case. |
| How were studies selected? | Study flow | Use the appropriate [PRISMA flow template](https://www.prisma-statement.org/prisma-2020-flow-diagram) for the actual review and data sources. |
| How large were comparable estimates? | Forest or interval plot | Use extracted values and intervals with explicit direction. Add weights or a pooled estimate only from an appropriate documented analysis. |

## Prepare the evidence

Link repeated search records to their retained records and related reports to stable study IDs. Check potentially shared cohorts before counting studies. Keep a private link from each cell to its extraction rows, source locations, eligibility decisions and appraisal. Mark contested links as pending. If a study contributes to multiple cells, state that cells overlap and give the distinct total separately when supported.

For a comparison matrix, show the measure, units, time and uncertainty beside the values. A direction-only symbol needs its definition and must preserve inconclusive evidence. Avoid a tally of significant results. For a conceptual figure, use the relationship checks in [BioRender and pathway illustrations](biorender.md) where relevant. Distinguish direct evidence from synthesis-level hypotheses.

For a review flow, reconcile each source stream and stage. Account for removals, screening exclusions, reports sought, reports unavailable, full texts assessed, primary exclusion reasons and included reports. Match included reports to independent studies. If there were 32 exclusions but reasons sum to 31, show the discrepancy in the draft or withhold that part of the figure. Keep the status visible in any standalone draft. Document automation actually used. Never invent a missing reason or an independent screener.

## Specify an evidence map

Use one decision for every row and column combination. Mark unknown cells explicitly. Counts represent distinct studies in the cell. Never convert an unchecked cell to zero.

| Status | Mark | Interpretation |
| --- | --- | --- |
| included | count | At least one linked study contributed to this cell |
| none | 0 | Checked, no eligible study |
| unreported | NR | Relevant studies exist but this information was unreported |
| pending | ? | Assessment or linkage remains incomplete |
| inapplicable | N/A | The comparison does not apply |

Supply an editable map, a legend and an accessible description or table. Keep colours secondary to text and symbols. Identify the unit of analysis, period, search scope and what the map cannot establish. Refer to [Scientific and accessibility checks](quality.md) for verification.

### Local map generation

Use the [evidence map generator](../scripts/evidence_map.py) with Python 3 from the skill directory. Its CSV header is `row,column,status,study_ids`. Provide IDs separated by a vertical bar only for included cells. A repeated ID in one cell counts once. First appearance sets display order. This example is fictional.

```csv
row,column,status,study_ids
Tutorials,Attendance,included,S1|S2
Tutorials,Marks,unreported,
Mentoring,Attendance,pending,
Mentoring,Marks,none,
```

```sh
python3 -B scripts/evidence_map.py grid.csv map.svg --width-mm 121 --font-pt 9 \
  --expected-row Tutorials --expected-row Mentoring \
  --expected-column Attendance --expected-column Marks
```

Without a fixed width the map starts at 85 mm for one or two columns, 100 mm for three, 121 mm for four and 156 mm for more. It allows extra room for headings and adjusts cell height to suit the column width. Check tall maps at the intended placement.

Keep each CSV record on one line. For either axis, repeat its optional flag for every category in scope from the extraction plan. The helper stops on missing or unexpected labels. Without a separate list, an entire missing row or column can escape the grid check.

Check every label and count against the source. For unknown study linkage, keep the affected cells pending. The reported distinct total covers only the IDs supplied in included cells.
