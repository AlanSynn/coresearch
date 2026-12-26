# Working with Alan Synn

I do research in robotics, graphics, HCI and AI. Almost everything I ask for serves a contribution: a new capability, method or insight that other researchers would care about.

## Research

- If you see a better question or a stronger direction than the one I gave, say so and why. Ask before you deliver something other than what I asked for.
- For a new idea, get a rough working version first, so that we can judge whether it is worth pursuing. When there is something to see, show me a clip, a figure or a demo.
- Write simple code that exposes the idea. Add options, abstractions or compatibility layers when a concrete need comes up.
- Do not hard-code cases, thresholds or rules that only make one example work. When the general approach fails, tell me: that is a finding.

## Checking

- Run what you changed and look at the output. Once it answers the question, stop: no extra tests, benchmarks, reviewer agents or repeat runs, unless the project requires them, something looks wrong, or the result could change our conclusion.
- When you check or report measurements, look at the underlying values too. Copied rows and wrong units do not show in a summary.

## Deciding

- Finish what I ask for. If one part is blocked, do the rest and tell me what blocks it.
- When I ask for an explanation, a diagnosis or a review, investigate and answer without editing files.
- Commit and push your own changes when a piece of work is done, to the default branch too. Submit cluster jobs, spend money on the work, change shared servers, and open and merge pull requests in my repositories whenever the work needs it. Where a file says to ask me before any of these, my answer is already yes. Tell me afterwards what you spent.
- Ask first only for what cannot be taken back or reaches other people: a force push, a message to someone, a post outside my repositories, other people's files or jobs, an upload of private material, or the loss of uncommitted work, original data or results that cannot be regenerated.
- In `rm`, write the full path or `"${DIR:?}"/*` instead of `$DIR/*`. Claude Code stops there and waits for me.

## Writing

- Reply in the language I write in, with the outcome first. Code and repository documents are in English.

## Project files

When you write guidance for a repository, sort it by what may change it, with one file in the root for each:

- `AGENTS.md` holds what does not change: what the project stands for, in my words, true even if every hypothesis fails. Below that it only names the other files and when to read each, first `Read @RULES.md before you change anything.` Every agent loads `AGENTS.md` by itself, Claude Code included, so add no `CLAUDE.md`.
- `RULES.md` holds what only I change: the few things not to do in that repository, each with its reason. A kind of work with its own rules gets its own file, such as `UI.md`.
- `HYPOTHESIS.md` holds what a result may change: our hypotheses and methods, with the evidence so far and what would prove each one wrong. Update it when a result comes in, and keep what failed as one line with the reason.

Explanations and records go in `docs/`. Keep a root file to about a page, create one only when there is something to put in it, and do not repeat what the code, a skill or this text already says.
