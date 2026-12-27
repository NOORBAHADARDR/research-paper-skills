# Research Paper Skills

Two AI skills for researchers who want to check what a manuscript claims, what its sources support and what its figures show. [Setup instructions](SETUP.md) cover ChatGPT, Codex, Gemini, Antigravity and Claude Code. Available tools vary by platform.

**[Download v0.3.0](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.3.0/Research-skills-kit.zip)** · [Set up your app](SETUP.md) · [Cite this project](CITATION.cff) · [Contribute](CONTRIBUTING.md) · **[Leave feedback](https://github.com/NOORBAHADARDR/research-paper-skills/issues/1)**

I’d like to hear from researchers, students and reviewers. Try one of the examples below and leave a comment about the first thing you would keep or change. A sentence or two is enough.

| Skill | What you can ask it to do |
| --- | --- |
| [Write a research paper](skills/write-research-paper/SKILL.md) | Design a review, draft a paper, test the strength of claims, audit citations and reconcile results in Word. |
| [Create research figures](skills/create-research-figures/SKILL.md) | Build editable plots and diagrams. Check the data, intervals, labels and visible marks against the source. |

## New in v0.3.0

A figure says 80 students. The analysis includes 62 who returned for follow-up. The mean is correct, but whose result is it? Both skills now check whether the population, units and comparison survive the move from an analysis to a paper.

- **Check the active instructions.** Identify the selected skill, version and journal overrides. A local file check helps detect missing resources. Confirm the actual invocation in the app.
- **Reconcile results.** Screen printed fractions and percentages. Check exclusions, paired estimates, denominators, changes and missing occurrences against an independent [results record](skills/write-research-paper/references/result-checks.md). Preserve the source when a value is uncertain.
- **Question the conclusion.** The [claim review](skills/write-research-paper/references/claim-review.md) flags language about causation, equivalence, subgroups, mathematical proofs and universal effects for a reader to assess.
- **Inspect the exported figure.** Compare [panel evidence](skills/create-research-figures/references/panel-evidence.md) with the intended cohort, point estimates and intervals. Supply measured bounds to flag overlapping or clipped marks.
- **Run a separate final review.** Reopen the frozen output against the original sources. A private report records what was checked, what changed and what remains open. A file fingerprint flags a review tied to an earlier draft.

**[Try the offline checks](SETUP.md#check-results-and-figures)** with fictional data. The supplied examples intentionally produce review findings. Only explicit patterns can be scanned directly. The other checks require a source record and independent observations. No helper reads meaning from an image or verifies that an app activated a skill.

### Earlier safeguards retained

A revised audit can look more complete even when a check has disappeared. In the fictional example below, two claims cite the same two reports. Remove the link between the first claim and the unread report. The number of claims and citation uses stays the same, yet the first claim now appears fully checked.

- **Compare citation audits.** See which claims, values, source links and earlier findings changed or disappeared. Review the differences against the manuscript. [Try the comparison](SETUP.md#compare-two-audits).
- **Check what reached the figure.** Compare panels, plotted groups and evidence map categories with an independent plan. Report missing or altered material and explain intentional exclusions. A missing panel can escape notice if the caption omits it too.
- **Fit the figure to the evidence.** Simple plots start at single-column width. Denser plots can use more space. The Word checker flags changes in image proportions and suggests the height that preserves the original shape. [See the example](#2-can-a-reader-see-the-uncertainty).

These checks depend on the supplied sources. Two versions can share the same omission. Always compare the final output with the original evidence.

## Citation audits

Can a genuine paper be the wrong citation? A real DOI can point to a different paper, and a correctly identified paper can support just one clause of a sentence. The [citation audit guide](skills/write-research-paper/references/citation-audit.md) checks each use and records which evidence was actually inspected.

| What you need | What to ask for |
| --- | --- |
| Check for invented references | Match identifiers to publication records, check corrections and retractions, and explain unresolved identities. |
| Revise a paragraph | Recheck changed claims and other passages affected by the same reference. |
| Prepare for submission | Audit sentences, tables, figures, notes and supplements. Return a searchable record, linked bibliography and unresolved issues. |

**Try this with fictional evidence.**

> Audit this sentence without editing it. “Workshop attendees submitted earlier and received higher marks [4–5].” Report 4 measured submission times only and found earlier submissions among attendees. Report 5 is available only as a catalogue record. Use only this information. Which claim can stand, what did you check and what is still needed?

Report 4 supports the timing comparison. The marks claim remains unverified. A missing report tells us nothing about the direction of the effect. [Run a larger example](SETUP.md#try-the-citation-audit) with the [fictional audit record](skills/write-research-paper/assets/citation-audit-example.json) to see the difference between a supported claim and complete inspection.

Standalone audits are read-only by default. The optional tools screen Word files, compare DOI metadata and turn recorded judgements into a filterable HTML report. They work locally by default. Online DOI lookup is opt-in. Live EndNote regeneration, source interpretation and submission decisions require separate checks.

## Try the same finding two ways

Use the [text guide](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.3.0/Research-workflows.txt) as an attachment in a chat, or install the skills using the [setup guide](SETUP.md). Start with this fictional university study. You can try either prompt on its own.

### 1. Does the abstract overstate the result?

> Follow the research writing guide. Edit this sentence for an abstract and explain the most important correction. “Our randomised study proved that peer workshops reduced late submissions by 33% after adjustment.” Students chose whether to attend. Of 180 attendees, 36 submitted late. Of 180 nonattendees, 54 submitted late. The adjusted risk ratio was 0.86 (95% confidence interval 0.61 to 1.21) for 342 students with complete data.

A useful revision distinguishes the 20% and 30% observed rates from the adjusted estimate. Students chose whether to attend, and the adjusted interval includes 1. A claim of proven benefit goes beyond the evidence. [Read the full before and after example](examples/Abstract-examples.md).

### 2. Can a reader see the uncertainty?

> Follow the research figures guide. Draw a compact, editable interval plot for late submission among workshop attendees versus nonattendees. The adjusted risk ratio is 0.86 with a 95% confidence interval of 0.61 to 1.21. Use a logarithmic axis, show the reference value and supply a separate caption and alt text. If you cannot render the plot, give me reproducible plotting instructions.

![The adjusted risk ratio of 0.86 is below 1, and its 95% confidence interval from 0.61 to 1.21 crosses 1.](examples/workshop.svg)

*Late assignment submission in the fictional cohort.* The dot shows the adjusted estimate for 342 students. The horizontal line shows its 95% confidence interval. The dashed line marks equal risks.

[Source data](examples/workshop.csv) · [Reproduce the figure](SETUP.md#reproduce-the-figure) · [See the plotting code](skills/create-research-figures/scripts/interval_plot.py)

## Working on a paper

Supply the journal’s instructions, the evidence you are allowed to share and a short sample of your own writing if you want the wording to match. The skills use the journal’s requirements where specified. Defaults include APA 7 citations, A4 Word pages and a 200–250 word target for English abstracts. Figure titles and panel descriptions appear in the caption by default.

Start with the [review planning worksheet](skills/write-research-paper/assets/review-design-worksheet.docx) or the [Word manuscript template](skills/write-research-paper/assets/manuscript.docx). The [abstract guide](skills/write-research-paper/references/abstracts.md) explains the editor and specialist checks. The [figure checklist](skills/create-research-figures/references/quality.md) covers evidence, visual accuracy and accessibility.

## Test the tools

Use the [setup guide](SETUP.md) for the optional dependencies and worked examples. From the root of the source repository run `python3 -B -m unittest discover -s tests` to run the [test suite](https://github.com/NOORBAHADARDR/research-paper-skills/tree/v0.3.0/tests). Check the summary for optional skips. Compare your download against the [release checksums](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.3.0/SHA256SUMS.txt).

## Feedback and limitations

This is a public preview. Tools and file support vary by app. Check the output against your own sources, data and journal policies before submission. The examples use fictional data. The skills cannot establish that a claim is true or substitute for expert review.

**[Join the feedback thread](https://github.com/NOORBAHADARDR/research-paper-skills/issues/1)** or [open a separate issue](https://github.com/NOORBAHADARDR/research-paper-skills/issues/new) for a reproducible problem. Tell me which app and skill you tried, what happened and what you would change. Please use invented or public examples. Keep unpublished manuscripts, patient details, peer reviews and credentials out of public comments.

The reference files credit the reporting standards and projects that informed the guidance, including [PRISMA](https://www.prisma-statement.org/), [CONSORT](https://www.consort-spirit.org/), [K-Dense](https://github.com/K-Dense-AI/scientific-agent-skills) and [FigSmith](https://github.com/jameshyojaelee/FigSmith).

## Citation and acknowledgement

Noor Bahadar created Research Paper Skills. If you use these skills in your research, a paper or a course, please cite the version you used. Scholarly citation is voluntary. GitHub’s **Cite this repository** option uses [CITATION.cff](CITATION.cff) to provide APA and BibTeX citations.

> Bahadar, N. (2026). *Research Paper Skills* (Version 0.3.0) [Computer software]. GitHub. [https://github.com/NOORBAHADARDR/research-paper-skills/releases/tag/v0.3.0](https://github.com/NOORBAHADARDR/research-paper-skills/releases/tag/v0.3.0)

## Licence and contributions

You can use, modify and share these skills for academic, educational or commercial purposes under the [Apache License 2.0](LICENSE). When redistributing the project or a derivative, include the licence, retain applicable notices and identify changes in modified files. See [NOTICE](NOTICE) for the project attribution and section 4 of the licence for the full terms. Linked third-party resources remain subject to their own terms.

We welcome corrections, new examples and improvements to both skills. The [contribution guide](CONTRIBUTING.md) explains how to report a problem, test a change and submit a pull request.
