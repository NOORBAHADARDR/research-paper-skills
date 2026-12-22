# Research Paper Skills

Two AI skills for researchers who want to check what a manuscript claims and what its figures show.

**[Download v0.1.1](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.1.1/Research-skills-kit.zip)** · [Set up your app](SETUP.md) · [Cite this project](CITATION.cff) · [Contribute](CONTRIBUTING.md) · **[Leave feedback](https://github.com/NOORBAHADARDR/research-paper-skills/issues/1)**

I’d like to hear from researchers, students and reviewers. Try one of the examples below and leave a comment about the first thing you would keep or change. A sentence or two is enough.

| Skill | What you can ask it to do |
| --- | --- |
| [Write a research paper](skills/write-research-paper/SKILL.md) | Decide whether a review question adds something new. Check an abstract against the results. Revise a paragraph in your voice. Prepare a Word manuscript. |
| [Create research figures](skills/create-research-figures/SKILL.md) | Turn supplied estimates into an editable plot. Plan a review diagram. Check labels, uncertainty, captions and accessibility. |

## Try the same finding two ways

Use the [text guide](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.1.1/Research-workflows.txt) as an attachment in a chat, or install the skills using the [setup guide](SETUP.md). Start with this fictional university study. You can try either prompt on its own.

### 1. Does the abstract overstate the result?

> Follow the research writing guide. Edit this sentence for an abstract and explain the most important correction. “Our randomised study proved that peer workshops reduced late submissions by 33% after adjustment.” Students chose whether to attend. Of 180 attendees, 36 submitted late. Of 180 nonattendees, 54 submitted late. The adjusted risk ratio was 0.86 (95% confidence interval 0.61 to 1.21) for 342 students with complete data.

A useful revision distinguishes the 20% and 30% observed rates from the adjusted estimate. Students chose whether to attend, and the adjusted interval includes 1. A claim of proven benefit goes beyond the evidence. [Read the full before and after example](examples/Abstract-examples.md).

### 2. Can a reader see the uncertainty?

> Follow the research figures guide. Draw an editable interval plot for late submission among workshop attendees versus nonattendees. The adjusted risk ratio is 0.86 with a 95% confidence interval of 0.61 to 1.21. Use a logarithmic axis, show the reference value and supply a separate caption and alt text. If you cannot render the plot, give me reproducible plotting instructions.

![The adjusted risk ratio of 0.86 is below 1, and its 95% confidence interval from 0.61 to 1.21 crosses 1.](examples/workshop.svg)

*Late assignment submission in the fictional cohort.* The dot shows the adjusted estimate for 342 students. The horizontal line shows its 95% confidence interval. The dashed line marks equal risks.

[Source data](examples/workshop.csv) · [Reproduce the figure](SETUP.md#reproduce-the-figure) · [See the plotting code](skills/create-research-figures/scripts/interval_plot.py)

## Working on a paper

Supply the journal’s instructions, the evidence you are allowed to share and a short sample of your own writing if you want the wording to match. The skills use the journal’s requirements where specified. Defaults include APA 7 citations, A4 Word pages and a 200–250 word target for English abstracts. Figure titles and panel descriptions appear in the caption by default.

Start with the [review planning worksheet](skills/write-research-paper/assets/review-design-worksheet.docx) or the [Word manuscript template](skills/write-research-paper/assets/manuscript.docx). The [abstract guide](skills/write-research-paper/references/abstracts.md) explains the editor and specialist checks. The [figure checklist](skills/create-research-figures/references/quality.md) covers evidence, visual accuracy and accessibility.

## Feedback and limitations

This is a public preview. Tools and file support vary by app. Check the output against your own sources, data and journal policies before submission. The examples use fictional data. The skills cannot establish that a claim is true or substitute for expert review.

**[Join the feedback thread](https://github.com/NOORBAHADARDR/research-paper-skills/issues/1)** or [open a separate issue](https://github.com/NOORBAHADARDR/research-paper-skills/issues/new) for a reproducible problem. Tell me which app and skill you tried, what happened and what you would change. Please use invented or public examples. Keep unpublished manuscripts, patient details, peer reviews and credentials out of public comments.

The reference files credit the reporting standards and projects that informed the guidance, including [PRISMA](https://www.prisma-statement.org/), [CONSORT](https://www.consort-spirit.org/), [K-Dense](https://github.com/K-Dense-AI/scientific-agent-skills) and [FigSmith](https://github.com/jameshyojaelee/FigSmith).

## Citation and acknowledgement

Noor Bahadar created Research Paper Skills. If you use these skills in your research, a paper or a course, please cite the version you used. Scholarly citation is voluntary. GitHub’s **Cite this repository** option uses [CITATION.cff](CITATION.cff) to provide APA and BibTeX citations.

> Bahadar, N. (2026). *Research Paper Skills* (Version 0.1.1) [Computer software]. GitHub. [https://github.com/NOORBAHADARDR/research-paper-skills/releases/tag/v0.1.1](https://github.com/NOORBAHADARDR/research-paper-skills/releases/tag/v0.1.1)

## Licence and contributions

You can use, modify and share these skills for academic, educational or commercial purposes under the [Apache License 2.0](LICENSE). When redistributing the project or a derivative, include the licence, retain applicable notices and identify changes in modified files. See [NOTICE](NOTICE) for the project attribution and section 4 of the licence for the full terms. Linked third-party resources remain subject to their own terms.

We welcome corrections, new examples and improvements to both skills. The [contribution guide](CONTRIBUTING.md) explains how to report a problem, test a change and submit a pull request.
