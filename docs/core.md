# Running a research episode with core

`python -m core` runs from this checkout with Python 3.10+ and the standard library. Give a named owner one question, or a JSONL file with exactly `id` and `question` for each item. For a general investigation use `--domain general`. The math setting allows offline calculations and excludes network lookup, source papers, benchmark files, other agents and other runs. Keep answer keys outside the solver environment.

```bash
python -m core init ../selection-study --domain general \
  --question "Using the supplied evidence, which comparison would distinguish the two explanations?" \
  --owner gpt-6.2-astra --driver gpt-6.2-sol --max-probes 1 --max-calls 3
python -m core probe
python -m core run ../selection-study
python -m core status ../selection-study
python -m core export ../selection-study --traces
```

The question above illustrates the interface. Include the actual evidence or a location the worker is authorized to read. Every run gets a new directory. Its SQLite database records exact prompts, requested routes, raw replies, observable usage, the initial and final owner submissions, and decisions. Store runs outside the public working tree. The export is local. A separate Writer or manuscript process can decide what claims to incorporate.

## What makes another call worthwhile

The owner gets the original question first. It can submit immediately, or name a decision-changing uncertainty on a line beginning `CHECK:`. In adaptive mode a substantive check dispatches the driver. The driver gets the original question and full owner submission and can find a counterexample, exercise a mathematical boundary case, or perform an independent calculation. `ACTION: ACCEPT` retains the owner's original result. `ACTION: PROBE` sends the unabridged evidence back to the owner to maintain or revise its conclusion. The driver cannot substitute its own answer. A bounded follow-up occurs only for a new requested check. A mismatched or ambiguous driver action goes back to the owner for judgment within the budget.

| Option | Behavior |
| --- | --- |
| `--mode direct` | One call to the named model with a neutral task prompt. |
| `--mode research --max-probes 0` | Same rendered owner prompt as direct mode. The ledger records an owner decision. |
| `--review adaptive` | Default. The owner can close or request a concrete check. |
| `--review commitment` | Also review the first submission, even if the owner asks for no check. Useful to measure the cost and value of testing confident answers on a preselected difficult cohort. |
| `--policy v1` or `v2` | The versioned driver prompts request a general verification (v1) or a concrete discriminating test and its outcome (v2). Every request records its exact prompt digest. |
| `--max-probes` and `--max-calls` | Per-question count of driver investigations and whole-run count of dispatched calls. Reserving a call consumes its slot, including an attempt whose outcome is unknown. |

One default investigation permits at most three calls per question. Passing `--max-probes 0` permits one. Increase the allowance when another observation can change a substantive decision. A program that exhausts the whole-run allowance midway keeps its provisional owner answer and reports `budget_exhausted`. The final answer field stays empty for unresolved work. These are dispatch limits. Account usage, time and external experiment costs require their own bounds.

## Native and session-hosted execution

The native runner initializes Codex App Server, checks account/funding status and advertised effort options, sets the requested model and effort, and records thread/turn handles and observed usage. It requires an eligible signed-in subscription with confirmable included usage. It disables web search, networked shell tools, agent delegation, and additional integrations for this experiment. The native workspace sandbox permits reading more of the host than an empty directory alone isolates. Run math trials under an account/container without grader keys or source checkouts if hard read isolation is required.

Native owner follow-ups can resume their own thread and working directory. A rerouted or incompletely observed turn cannot establish an exact model comparison. `core reconcile RUN REQUEST_ID` inspects past work by its native handle, including a lost turn acknowledgement when the stored request ID is present in the thread. It never resubmits a possibly completed turn. `core pause` stops new admissions, `core resume` releases that pause, and `core stop` revokes further decisions; the running native adapter interrupts the affected turn when it observes cancellation.

When the current host supplies native model workers itself, the same ledger exposes a mailbox.

1. `python -m core next RUN` atomically reserves one request and prints its envelope. Optional `--item ID` or `--role driver` narrows dispatch. Pass exactly `prompt` to a freshly assigned worker of the requested model and effort. Keep control metadata and grading artifacts out of its input.
2. Record the worker's complete public response without editing it. `python -m core submit RUN receipt.json` consumes the receipt, records the evidence and schedules any justified follow-up. Reading JSON from stdin is also supported.
3. Repeat until `next` prints `null`, then inspect `status`. `pending` shows calls already dispatched; `events` lists decisions and failures. If a host call failed definitively, `core fail RUN REQUEST_ID REASON` records that outcome. On an ambiguous loss, inspect the existing call before spending another slot.

```json
{
  "request_id": "<id from next>",
  "text": "<entire unedited worker response>",
  "model": "gpt-6.2-astra",
  "effort": "max",
  "transport": "session-hosted",
  "source_ref": "<unique host invocation or task/turn>",
  "route_evidence": "<how this host assigned the named model and effort>",
  "prompt_sha256": "<digest from next>",
  "usage": null,
  "wall_seconds": null
}
```

The session-hosted route relies on the bridge's assignment record. It does not independently verify the provider's backend identity. Record unavailable token counts and timings as `null`. The bridge is responsible for stopping its external worker after `core stop`. Late responses can be retained as historical evidence and cannot commit a stopped run. Identical receipts are idempotent; a conflicting second receipt is rejected.

## Interpreting a math comparison

The scorer consumes original submissions, frozen problem IDs, and separate evaluator keys. Show paired case outcomes, missing/invalid submissions, model roles, call counts, and observable resource usage. Direct and reviewed runs can spend different amounts. Compare direct to research with zero probes to isolate the wrapper, and compare reviewed variants to test the value of additional investigation. The procedure and dataset selection are in [the math evaluation](../evals/math/README.md).

The [first executed comparison](../evals/math/results/20261130/README.md) and
[architecture findings](core-findings.md) report observed behavior and its limits.
An episode marked `complete` has finished its dispatch protocol; that state does
not mean its scientific argument has been certified. A retrospective proof audit
can cite a sealed owner submission as evidence and record new verifier calls
without pretending that the old response was produced under a new prompt.
See `python evals/math/proof_audit.py --help` for this evaluation-only utility.
