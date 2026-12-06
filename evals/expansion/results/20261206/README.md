# Expanded live campaign, checkpoint 04

This is an ongoing session experiment. The frozen registry contains **185 task IDs and 370 planned primary task-arm outcomes**. At this checkpoint, **46 task pairs are closed**, accounting for 92 initial task-arm assignments. Of those, 89 supplied timely responses, two responses arrived late and one was missing. Five primary driver calls and two owner continuations were also executed; one continuation produced no timely response. Thirty-four main host invocations are sealed, including one initial arm whose paired owner is still running. Multi-task batches are not independent model samples. Three additional standalone diagnostics, one four-item Sol calibration packet and the first deep owner packet are sealed. Subsequent planned and active packets must not be counted as completed experiments.

A prospective Astra-max design review reallocates the next work to all 117 finite primary pairs, the eight completed frontier scouts, and three separate one-hour-per-arm frontier pairs. The remaining 60 short Erdős pairs are explicitly `registered_deferred_unattempted` in `deferred-primary.json`. Completing this allocation would close 125/185 primary pairs and cover 127 distinct IDs across protocols. Those are targets, not current completion counts. The main source and all original plans remain unchanged. Four previously untouched math blocks, b04–b07, also form a fixed 16-item ordinary-Sol-low calibration. Its first block returned four correct integers in 748.10 observed seconds; twelve calibration items remain unattempted. This is not a calibrated 40% difficulty estimate or a proof score. The deep Erdős-23 core arm is running; no deep pair is complete.

## Closed comparisons

| Cohort | Closed / planned tasks | Astra alone | Core v3 | Endpoint |
| --- | ---: | ---: | ---: | --- |
| Integer-answer mathematics | 12 / 49 | 7 / 12 | 8 / 12 | Strict final-integer agreement, not complete proof |
| Exact certificates | 8 / 8 | 8 / 8 | 7 / 8 | Independent exact witness validation |
| Research-harness implementation | 9 / 12 | 9 / 9 | 9 / 9 | Frozen six behavior checks per issue |
| Official Code Jam | 9 / 48 | 9 / 9 | 9 / 9 | All official secret groups for each task |
| Erdos declarations | 8 / 68 | 0 / 8 | 0 / 8 | Complete original target; all eight explicitly unresolved |

Do not pool these endpoints into an overall accuracy. The completed cases do not establish superiority, equivalence, or token efficiency.

The strict-integer disagreement on `test-23` is **not evidence that Astra alone proved a theorem core could not prove**. Both responses find the same two numerical candidates and leave exhaustive certification open. The direct response ends with `FINAL: 2`; core ends with `FINAL: 2 (numerical conjecture)`, which the frozen exact parser rejects. Preserve that primary parser result while also reporting the shared mathematical gap. Code Jam and engineering acceptance are acceptance under their specified tests, not universal correctness guarantees.

Math b03 scored direct 1/4 and core 3/4 under the registered cutoff. Two additional direct responses, on `test-10` and `supp-24`, matched the integer key but arrived about 13.15 seconds late. `test-11` had no direct submission; core supplied its matching scalar while retaining a proof gap. The late responses and diagnostic grades remain archived and do not replace primary outcomes. This block illustrates deadline censoring and scalar-versus-proof distinctions, not an established mathematical advantage for core.

On `cert-04`, direct Astra delivered an exact degree-nine equal-power-sum construction and core abstained. The independent certificate evaluator accepts the direct witness. This is a genuine direct-only construction success in the measured setting. The one sample per arm and publicly known mathematical construction leave its cause open.

## Native-alone failure diagnostics

Every dispatched main item receives a paired direct Astra attempt. A separate fresh one-item attempt on `test-13` received a 960-second allowance and no previous response or grading feedback. It still reported only the bounds 2 and 3, leaving the requested limit unresolved. The same registered conditional policy selected `test-19`; that fresh attempt used 919.43 observed seconds, established only restricted cases and left the requested smallest counterexample dimension unresolved. Neither retry replaces a primary outcome. A fresh `test-10` diagnostic is frozen but unattempted at this checkpoint. The paired direct success on cert-04 already answers whether a standalone model could solve that core miss, so it does not trigger another selective retry.

