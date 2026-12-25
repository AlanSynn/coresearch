# Coresearch

One short text that every coding agent I use shares, and a few skills for what a model cannot know by itself.

- [`host/core.md`](host/core.md) is the text. Claude Code, Codex, pi, opencode and Antigravity's `agy` read this same
  file through a link, so an edit reaches all of them at once.
- [`skills/`](skills/) holds [`ncsa`](skills/ncsa/SKILL.md) (GPU runs on NCSA Delta),
  [`disk-archive`](skills/disk-archive/SKILL.md) (verified archives on Dropbox) and
  [`glm-delegate`](skills/glm-delegate/SKILL.md) (bulk reading through GLM). Skills that live in other repositories are
  listed in `~/.config/coresearch/skills.json` as `{"name": "~/directory"}` and linked the same way. Quote a description
  that contains `: `, or pi drops the skill without a word.
- [`host/codex.rules`](host/codex.rules) makes Codex ask before `git push` and `git clean`.

## Install

```bash
python3 scripts/coresearch.py host install --dry-run
python3 scripts/coresearch.py host install
python3 scripts/coresearch.py host check
```

This only makes links. A file that it did not write stays where it is (exit code 2) unless you pass `--replace`, and
whatever a link replaces moves to `~/.local/state/coresearch/backups/`.

## Keep it thin

Current models plan, test and review on their own, and their makers advise removing the standing instructions that made
older models do so ([OpenAI on skills and prompts][1], [GPT-6.3 Astra][2], [Opus 5.6][3]). A line belongs in
`host/core.md` when it says what the work is for, a preference or a boundary that a model cannot infer, and when it is
[concrete enough to check][4]. Add one after the same problem has come up in real work, and remove one that no longer
helps. What a project needs goes into that project's own `AGENTS.md`.

[1]: https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra
[2]: https://developers.openai.com/api/docs/guides/latest-model/gpt-6.3-astra
[3]: https://claude.dev/blog/getting-the-most-out-of-opus-5-6
[4]: https://code.claude.com/docs/en/memory#write-effective-instructions

Up to commit `7889c02` this repository also held research and engineering skills, a live evaluation of the instructions
and their design records; they remain in the history.

MIT licensed.
