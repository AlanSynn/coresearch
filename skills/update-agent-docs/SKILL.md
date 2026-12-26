---
name: update-agent-docs
description: Update the files an agent reads first in a repository (AGENTS.md, CLAUDE.md, GEMINI.md, README.md and what they point to) from the user's old rules to the current ones. Use when the user asks to update, clean up, split or trim these files, or to apply the new rules or best practice to a repository (문서 정리, 스플릿, 새 규칙 적용, 베스트 프랙티스 적용).
---

# Update what an agent reads first

An agent that enters a repository reads `AGENTS.md`, `CLAUDE.md` or `GEMINI.md`, then `README.md` and what these point
to. In older repositories they follow the user's earlier rules: one long contract with everything in it. Bring them to
the current form, which the user's global instructions describe under "Project files". Do the whole repository in one go
and delete freely, because git keeps the old text.

## From old to new

| In the old files | Now |
|---|---|
| `CLAUDE.md` or `GEMINI.md` that is a copy of `AGENTS.md`, a link to it or the line `@AGENTS.md` | delete it, in subfolders too |
| `CLAUDE.md` or `GEMINI.md` with text of its own | sort that text as below, then delete the file |
| What the project is for | `AGENTS.md`, in the user's words, then the pointers |
| Invariants, boundaries, "never" and "do not" | `RULES.md`: the few that the user decided, each with its reason |
| Goals, priorities, methods, claims and the current state | `HYPOTHESIS.md` if a result can change it; what is out of date goes |
| Palette, wording, interaction and other design contracts | `UI.md`; a long one also keeps its details in `docs/DESIGN.md`, where the design skill impeccable finds it too |
| How an application that people use fits together | `ARCHITECTURE.md`: where each kind of feature goes and what is hard to change today |
| Commands, layout, stack, deployment | delete what `--help`, the code or its configuration shows; the rest goes to `README.md` or `docs/` |
| Plans, audits and verification records of finished work | delete; a document that stays describes what is there now |
| A manual for agents that use the tool from other projects | the repository's skill |
| Verification gates, review rounds, receipts, handoffs, delegation, choice of models, general advice on code, "ask before you push, submit or spend" | delete; keep only the command that checks this project |

## The user's words

The purpose has to be theirs, and it is in the session logs. The first command finds what they typed to Claude Code in
the repository NAME or about it elsewhere, the second what they typed to Codex inside the current directory. Text
between `<pasted_content>` tags is not theirs.

```sh
rg -I -g '*.jsonl' '"origin":\{"kind":"human"' ~/.claude/projects | rg -i NAME | jq -r '.timestamp[:16] + " " +
  (.message.content | if type == "string" then . else map(.text? // empty) | join(" ") end)'
rg -l -g '*.jsonl' "\"cwd\":\"$PWD\"" ~/.codex/sessions | xargs jq -r 'select(.payload.role? == "user") |
  select([.payload.internal_chat_message_metadata_passthrough.content_item_kinds[]?] | index("user.text")) |
  .timestamp[:16] + " " + (.payload.content | map(.text? // empty) | join(" "))'
```

## What else reads the old files

- Another agent may be at work in the same checkout. If `lsof -d cwd` shows one, write in a clone and update the
  checkout with `git pull --ff-only`.
- A skill may send agents of other projects to a file (`~/.config/coresearch/skills.json`), Claude's notes on the
  repository may describe it (`~/.claude/projects/*NAME/memory/`), and a message, a test or a stored hash may name it.
  Change these together with it.
- A test may check that a document contains a certain sentence. Delete it with the sentence. Keep a test that compares a
  document with the code, such as a palette.
- A document that the user asked for recently keeps its purpose and its place, however short it gets.

At the end, name the last commit that has the old text, and show the user the lines of `RULES.md`, because only they
change them.
