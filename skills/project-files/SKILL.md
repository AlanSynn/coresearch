---
name: project-files
description: Sort the documents of an existing repository into the user's layout (AGENTS.md, RULES.md, HYPOTHESIS.md, UI.md, docs/) and delete what is outdated or said elsewhere. Use when the user asks to clean up, split or trim a repository's documents, or to bring them to best practice (문서 정리, 스플릿, 베스트 프랙티스 적용). Not for an edit to one document.
---

# Project files

The shared text describes the layout under "Project files". This is what the repository itself does not show.

## What the user said

`AGENTS.md` is in the user's words, and these are in the session logs. The first command finds what they typed to
Claude Code in the repository NAME, or about it anywhere else. The second finds what they typed to Codex inside the
current directory. Text between `<pasted_content>` tags is not theirs.

```sh
rg -I -g '*.jsonl' '"origin":\{"kind":"human"' ~/.claude/projects | rg -i NAME | jq -r '.timestamp[:16] + " " +
  (.message.content | if type == "string" then . else map(.text? // empty) | join(" ") end)'
rg -l -g '*.jsonl' "\"cwd\":\"$PWD\"" ~/.codex/sessions | xargs jq -r 'select(.payload.role? == "user") |
  select([.payload.internal_chat_message_metadata_passthrough.content_item_kinds[]?] | index("user.text")) |
  .timestamp[:16] + " " + (.payload.content | map(.text? // empty) | join(" "))'
```

A document that they asked for keeps its purpose and its place, however short it gets.

## Who depends on the old files

- Other agents may be at work in the same checkout; `ps` and `lsof -d cwd` show them. Write in a clone, and update the
  checkout with `git pull --ff-only` once it is clean.
- A skill may send agents of other projects to a document (`~/.config/coresearch/skills.json`, and search the
  repositories beside this one). A message or a test in the code may name it, a hash may pin it, and Claude's notes in
  `~/.claude/projects/<path>/memory/` may describe it. Change these together with it.

## Where the layout leaves a choice

- `AGENTS.md` is for those who change the repository. What agents in other projects need in order to use it goes into
  its skill, and a reference such as a file format into `docs/`.
- `RULES.md` gets only what the user decided or what the repository already holds itself to. Show them its lines in
  your report, because only they change it.
- Delete what `--help`, a docstring or another repository already says, fixed defects, finished plans, and how a
  decision came about. Name the last commit that has the old text in the commit message.
- Keep the IDs that are cited elsewhere, and say of each number how it was obtained. A number that the old text does
  not have does not belong in the new one.
