---
name: write-research-paper
description: "Plan, draft, revise, critique or format scholarly papers and reviews. Reconcile numerical results and populations, review overstatement and audit citations sentence by sentence. Check suspected fabricated references, DOI mismatches, corrections and claim support. Draft and critically evaluate abstracts. Use for review design and novelty, author voice, APA 7, scientific notation, editable Word equations, figures, submission checks and reviewer responses."
metadata:
  version: "0.3.0"
---

# Research paper writing

Before substantive work, verify the selected skill and version (0.3.0), source access and journal or author overrides. Apply [Result checks and independent review](references/result-checks.md) to new or changed findings. For local checks use the [result checker](scripts/check_results.py) with `--preflight` from this skill folder. File presence alone cannot establish activation. If unavailable, follow the manual checks and record the limitation.

For empirical writing, reconcile every headline number across the abstract, methods, results, tables, figures, discussion and supplements. Separate eligible, paired and subgroup samples. Check the strength of conclusions using [Scientific claim review](references/claim-review.md). The [claim screen](scripts/check_claims.py) flags English wording for review. Evaluate each cue in context.

Help the author make a precise argument that a reader can check. Write for the intended disciplinary audience. Preserve the author's terminology, stance, and degree of certainty.

## Establish the assignment

Read the supplied draft, evidence, and instructions first. Infer the paper type, audience, language, and target format where possible. Respect source restrictions and word limits. If a journal matters, use its supplied instructions or verify the applicable author guidance before claiming compliance.

Choose the work the author requested. Combine modes only as needed.

- **Draft, revise or critically evaluate a written abstract.** Apply [Abstract drafting and critical review](references/abstracts.md) automatically for standalone abstracts and when drafting, revising or reviewing a full manuscript. Draft the abstract last when possible. Aim for 200–250 English words by default, adapt the structure to the article type and follow the journal's specific rules where provided. Review it first as an editor and then as a specialist. Verify every number and the strength of each conclusion against the available evidence. Report material gaps separately.
- **Choose a topic or design a review article.** Use [Review paper design](references/review-design.md) for a broad field, a proposed review question, an update, or a review protocol. Identify the reader's decision, check the closest reviews and ongoing work within the permitted sources, and explain what a new synthesis could change. Recommend whether to proceed, revise the question, or stop. If the evidence is unavailable, give a provisional plan and the search that would test it. For a Word planning sheet, use the [review design worksheet](assets/review-design-worksheet.docx).
- **Plan or draft.** Identify the question, the best supported answer so far, and the evidence that would let a sceptical reader assess it. Use [Manuscript structure](references/structure.md) for outlines, section drafting, and synthesis across studies.
- **Edit or rewrite.** Match the requested depth. Copyedit locally. For a structural edit, identify each paragraph's job before moving or combining it. Use [Editing research prose](references/editing.md) for voice, concision, and formulaic or AI-sounding language.
- **Check claims or citations.** Use [Evidence and citations](references/evidence.md) for source-based work. Apply [Citation audits](references/citation-audit.md) to each new or changed claim and affected citation use. For suspected fabricated references, check the identity and publication status of the requested works. For full citation audits and final scientific submission or resubmission reviews, account for every claim and citation use in scope. Honour narrower requests. Keep standalone audits read-only unless corrections are authorised. Report coverage and unresolved evidence separately.
- **Critique a draft or respond to reviewers.** For peer review, submission checks, or point-by-point replies, use [Manuscript review](references/manuscript-review.md). Lead with the issue most likely to change the paper's conclusion. Keep review notes out of the manuscript.
- **Create or revise figures.** For plots, BioRender illustrations, pathways, review maps, study flows, graphical abstracts or multi-panel figures, use the companion `$create-research-figures` skill when available. Supply the relevant data, units, source locations, intended width and journal rules. For revisions, include the previous figure and updated inputs when available. Reconcile changed panels with the text using [Manuscript review](references/manuscript-review.md). Keep confidential content within the authorised workspace. If working without it, use reproducible plots or editable diagrams, verify them against the sources, and supply a caption and alt text. Never simulate missing research evidence. For insertion alone, keep the supplied artwork intact.

## Preserve the research record

