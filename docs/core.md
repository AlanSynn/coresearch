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

## Ordinary coding

An ordinary coding task can go directly to its usual host. When you need a core receipt for a comparison, `v3` forwards the general direct or zero-probe task verbatim. It adds zero UTF-8 prompt bytes, requests no answer footer and dispatches one named owner. A multi-item run reserves one slot for each admitted item. The owner's unedited response is in `final_text`. The optional `answer` field extracts an explicit `FINAL:` line when one exists. Grade the edits and tests in the project.

```bash
python -m core init ../parser-run --domain general --policy v3 --max-probes 0 --max-calls 1 \
  --owner gpt-6.2-astra --effort max --question "Fix the parser regression and run the parser tests."
python -m core run ../parser-run --workspace "$PWD"
```

The explicit workspace option verifies the native working directory and inherits the host's sandbox, approval settings and tool configuration. The unattended adapter declines interactive approvals and other callbacks that require a host client. The ledger counts the named owner's reservation. Tool use, subagents and external costs under the project's existing permissions can add work outside that limit. A session-hosted evaluation can give both owners the same project, permissions and tools through the mailbox. The old general direct prompt remains available under the default `v1`.

## What makes another call worthwhile

The owner gets the original question first. It can submit immediately, or name a decision-changing uncertainty on a line beginning `CHECK:`. In adaptive mode a substantive check dispatches the driver. The driver gets the original question and full owner submission and can find a counterexample, exercise a mathematical boundary case, or perform an independent calculation. `ACTION: ACCEPT` retains the owner's original result. `ACTION: PROBE` sends the unabridged evidence back to the owner to maintain or revise its conclusion. The driver cannot substitute its own answer. A bounded follow-up occurs only for a new requested check. A mismatched or ambiguous driver action goes back to the owner for judgment within the budget.

| Option | Behavior |
| --- | --- |
| `--mode direct` | One call to the named model with a neutral task prompt. |
| `--mode research --max-probes 0` | Same rendered owner prompt as direct mode. The ledger records an owner decision. |
| `--review adaptive` | Default. The owner can close or request a concrete check. |
| `--review commitment` | Also review the first submission, even if the owner asks for no check. Useful to measure the cost and value of testing confident answers on a preselected difficult cohort. |
| `--policy v1` or `v2` | The original policies request general verification (v1, default) or a discriminating test and its outcome (v2). Their rendered prompts are frozen. |
| `--policy v3` | The driver chooses `PROBE` when a missing argument, correction or new evidence belongs in the owner deliverable, including when the conclusion stays the same. `ACCEPT` means the existing owner answer already suffices. The next owner accepts or rejects the evidence. |
| `--max-probes` and `--max-calls` | Per-question count of driver investigations and whole-run count of dispatched calls. Reserving a call consumes its slot, including an attempt whose outcome is unknown. |

One default investigation permits at most three calls per question. Passing `--max-probes 0` permits one. Increase the allowance when another observation can change a substantive decision. A program that exhausts the whole-run allowance midway keeps its provisional owner answer and reports `budget_exhausted`. The final answer field stays empty for unresolved work. These are dispatch limits. Account usage, time and external experiment costs require their own bounds.

Under `v3`, a reviewer's repair stays in the review receipt until the owner incorporates it. The reviewer must recognize the material change for this route to trigger. A new `CHECK:` at the end of an allowed investigation leaves the item `blocked` with reason `probe_limit` when the per-item allowance is spent. The submitted candidate remains in the trace. In math mode this version asks for the proof, construction or exact answer in the statement and for any material gap still open. `calls_reserved` counts ledger dispatch reservations. A single host worker can make multiple internal model or tool calls. Backend round trips and metered tokens need independent telemetry. [Offline measurements of explicit prompt bytes and protocol calls](../evals/engineering/overhead.json)

## Native and session-hosted execution

The native runner starts Codex App Server only when the ledger has admissible work. A batch reuses the process and model catalog. Before each reservation it checks the current account, included funding and exact advertised route. It verifies the configured model and effort again on the thread. Research workspaces disable web search, networked shell tools, delegation and extra integrations. The native workspace sandbox permits reading more of the host than an empty directory alone isolates. Run math trials under an account/container without grader keys or source checkouts if hard read isolation is required.

A native reservation requires a matching native receipt. The runner sends the absolute working directory on both thread setup and turn start. A reported mismatch stops the turn before inference. An older research peer that omits the directory receives `workspace_evidence=requested_on_thread_and_turn`, which leaves its actual placement unconfirmed. An explicit project workspace requires confirmation.

Native owner follow-ups can resume their own thread and working directory. The runner checks that the recorded owner turn is still the latest completed turn. A `v3` resume sends the full driver finding with a short instruction and uses the history retained by the native host. Fresh workers receive the question, prior submission and finding. The dispatch event and export identify the exact transmitted prompt by SHA-256. Native token deltas on a resumed thread include only counters measured at both ends. A rerouted or incompletely observed turn cannot establish an exact model comparison.

`core run --timeout SECONDS` bounds the client's wait for a native request. The runner allows up to two additional seconds to recover a delayed start acknowledgement and interrupt the known turn. Process teardown can add wall time. Failure receipts include the deadline, observed elapsed wall time, terminal status when known and interruption outcome. An unconfirmed native effect remains reserved for inspection. `core reconcile RUN REQUEST_ID` can look up a lost acknowledgement by the stored request ID. `core pause` stops new admissions, `core resume` releases that pause, and `core stop` revokes further decisions.

When the current host supplies native model workers itself, the same ledger exposes a mailbox.

1. `python -m core next RUN` atomically reserves one request and prints its envelope. Optional `--item ID` or `--role driver` narrows dispatch. Pass exactly `prompt` to a freshly assigned worker of the requested model and effort. Keep control metadata and grading artifacts out of its input.
2. Record the worker's complete public response without editing it. `python -m core submit RUN receipt.json` consumes the receipt, records the evidence and schedules any justified follow-up. Reading JSON from stdin is also supported.
3. Repeat until `next` prints `null`, then inspect `status`. `pending` shows dispatched and uncertain calls with their native handles. `events` lists decisions and failures. Use `core fail RUN REQUEST_ID REASON` for a definitive failure, or add `--uncertain` for an ambiguous loss. A late observation can resolve the existing reservation.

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

The session-hosted route relies on the bridge's assignment record. Record unavailable token counts and timings as `null`. The host bridge owns the deadline, interruption, cutoff snapshot and evidence that its external worker stopped. A mailbox reservation alone provides no hard time or token cap. Late responses can be retained as historical evidence and cannot commit a stopped run. Identical receipts are idempotent. A conflicting second receipt is rejected.

## Interpreting a math comparison

The scorer consumes original submissions, frozen problem IDs, and separate evaluator keys. Show paired case outcomes, missing/invalid submissions, model roles, call counts, and observable resource usage. Direct and reviewed runs can spend different amounts. Compare direct to research with zero probes to isolate the wrapper, and compare reviewed variants to test the value of additional investigation. The procedure and dataset selection are in [the math evaluation](../evals/math/README.md).

The [first executed comparison](../evals/math/results/20261130/README.md) and
[architecture findings](core-findings.md) report observed behavior and its limits.
An episode marked `complete` has finished its dispatch protocol; that state does
not mean its scientific argument has been certified. A retrospective proof audit
can cite a sealed owner submission as evidence and record new verifier calls
without pretending that the old response was produced under a new prompt.
See `python evals/math/proof_audit.py --help` for this evaluation-only utility.
