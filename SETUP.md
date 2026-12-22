# Set up Research Paper Skills

[Download the kit](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.1.1/Research-skills-kit.zip) and extract it once. Review the instructions and scripts before using them. Choose one route for your app.

## Try it without installing

Attach [Research-workflows.txt](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.1.1/Research-workflows.txt) to a chat that accepts text files. The same file is in the kit under `ChatGPT/`. In [ChatGPT Projects](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) you can also add it as a project source. Send this instruction with one of the [fictional examples](https://github.com/NOORBAHADARDR/research-paper-skills#try-the-same-finding-two-ways).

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

## Skill uploads

Upload one skill at a time when the app and workspace support this feature. The outer kit contains several packages.

- In [ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt), use the individual ZIP files in `ChatGPT/` if skill uploads are available. You can also download [writing](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.1.1/write-research-paper.zip) and [figures](https://github.com/NOORBAHADARDR/research-paper-skills/releases/download/v0.1.1/create-research-figures.zip) separately.
- In [Gemini Apps](https://support.google.com/gemini/answer/18977944?hl=en), use the individual ZIP files in `Gemini/`. These put `SKILL.md` at the root. If imports are unavailable, try the text guide above.

## Reproduce the figure

With Python 3.10 or later, run this command from the root of the source repository. The demo uses the Python standard library and the bundled label helper. It writes a new SVG in the current directory.

```sh
python3 skills/create-research-figures/scripts/interval_plot.py examples/workshop.csv workshop-demo.svg --axis "Adjusted risk ratio for late submission" --interval "95% CI" --ticks 0.5 0.7 1 1.4 2 --null 1 --measure ratio --log --width-mm 150 --font "Arial, Helvetica, sans-serif"
```

Compare the output with the [example SVG](https://github.com/NOORBAHADARDR/research-paper-skills/blob/main/examples/workshop.svg). The vertical reference line should be at 1. The point should lie to its left, and the interval should cross it. The program plots the values supplied in the CSV. It does not fit a statistical model.

## Optional tools

- The Word equation helper uses `python-docx`. Word and PDF rendering depend on the tools in your environment.
- The raster artwork checks use Pillow. The colour vision previews also use NumPy. The optional SVG renderer uses Node.js and `sharp`.
- BioRender actions require a separately connected account. The kit includes no credentials or BioRender artwork. Check permissions before sending unpublished material to external services.

For an installation problem, [open an issue](https://github.com/NOORBAHADARDR/research-paper-skills/issues/new) with your app, operating system, the step that failed and a redacted error message.