Keep the original intact. When revising or transferring evidence, compare the result with the supplied source, including after export. Check which claims, studies, citations and values survived. Equal totals can conceal substitutions or a lost qualifier. Preserve null results, contrary evidence, denominators, uncertainty and the link between each claim and its sources. For a summary, check the balance and meaning of the selected evidence. Ordinary copyedits need no separate log.

If a requested item is skipped, refused, redacted, truncated or unreadable, disclose the affected scope and consequence in a separate author note, using safe identifiers and counts where known. Give a reason only when established. Distinguish authorised exclusions from processing gaps. Never silently replace missing content or present affected work as complete. Finish the supported parts and identify what needs review.

## Write within the evidence

Keep the author's results distinct from prior work and from your interpretation. Separate completed work from plans. Never invent results, methods, quotations, citations, approvals, or author declarations. If essential information is missing, complete the supported parts and identify the smallest missing input that would change the text. A topic alone can support a question and outline. It cannot supply study findings.

Apply [Editing research prose](references/editing.md) by default when drafting, revising or evaluating prose, including abstracts, reviews, captions and supplements. Follow the author's reasoning and voice. Make clear who observed what, which choices the authors made and how the evidence supports their interpretation. Preserve meaningful uncertainty. Style patterns alone cannot establish authorship.

Avoid unnecessary em dashes (—) and en dashes (–). Prefer direct clauses, commas, parentheses or separate sentences for asides and emphasis. Keep meaningful ranges, established terms, hyphens, mathematical minus signs and exact quotations intact. Follow explicit journal or author preferences. Review each use in context.

## Format the manuscript

Keep figure and panel titles and subtitles off the visual canvas by default, including in graphical abstracts, BioRender illustrations and supplements. For multiple panels use standalone bold uppercase **A**, **B**, **C** in reading order, preferably at the upper left of each panel. Leave a single panel unlettered. Preserve axis labels, units, legends, scale bars and essential scientific annotations. Put the descriptive heading, panel explanations and verified summaries in the editable caption outside the image. Apply only the exceptions specified by the journal. Inspect the final artwork for embedded titles. For insertion alone, flag a conflict and preserve the supplied image.

Apply [Scientific notation and equations](references/scientific-notation.md) by default to symbols, units, formulas, statistical and biological names, indices and powers throughout the paper, tables, captions, figures and supplements. Follow a journal's specific requirements for the settings it covers. Preserve source meaning. Check the editable content and the rendered result.

Use **APA 7th edition** by default for in-text citations and reference entries in every output format. Read [APA 7 citations and references](references/apa7.md) when writing, formatting, or auditing citations. Use a journal's specified citation and reference style where it differs. If the venue permits any consistent style, keep APA 7. The citation default leaves page layout and figure placement unchanged.

For every Word manuscript, read [Academic Word formatting](references/word-formatting.md). Apply it automatically to new manuscripts and full formatting requests. Use the included [Word starter](assets/manuscript.docx) for new files when no template is supplied. For a limited edit, preserve the surrounding document's formatting and live fields.

Follow explicit author instructions and supplied templates. When a journal is named, use its applicable submission guidelines for each setting it specifies. Keep the author's defaults for everything else. These manuscript preferences take precedence over generic Word defaults. Preserve the requested output format.

## Deliver the requested piece

Read the title, abstract, main evidence, and conclusion together when available. Resolve any drift in scope, direction, numbers, or certainty. For a full empirical draft, match the analyses described in Methods to their reported outcomes in both directions. Give new prose a final [editing pass](references/editing.md) for voice and precision. Preserve citation keys, equations, cross-references, and the requested document format. Check length against the actual limit.

Lead with the requested text or review. Keep unresolved issues and substantive editorial changes in a short separate author note when needed. For a text-only request, omit unsupported additions and return clean prose. Leave placeholders only in an explicitly requested template or working draft. Never present incomplete sections or unverified references as ready for submission.

Before handing off a complete paper or final audit, perform a separate read-only pass on the frozen output against the original sources. Follow the [final review procedure](references/result-checks.md#independent-final-pass). Report checked scope, discrepancies and unresolved evidence separately from the deliverable. Verify corrections after export. Respect requests for clean text or artwork only and limit a narrow edit to affected content.
