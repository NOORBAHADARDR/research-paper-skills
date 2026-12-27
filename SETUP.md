# Set up Research Paper Skills

[Download the kit](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.3.0/Research-skills-kit.zip) and extract it once. Review the instructions and scripts before using them. Choose one route for your app.

## Try it without installing

Attach [Research-workflows.txt](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.3.0/Research-workflows.txt) to a chat that accepts text files. The same file is in the kit under `ChatGPT/`. In [ChatGPT Projects](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) you can also add it as a project source. Send this instruction with one of the [fictional examples](https://github.com/NOORBAHADARDR/research-paper-skills#try-the-same-finding-two-ways).

> Use Research-workflows.txt as the writing and figure guide for this request. Follow the supplied journal instructions. Tell me what you could verify and what still needs checking.

This route supplies the guidance. The local scripts and Word templates are separate.

## Local skills

Copy one or both complete skill folders from `Local/` in the kit, or from `skills/` in the source repository. Choose a single location per app. Back up any custom edits before replacing an older copy.

| App | One project | All projects for this user |
| --- | --- | --- |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `.agents/skills/` | `~/.agents/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `~/.claude/skills/` |
| [Antigravity IDE](https://antigravity.google/docs/skills/) | `.agents/skills/` | `~/.gemini/config/skills/` |

For example, a project installation for Codex has `.agents/skills/write-research-paper/SKILL.md`. Keep the scripts and reference files in that same skill folder. Open a new session and select the skill by name. In Codex, try `$write-research-paper` or `$create-research-figures`. In Claude Code, use `/write-research-paper` or `/create-research-figures`.

### Confirm the active version

In Antigravity, invoke `/write-research-paper` or `/create-research-figures` and inspect the selected skill in the conversation. In any host that exposes the active instructions, confirm the skill name, version 0.3.0, directory and available resources. If you see an older version, check for multiple project and global copies. For a text attachment, state which guide was supplied and which tools are available.

## Skill uploads

Upload one skill at a time when the app and workspace support this feature. The outer kit contains several packages.

- In [ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt), use the individual ZIP files in `ChatGPT/` if skill uploads are available. You can also download [writing](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.3.0/write-research-paper.zip) and [figures](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.3.0/create-research-figures.zip) separately.
- In [Gemini Apps](https://support.google.com/gemini/answer/18977944?hl=en), use the individual ZIP files in `Gemini/`. These put `SKILL.md` at the root. If imports are unavailable, try the text guide above.

## Check results and figures

Try this request after selecting one or both skills.

> Review this draft and its figures without editing them. Identify the skill versions you can inspect and any journal overrides. Trace each headline estimate to the analysis population, denominator, comparator, time and source. Reconcile the abstract, tables, figures, captions and supplementary results. Reopen the exported file in a separate pass. Return a private review report with locations, checks performed and unresolved evidence.

The new offline checks use Python 3.9 or later with its standard library. Run these commands from the root of the source repository. Each skill contains a standalone copy of the result checker.

```sh
python3 skills/write-research-paper/scripts/check_results.py --preflight
python3 skills/create-research-figures/scripts/check_results.py --preflight
python3 skills/write-research-paper/scripts/check_results.py --ledger skills/write-research-paper/assets/results-example.json --html sample-results.html
python3 skills/create-research-figures/scripts/check_panel_evidence.py skills/create-research-figures/assets/panel-source.json skills/create-research-figures/assets/panel-proof.json
```

The first two commands verify the local files. The fictional results record has a population change, an omitted occurrence and an incorrect percentage. The fictional figure changes the sample size and has overlapping marks. These two examples exit 1 on purpose. Exit 0 means the checks performed returned no review flag. Exit 2 means the command could not run. Choose a new HTML filename on each run.

For your own paper, substitute a local file you are permitted to inspect.

```sh
python3 skills/write-research-paper/scripts/check_results.py paper.docx
python3 skills/write-research-paper/scripts/check_claims.py paper.docx --no-excerpts
```

The first command detects some numerical patterns and reports the file fingerprint. The second screens English wording. Neither can decide what the authors meant. Confirm the eligible denominator for each row. See the [results guide](skills/write-research-paper/references/result-checks.md) to prepare the independent source record, record justified denominator differences and run `--final`. The [figure guide](skills/create-research-figures/references/panel-evidence.md) explains how to record the actual exported marks and optional coordinates. Keep private records and reports outside public repositories.

## Try the citation audit

Start with the [fictional audit record](skills/write-research-paper/assets/citation-audit-example.json). The following commands use Python 3.10 or later and the standard library. Run from the root of the source repository. Use a new output filename for each report.

```sh
python3 skills/write-research-paper/scripts/audit_ledger.py skills/write-research-paper/assets/citation-audit-example.json --html workshop-audit.html
```

Open `workshop-audit.html` locally. Search for `higher marks` or `F1`. You should see five claims requiring evidence, with two complete checks, two partial checks and one unchecked claim. Two printed groups account for three citation uses. The ledger counts the supplied decisions. Verify them against the manuscript and original sources.

**For your own paper**, ask the writing skill to create a fresh audit record in the same format. Supply only materials you may share in that environment.

> Perform a read-only citation audit. Check every claim in the supplied text against the permitted sources. Include a linked bibliography, separate identity and evidence decisions, a list of missing material and a restart point. Return the completed JSON record and a searchable report where supported. Leave the source documents untouched.

These optional commands print private results to standard output. Substitute your own local paths.

```sh
python3 skills/write-research-paper/scripts/check_word_refs.py paper.docx
python3 skills/write-research-paper/scripts/check_doi_metadata.py refs.csv --records crossref.json
```

Use a UTF-8 CSV with `id,title,doi` and optional `year,first_author`. Use the first author's family name. Supply a saved Crossref work response or list of records. Only the optional `--online` mode contacts Crossref. Use it in place of `--records crossref.json` only when external lookup is permitted and the DOI column contains public identifiers. Keep private text, results and documents out of GitHub issues.

The DOCX screen checks selected English author–year citations, bracketed numeric ranges, linked notes, temporary EndNote markers, cached fields and revision markup. Verify the intended Word view, automatic numbering, manager links, complex layouts, embedded artwork and separate supplements manually. For a text-only chat, request a table and explicit coverage limits. See [audit guidance](skills/write-research-paper/references/citation-audit.md).

## Compare two audits

Use two records from the same project and retain stable unit and claim IDs. Keep the earlier record intact. To try this with the fictional example, run the following snippet in a Python session from the root of the source repository. It creates a new file with one source check deliberately omitted.

```python
import json
from pathlib import Path

original = Path("skills/write-research-paper/assets/citation-audit-example.json")
revised = json.loads(original.read_text(encoding="utf-8"))
revised["units"][0]["claims"][0]["checks"].pop(1)
with Path("workshop-revised.json").open("x", encoding="utf-8") as handle:
    json.dump(revised, handle, ensure_ascii=False, indent=2)
```

Then run this command in a terminal.

```sh
python3 skills/write-research-paper/scripts/audit_ledger.py workshop-revised.json --compare skills/write-research-paper/assets/citation-audit-example.json --html workshop-changes.html
```

The report should flag the missing link from claim A to Report 5. Six evidence checks became five. The number of claims that appear fully inspected rose from two to three without new evidence. Exit 1 means review the changes. Exit 2 means the comparison failed. Exit 0 indicates a successful check with no differences detected in the compared items. A single-record check cannot tell you what was left out of a revision.

## Reproduce the figure

With Python 3.10 or later, run this command from the root of the source repository. The demo uses the Python standard library and the bundled label helper. It writes a new SVG in the current directory.

```sh
python3 skills/create-research-figures/scripts/interval_plot.py examples/workshop.csv workshop-demo.svg --axis "Adjusted risk ratio for late submission" --interval "95% CI" --ticks 0.5 0.7 1 1.4 2 --null 1 --measure ratio --log --font "Arial, Helvetica, sans-serif"
```

Compare the output with the [example SVG](https://github.com/NOORBAHADARDR/research-paper-skills/blob/main/examples/workshop.svg). The one-row example is 85 mm wide and about 44.2 mm high. The vertical reference line should be at 1. The point should lie to its left, and the interval should cross it. The program plots the values supplied in the CSV. It does not fit a statistical model.

For an explicit placement, supply `--width-mm` and check the finished artwork at that size. Without it, the plot and map helpers choose a width based on the number of series or columns and the space needed for labels. Both expect one CSV record per line.

To check coverage, take the expected items from an independent plan. Repeat `--expected-label` for each interval series, or `--expected-row` and `--expected-column` for an [evidence map](skills/create-research-figures/references/review-figures.md). Missing or unexpected labels stop those exports. For assembled artwork, provide `expected_ids` in the [panel inventory](skills/create-research-figures/references/figure-set.md). For Word, check [placed image proportions](skills/create-research-figures/references/delivery.md). Review the rendered page as well.

## Optional tools

- The Word equation helper uses `python-docx`. Word and PDF rendering depend on the tools in your environment.
- The raster artwork checks use Pillow. The colour vision previews also use NumPy. The optional SVG renderer uses Node.js and `sharp`.
- BioRender actions require a separately connected account. The kit includes no credentials or BioRender artwork. Check permissions before sending unpublished material to external services.

For an installation problem, [open an issue](https://github.com/NOORBAHADARDR/research-paper-skills/issues/new) with your app, operating system, the step that failed and a redacted error message.
