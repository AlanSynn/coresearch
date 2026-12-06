# Prospective amendment after difficulty calibration

The original development cohort produced eight correct exact integer answers in
eight fresh GPT-6.2 Sol `max` calls. This saturated the small calibration sample
and did not establish the requested difficulty near 40% Sol accuracy. The result
does not reveal the accuracy of the untouched original holdout.

The operator therefore suspended the remaining original campaign before opening
any held-out score. The frozen 16-item holdout and 8-item extension are retained,
unexecuted. All eight Sol development submissions and the four Astra submissions
already under way were preserved. The remaining four Astra development requests
and all eight unstarted core development requests were cancelled for this stated
resource-allocation reason. They are not solver failures. The original plan
remains in `session-protocol-20261130.md` rather than being overwritten.

## New fixed comparison

The revised cohort includes every currently public Epoch AI Tier 3 and Tier 4
sample: three Tier 3 and two Tier 4 questions. `frontier-manifest.json` fixes their
source, statements, ordering, licensing and fingerprints. The five problem texts
were frozen before any call on this cohort. No target-model correctness result
selected a problem. The score is a public-sample case comparison, not a private
FrontierMath leaderboard score or a stable estimate of 40% performance.

Run three configurations on all five questions, with independent initial owners:

1. Direct GPT-6.2 Sol `max`.
2. Direct GPT-6.2 Astra `max`, the native host baseline.
3. Core with GPT-6.2 Astra `max` as owner and GPT-6.2 Sol `max` as driver,
   adaptive review, unchanged driver policy `v1`, at most one investigation.

The mathematical task, tool access and nine-minute soft working allowance per
invocation are the same. Extra investigations are additional work and are shown
separately; token counts are unavailable. All actual source task identities and
unaltered answer artifacts are retained. A worker may return an artifact locator
after writing its answer; the sealed answer file is authoritative.

## Verification-prompt experiment

For both Tier 4 questions, branch from the same original core owner submission
into commitment reviews with policies `v1` and `v2`. Each reviewer gets the same
question and full owner submission. Execute an owner continuation only when the
review returns `PROBE`. Reuse an identical already executed review event explicitly
instead of calling it twice. Each different review has its own continuation;
contexts from one review branch must not enter another branch.

This design uses at most 29 new model invocations: 15 initial solves, at most six
additional adaptive calls on the three Tier 3 items, and at most eight calls for
the two verification branches on both Tier 4 items. An identical adaptive Tier 4
review and its continuation are shared with the corresponding commitment arm.
An original owner prefix is counted once in the experiment total and once in
each policy's standalone cost. Report every tested configuration, not the
best-scoring variant selected after seeing gold.

No source-solution-specific hints are added to prompts. In particular, the exact
symbolic grader may distinguish very small terms without telling a solver what
form its answer should have. Automatic nonrecognition is kept separate from a
demonstrably unequal expression. Report all-five and tier-specific outcomes,
paired changes, uncertainty, original proof gaps, additional evidence and observed
resource use. The experiments do not establish novel mathematical discoveries.
