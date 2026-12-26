# Contributing to Research Paper Skills

If a revision changed your meaning, a plot obscured an interval or a setup step was confusing, I’d like to hear about it. A short comment can be as useful as a code change.

## Share feedback

Try the [fictional workshop example](https://github.com/NOORBAHADARDR/research-paper-skills#try-the-same-finding-two-ways) and [leave a comment](https://github.com/NOORBAHADARDR/research-paper-skills/issues/1). Tell us which skill and app you used, what you expected and what happened.

For a reproducible problem, [open a new issue](https://github.com/NOORBAHADARDR/research-paper-skills/issues/new). Include the version or commit, a minimal prompt or command, and the smallest example that demonstrates the problem. Describe the expected result and the observed difference. For a setup problem, include your operating system and the step that failed.

Everything posted here is public. Use fictional inputs or material you have permission to share. Leave out unpublished manuscripts, confidential peer reviews, identifiable participant data, credentials and private links. Check attachments for hidden comments and metadata.

## Propose a change

1. Fork the repository and create a branch from `main`.
2. Make a focused change in the relevant skill or guide. For changes to shared notation rules, check both skills. Keep examples fictional and label them clearly.
3. Test the affected workflow. Include the input and explain how the result changed. State which checks you could run and any limits.
4. Open a pull request against `main`. Explain the problem, the change and the evidence for it. Link the issue if one exists.

## What to check

For changes to the citation or figure tools, run `python3 -B -m unittest discover -s tests -v` from a checkout of the repository. The [offline tests](https://github.com/NOORBAHADARDR/research-paper-skills/tree/main/tests) cover document structure, DOI metadata, report comparison and figure layout. Run with Pillow and Node.js with sharp available for all image checks. Tests that need missing dependencies are marked as skipped. Exercise the corresponding research judgements with fictional evidence as well.

| Change | Useful evidence |
| --- | --- |
| Writing guidance | A short before and after passage. Check attribution, the author's intended meaning, denominators, units and uncertainty against the source. |
| Figures | A small input file, the rendering and its caption or alt text. Check the exported values, scale, reference line and readability at the intended size. You can [reproduce the example plot](https://github.com/NOORBAHADARDR/research-paper-skills/blob/main/SETUP.md#reproduce-the-figure). |
| Journal guidance | A link to the official instructions, article type and date checked. Label journal-specific requirements so they stay separate from project defaults. |
| Scripts or setup | A command that someone else can repeat, the dependencies and the observed result. For input validation, include a failing example as well as a working one. |

## Rights and credit

Only submit material you have the right to contribute. Credit sources, preserve applicable notices and identify any third-party terms. Link to official guidance when a short description will do.

Unless you explicitly state otherwise, contributions intentionally submitted for inclusion are covered by the [Apache License 2.0](LICENSE), as described in section 5. Please flag any different terms before submitting. The [NOTICE](NOTICE) file records project attribution.
