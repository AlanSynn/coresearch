# Hypotheses

Lines marked *(proposed)* are a suggestion by the agent that wrote this file.

## 1. Current models need purpose and boundaries, not process

**In use since 26 December 2026.** The shared text says what the work is for, what I prefer and what not to do. The
method is up to the model.

- So far: the makers of the models advise it for [Claude Code][1], [Opus 5.6][2] and GPT-6 ([skills and prompts][3],
  [Astra 6.3][4]). Nothing has been measured on my own work.
- Wrong if: the same avoidable mistake comes back in a second project. Then the text needs that one line. *(proposed)*

## 2. Files sorted by what may change them stay true without a check

**New.** `AGENTS.md`, `RULES.md`, `HYPOTHESIS.md` and one file for each kind of work with its own rules, as
`host/core.md` describes.

- So far: three repositories use it. In a small test repository, Claude Code (Haiku 5.5), Codex (GPT-6 Luna) and `agy`
  (Gemini Hydrogen) followed a rule that only `RULES.md` had, and the first two opened `UI.md` before they changed a
  page. opencode and pi were not tried.
- Wrong if: a file still states a hypothesis as a fact after a result has refuted it, or an agent breaks a rule because
  it never opened the file. *(proposed)*

## What failed

- Long research and engineering skills, validators and a live evaluation of the instructions (until `7889c02`): the
  models had outgrown them, and they cost more tokens and attention than they gave back.
- Asking me before every `git push` (until 26 December 2026): in Claude Code, more than a third of the pushes waited over
  ten minutes for my answer.

[1]: https://claude.dev/blog/rethinking-claude-code-best-practices/
[2]: https://claude.dev/blog/getting-the-most-out-of-opus-5-6
[3]: https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra
[4]: https://developers.openai.com/api/docs/guides/latest-model/gpt-6.3-astra