The local native Codex preflight remains signed out. Here "Astra alone" means an explicit fresh session-hosted GPT-6.2 Astra max worker without a separate driver. It is not an authenticated native Codex App Server measurement. Provider tokens, cached tokens, internal rounds and dollar cost are unknown.

## A concrete improvement missed by the frozen implementation checks

On `journal-replay`, both original submissions and the frozen reference pass all six primary checks. The core owner requested a durability check. The Sol max driver then reproduced two recoverable I/O failures: a size-limited append altered the journal before raising, and an `fsync` error left an event replayable so that retrying duplicated it. The driver returned PROBE. Astra revised the implementation and documented the additional case where rollback itself fails.

The coordinator independently replayed the same two fault injections against the sealed direct, initial core, reference and revised core sources. In both fault cases, the first three sources changed the file on exception. The revised core source preserved the original bytes; retrying produced sequence 2 and one event copy. It still passes the original six checks. The evidence and exact sources are in `journal-fault-audit/`, and the standalone diagnostic is `evals/expansion/journal_fault_audit.py`.

This is a **post hoc, selected mechanism case**, not two new tasks and not a change to the primary 6/6 scores. It tests recoverable injected errors, not physical power loss or general crash safety. The three-task core block used 945.83 observed worker seconds across owner, driver and continuation; the direct block used 392.46 seconds. These are host/observation intervals, not provider compute. A fresh one-item direct Astra diagnostic received only the original issue and original files, without the fault feedback. It used 439.57 observed seconds and passed the six primary checks and the injected fsync case, but still altered the file under the real size limit. Its source and independently replayed outcomes are `direct_standalone.py` and `direct_standalone.json`. Its larger per-item allowance and selection after observing the original failure prevent treating this as an unbiased population comparison.

## Deep frontier work in progress

The first deep owner on Erdős 23 returned after 1,884.60 observed seconds and requested independent investigation with the remaining 1,715.40 seconds of the shared arm allowance. Its complete target is unresolved. An independent local replay of the sealed source checked ten named auxiliary declarations, including sparse/dense regimes and the C5 blow-up construction. Their reported axioms are only `propext`, `Classical.choice` and `Quot.sound`; both the original target and disproof still depend on `sorryAx`. The exact source, compiler output and hash receipt are in `deep-partial-audit/deep23-owner/`. This establishes those local derivations relative to the submitted definitions. It is not independent Comparator acceptance, novelty evidence, ten additional tasks or a complete solution. The direct deep arm has not yet started.

## Evidence and replay

Each run includes immutable plans, exact assignments and prompts, launch/seal receipts, responses, source archives, grades and state snapshots. A premature Code Jam driver pre-dispatch marker was preserved as a zero-invocation operator incident, then replaced by a real marker immediately before the actual host spawn. No model attempt or worker time is attributed to the premature marker. The math b02 owner was interrupted just after the allowance expired; all four response files were already present within the deadline and were preserved. Erdős b02 left only 13.80 seconds for a requested owner continuation. That actual invocation was interrupted with no timely response, which is a budget-censored integration outcome, not evidence of model incapacity.

Example replay from this checkout, without the original SQLite ledgers:

```sh
python -B evals/expansion/analyze.py \
  evals/expansion/results/20261206/runs/engineering12 \
  --snapshot checkpoint-04 --kind engineering --block b02 \
  --output /tmp/core-engineering-b02-replay.json
python -B evals/expansion/journal_fault_audit.py \
  evals/expansion/results/20261206/journal-fault-audit/core_final.py
```

Use a new output filename for each replay. Replaying the archived implementation block reproduced both arms' primary acceptance. Frozen source hashes, budgets, tools, scoring distinctions and amendments are described in `docs/core-expanded-evaluation.md` and this directory's protocol records. The original 68 Lean statement files passed import/typechecking preflight, which is not 68 proved theorems. No complete new Erdos proof has been claimed or independently accepted at this checkpoint.
