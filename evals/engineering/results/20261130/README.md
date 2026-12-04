# Executed ordinary coding pilot

All four submitted patches passed their eight hidden acceptance checks and the
116 original regression tests. Each task used one fresh GPT-6.2 Astra `max`
worker per arm. The core arm used general `v3` with zero probes and a single
logical reservation. Both arms received exactly the same task bytes and used
the same absolute working path after restoring an independent original checkout.

| Task | Session owner | Core, zero probes | Observed seconds, owner / core |
| --- | --- | --- | --- |
| Idle-run CLI regression | 8/8 hidden, 116/116 regressions | 8/8 hidden, 116/116 regressions | 224.30 / 280.22 |
| Partial resumed token accounting | 8/8 hidden, 116/116 regressions | 8/8 hidden, 116/116 regressions | 137.44 / 156.01 |

The task, order, frame, reference repair and grading code were frozen before
dispatch in [the manifest](../../manifest.json). The original implementations
failed the targeted checks and reference repairs passed them in
[preflight](../../preflight.json). Each final patch was replayed in a clean
checkout, with the original regression tests restored. The solver's own test
edits are retained in its patch but could not replace the grader's tests.

## What these observations support

The requests added zero prompt bytes and zero reviewer assignments. All four
workers finished inside the 540-second allowance without operator intervention.
The intervals run from dispatch preparation to observed completion and sealing,
including host and operator overhead. They do not measure provider compute.
The session owner was faster in both observed pairs. These two selected issues
do not establish a latency effect, general reliability, noninferiority or a
token-cost advantage. The zero-probe comparison does not test whether consulting
Sol improves a difficult research result.

The worker model and effort were explicitly assigned through the session host.
This is assignment evidence, not independent backend attestation. Provider
tokens, internal model round trips, monetary cost and scheduling conditions were
unavailable. Each core receipt records the source hashes used at dispatch. Its
general raw-task renderer and engine were the same for both tasks. Later changes
to math wording, native transport and admission checks were validated separately.

## Records

- [Machine-readable paired results](summary.json).
- [Owner, idle run](idle-run-session-owner/receipt.json) and [graded patch](idle-run-session-owner/grade.json).
- [Core, idle run](idle-run-core-v3-zero-probe/receipt.json) and [graded patch](idle-run-core-v3-zero-probe/grade.json).
- [Owner, resumed usage](resumed-usage-session-owner/receipt.json) and [graded patch](resumed-usage-session-owner/grade.json).
- [Core, resumed usage](resumed-usage-core-v3-zero-probe/receipt.json) and [graded patch](resumed-usage-core-v3-zero-probe/grade.json).

Each attempt directory also retains the exact task, original final response and
sealed patch. The two core directories include the consumed mailbox receipt and
ledger export. The transport-only [overhead measurement](../../overhead.json)
uses a local fake server and contains no model inference. Its process counts,
prompt bytes and local timings are separate from these four model attempts.
