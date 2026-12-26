# Manuscript review and responses

Use the sections relevant to the assignment. Keep unpublished material, reviewer identities, and working notes within the authorised workspace. Search for public rules and records without exposing confidential text. Respect any applicable journal policy on assisted review.

## Test the central conclusion

For any written abstract in scope, apply [Abstract drafting and critical review](abstracts.md). Read the abstract alone for the editor's assessment. Then reconstruct the answer from the underlying evidence for the specialist assessment. If only the abstract is available, separate visible problems from checks that need the manuscript.

Start with the strongest claim a reader might take from the abstract. Name the observation or argument that could refute it. Check that the manuscript addresses the closest competing explanation and that the conclusion survives the most important limitation. For an interpretive paper, test the reading against a plausible rival interpretation and the most difficult passage.

For empirical work, link each outcome to the documented design and analysis. Record the population, group order, time point, unit, analysis version, estimate, interval, and location where relevant. Check both directions.

- For every primary or prespecified analysis, locate its result or the documented reason for omission. Preserve null and adverse findings.
- For each important result, locate its method. Keep exploratory analyses distinct. If the plan is unavailable, leave prespecification unresolved.
- Compare the same result across abstract, body, tables, captions, figures, and supplements. Compare like populations and levels of adjustment. Recalculate simple totals or percentages when the inputs are available.

For example, 240 enrolled students and 230 students with marks can both be correct. Neither count establishes the sample used by an adjusted model. Ask for the model's observation count only if needed. A missing description does not establish that a procedure was omitted.

## Check reporting and submission requirements

For a final scientific submission or resubmission review, run [Citation audits](citation-audit.md) on all supplied components in scope. Carry material unresolved findings and any limits on verification into the readiness decision. For a scoped format check, respect the narrower assignment. Report proposed fixes separately during read-only work.

For a submission check, establish the venue, article type, review stage, and relevant study design. Record the official instructions and date checked, or identify the supplied version. Use the relevant reporting guideline and extensions when applicable. Distinguish requirements from suggestions. Preserve the author's defaults for unspecified settings.

Map each material requirement to the manuscript section, table, figure, or supporting file. Use **reported**, **partial**, **missing**, **not applicable**, or **unverified**. Give the specific missing detail or reason for uncertainty. If only an excerpt is available, keep conclusions within that scope. Avoid a combined quality score.

For a revised figure, compare its source version with the actual export and the manuscript copy. Trace each changed panel to the Results, caption, alt text, in-text references and supplements. If the analysis changed while the figure stayed identical, check whether the plotted values changed before requesting a redraw. Verify any repeated image against its stated purpose. Keep scientific citations separate from artwork credits and confirm required wording in the final file. State which comparisons remain incomplete.

Check word limits, required declarations, anonymous-review rules, supporting files, and consistency with the submission package. Never infer ethics approval, consent, contributor roles, funding, conflicts, data availability, or AI disclosures. Flag each unknown that affects submission.

For an English Word manuscript with references, figures or tables, run the [Word reference checker](../scripts/check_word_refs.py) when available. From the skill directory, use `python3 scripts/check_word_refs.py paper.docx`. Inspect the reported coverage, limitations, candidate matches and field warnings. Check the final Word reading, reference identities and claim support separately. Use the companion figure skill to check placed artwork.

## Give actionable feedback

Inspect the rendered manuscript and separate artwork for visible figure titles, panel headings or subtitles. Confirm that only standalone identifiers occupy the panel heading positions unless verified journal rules specify otherwise. Preserve functional labels, legends, scale bars, essential annotations and non-visible accessibility text. Check for redundant text, clipped labels and unnecessary blank space. For an audit, give the location and proposed caption wording. For a scoped insertion, flag issues without altering the supplied image. If the render is unavailable, report that this check remains open.

The Word check can flag simple first-surname and year mismatches when it recognises both lists. Inspect same-year suffixes, compound names, groups, missing metadata, uncited entries and all linked callouts manually. A visible DOI pointing to a non-DOI destination needs checking against the publisher. An externally linked table may belong to another paper. Check panel letters against both the legend and the actual drawing. A clean report establishes none of these by itself.

For journal selection, check publisher identity, editorial contacts, review model, fees and indexing claims against independent records where available. Use [Think. Check. Submit.](https://thinkchecksubmit.org/journals/) as a checklist. Document what remains unverified. Status of a journal and support for a particular scientific claim require separate checks.

Prioritise issues that change the conclusion, followed by reproducibility gaps and editorial corrections. Give each item a location, observation, consequence, and proportionate repair. A narrower statement may address the problem without another analysis. Mark issues that can be resolved only with author evidence.

For responses to reviewers, retain the editor's and reviewers' numbering. Separate compound requests. For each, identify the concern, give the answer and supporting evidence, and state what changed and where. Quote the revised wording when helpful. If declining a suggestion, explain the scientific reason and any clarification made. Distinguish proposed work from completed revisions. Verify locations against the final version, especially after pagination changes. Keep confidential editor correspondence separate from author-facing comments.

## Further reading

These checks draw on K-Dense's [scientific writing](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/scientific-writing/SKILL.md), [peer review](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/peer-review/SKILL.md), and [venue guidance](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/venue-templates/SKILL.md). Consult the actual journal and reporting standard for requirements.
