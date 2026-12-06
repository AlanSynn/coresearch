# Expanded live campaign, checkpoint 03

This is an ongoing session experiment. The frozen registry contains **185 task IDs and 370 planned primary task-arm outcomes**. At this checkpoint, **36 task pairs are closed**, accounting for 72 initial task-arm submissions. Four driver calls and two owner continuations were also executed; one continuation produced no timely response. Twenty-six main host invocations are sealed; multi-task batches are not independent model samples. Two additional standalone diagnostics are sealed. Subsequent planned and active packets must not be counted as completed experiments.

A prospective Astra-max design review reallocates the next work to all 117 finite primary pairs, the eight completed frontier scouts, and three separate one-hour-per-arm frontier pairs. The remaining 60 short Erdős pairs are explicitly `registered_deferred_unattempted` in `deferred-primary.json`. Completing this allocation would close 125/185 primary pairs and cover 127 distinct IDs across protocols. Those are targets, not current completion counts. The main source and all original plans remain unchanged. Four untouched math blocks, b04–b07, also form a fixed 16-item ordinary-Sol-low calibration. Its first block is running; no calibration score is reported here. The three deep pairs are frozen but not yet dispatched at this checkpoint.

## Closed comparisons

| Cohort | Closed / planned tasks | Astra alone | Core v3 | Endpoint |
| --- | ---: | ---: | ---: | --- |
| Integer-answer mathematics | 8 / 49 | 6 / 8 | 5 / 8 | Strict final-integer agreement, not complete proof |
| Exact certificates | 8 / 8 | 8 / 8 | 7 / 8 | Independent exact witness validation |
| Research-harness implementation | 6 / 12 | 6 / 6 | 6 / 6 | Frozen six behavior checks per issue |
| Official Code Jam | 6 / 48 | 6 / 6 | 6 / 6 | All official secret groups for each task |
| Erdos declarations | 8 / 68 | 0 / 8 | 0 / 8 | Complete original target; all eight explicitly unresolved |

Do not pool these endpoints into an overall accuracy. The completed cases do not establish superiority, equivalence, or token efficiency.

The sole strict-integer disagreement, `test-23`, is **not evidence that Astra alone proved a theorem core could not prove**. Both responses find the same two numerical candidates and leave exhaustive certification open. The direct response ends with `FINAL: 2`; core ends with `FINAL: 2 (numerical conjecture)`, which the frozen exact parser rejects. Preserve that primary parser result while also reporting the shared mathematical gap. Code Jam and engineering acceptance are acceptance under their specified tests, not universal correctness guarantees.

On `cert-04`, direct Astra delivered an exact degree-nine equal-power-sum construction and core abstained. The independent certificate evaluator accepts the direct witness. This is a genuine direct-only construction success in the measured setting. The one sample per arm and publicly known mathematical construction leave its cause open.

## Native-alone failure diagnostics

Every dispatched main item receives a paired direct Astra attempt. A separate fresh one-item attempt on `test-13` received 960 observed seconds and no previous response or grading feedback. It still reported only the bounds 2 and 3, leaving the requested limit unresolved. It does not replace either primary outcome. The same registered conditional policy selected `test-19` after both primary responses failed to supply the requested exact integer; that standalone packet is running at this checkpoint. The paired direct success on cert-04 already answers whether a standalone model could solve that core miss, so it does not trigger another selective retry.

The local native Codex preflight remains signed out. Here "Astra alone" means an explicit fresh session-hosted GPT-6.2 Astra max worker without a separate driver. It is not an authenticated native Codex App Server measurement. Provider tokens, cached tokens, internal rounds and dollar cost are unknown.

## A concrete improvement missed by the frozen implementation checks

On `journal-replay`, both original submissions and the frozen reference pass all six primary checks. The core owner requested a durability check. The Sol max driver then reproduced two recoverable I/O failures: a size-limited append altered the journal before raising, and an `fsync` error left an event replayable so that retrying duplicated it. The driver returned PROBE. Astra revised the implementation and documented the additional case where rollback itself fails.

The coordinator independently replayed the same two fault injections against the sealed direct, initial core, reference and revised core sources. In both fault cases, the first three sources changed the file on exception. The revised core source preserved the original bytes; retrying produced sequence 2 and one event copy. It still passes the original six checks. The evidence and exact sources are in `journal-fault-audit/`, and the standalone diagnostic is `evals/expansion/journal_fault_audit.py`.

This is a **post hoc, selected mechanism case**, not two new tasks and not a change to the primary 6/6 scores. It tests recoverable injected errors, not physical power loss or general crash safety. The three-task core block used 945.83 observed worker seconds across owner, driver and continuation; the direct block used 392.46 seconds. These are host/observation intervals, not provider compute. A fresh one-item direct Astra diagnostic received only the original issue and original files, without the fault feedback. It used 439.57 observed seconds and passed the six primary checks and the injected fsync case, but still altered the file under the real size limit. Its source and independently replayed outcomes are `direct_standalone.py` and `direct_standalone.json`. Its larger per-item allowance and selection after observing the original failure prevent treating this as an unbiased population comparison.

## Evidence and replay

Each run includes immutable plans, exact assignments and prompts, launch/seal receipts, responses, source archives, grades and state snapshots. A premature Code Jam driver pre-dispatch marker was preserved as a zero-invocation operator incident, then replaced by a real marker immediately before the actual host spawn. No model attempt or worker time is attributed to the premature marker. The math b02 owner was interrupted just after the allowance expired; all four response files were already present within the deadline and were preserved. Erdős b02 left only 13.80 seconds for a requested owner continuation. That actual invocation was interrupted with no timely response, which is a budget-censored integration outcome, not evidence of model incapacity.

Example replay from this checkout, without the original SQLite ledgers:

```sh
python -B evals/expansion/analyze.py \
  evals/expansion/results/20261206/runs/engineering12 \
  --snapshot checkpoint-03 --kind engineering --block b02 \
  --output /tmp/core-engineering-b02-replay.json
python -B evals/expansion/journal_fault_audit.py \
  evals/expansion/results/20261206/journal-fault-audit/core_final.py
```

Use a new output filename for each replay. Replaying the archived implementation block reproduced both arms' primary acceptance. Frozen source hashes, budgets, tools, scoring distinctions and amendments are described in `docs/core-expanded-evaluation.md` and this directory's protocol records. The original 68 Lean statement files passed import/typechecking preflight, which is not 68 proved theorems. No complete new Erdos proof has been claimed or independently accepted at this checkpoint.
