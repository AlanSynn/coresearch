# Coresearch

One short text that every coding agent I use shares, and a few skills for what a model cannot know by itself.

- [`host/core.md`](host/core.md) is the text. Claude Code, Codex, pi, opencode and Antigravity's `agy` read this same
  file through a link, so an edit reaches all of them at once.
- [`skills/`](skills/) holds [`update-agent-docs`](skills/update-agent-docs/SKILL.md) (bringing what an agent reads
  first in a repository from the old rules to these), [`ncsa`](skills/ncsa/SKILL.md) (GPU runs on NCSA Delta),
  [`disk-archive`](skills/disk-archive/SKILL.md) (verified archives on Dropbox) and
  [`glm-delegate`](skills/glm-delegate/SKILL.md) (bulk reading through GLM). Skills that live in other repositories are
  listed in `~/.config/coresearch/skills.json` as `{"name": "~/directory"}` and linked the same way. Quote a description
  that contains `: `, or pi drops the skill without a word.
- [`host/codex.rules`](host/codex.rules) lets Codex push without asking and makes it ask before a force push or
  `git clean`.

## Install

```bash
python3 scripts/coresearch.py host install --dry-run
python3 scripts/coresearch.py host install
python3 scripts/coresearch.py host check
```

This only makes links. A file that it did not write stays where it is (exit code 2) unless you pass `--replace`, and
whatever a link replaces moves to `~/.local/state/coresearch/backups/`.

## Keep it thin

Add a line to `host/core.md` after the same problem has come up in real work, and remove one that no longer helps.
[`RULES.md`](RULES.md) says what stays out, and [`HYPOTHESIS.md`](HYPOTHESIS.md) why the text is this short.

What one repository needs stays in that repository. When a second one needs the same, it moves here: into `host/core.md`
if it holds for all work, or into a skill if it is about one kind of work.

Up to commit `7889c02` this repository also held research and engineering skills, a live evaluation of the instructions
and their design records; they remain in the history.

MIT licensed.
