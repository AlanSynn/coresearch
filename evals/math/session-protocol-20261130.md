# Session experiment protocol, 2026-11-30

This protocol was fixed before looking at any gold-based model score. The problem
selection in `manifest.json` was fixed before any solver call. A completed pilot
submission may exist when this document is committed; it has not been graded.

## Execution surface

The installed Codex App Server advertises GPT-6.2 Astra and Sol, including `max`,
but its account probe is signed out. All live trials in this session therefore
use explicitly assigned, fresh ChatGPT-hosted workers through the `core` mailbox.
They are not authenticated standalone Codex CLI trials. Provider token counts are
unavailable on this surface and remain null. Offline Python and installed
mathematical libraries are allowed. External lookup, source-paper metadata,
reference answers, other runs and nested delegation are excluded. Workspace
isolation is procedural on this shared host.

The operator delivers each exact stored prompt to the requested model and effort,
stores the complete unedited public response, and records the native task identity.
Observed wall work is measured from request preparation to the response file. This
includes host overhead and is not a token or FLOP measurement. Solver requests
receive a nine-minute working allowance. Whole-run dispatch limits are explicit.
Comparisons of reviewed and direct configurations are not compute-matched claims.

## Development

1. Run all eight development items with GPT-6.2 Sol `max` and all eight with
   independent direct GPT-6.2 Astra `max`.
2. Run the eight items with adaptive core: Astra owner, Sol driver, `max`, policy
   `v1`, at most one driver investigation per item. An owner may finish directly.
3. On the preselected odd development IDs 01, 03, 05 and 07, compare commitment
   review prompts `v1` and `v2` from an identical actual owner submission. This is
   a labeled shared-prefix ablation, even when the owner did not request a check.
   The reviewers and any owner continuations are fresh independent calls. If an
   identical actual review already exists, reuse that event explicitly. Do not
   invent another invocation. Shared source identities permit counting the prefix
   once in the experiment total and once in each standalone policy's cost.
4. Seal both review branches before using gold feedback. Record rescue, spoil and
   no-change outcomes and the mathematical checks behind changed answers.

The default final policy is adaptive `v1`. Change to `v2` or commitment review only
if development provides a checked, substantive correction that changes the
submitted answer without an offsetting newly wrong answer. A tie keeps the
cheaper unchanged policy. The four-item ablation is diagnostic, not a population
effect estimate. No held-out answer or score selects a policy.

## Final comparison

Freeze the selected policy and exact prompt digests before grading the 16 primary
items. Compare independent direct Astra against that complete core configuration
on every planned primary item. Report one submitted answer per item and arm,
paired wins/losses, failures, missing results, intervals and measured resources.
The preselected eight-item extension, any repeated trials, and later policy
experiments have separate denominators. No best-of-oracle selection is used.

Sol accuracy is an observed sample estimate, not a preassigned 40% benchmark fact.
This integer slice and short session allowance differ from MathArena's official
full-dataset evaluation. Correct final answers do not establish correct proofs,
unseen training data, or the ability to solve open scientific problems.
