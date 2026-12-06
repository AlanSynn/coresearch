# Recorded session results

This pilot used actual GPT-6.2 Astra and Sol workers, all explicitly assigned
`max` effort. It does **not** demonstrate a higher research ceiling than direct
Astra. The public sample was small and saturated on its unaffected items. One
supplied question has a mathematical defect that all three initial
configurations identified independently.

## Fixed public FrontierMath comparison

The cohort included all three public Tier 3 and both public Tier 4 examples.
All submissions and verification branches were sealed before scoring.

| Configuration | Frozen-key result | Unaffected items | Defective item | Actual calls | Observed agent time |
| --- | --- | --- | --- | --- | --- |
| Direct GPT-6.2 Sol max | 4/5 | 4/4 | Challenged the definition | 5 Sol | 23.02 min |
| Direct GPT-6.2 Astra max | 4/5 | 4/4 | Challenged the definition | 5 Astra | 17.27 min |
| Core: Astra owner, adaptive Sol review | 4/5 | 4/4 | Challenged the definition | 5 Astra, 0 Sol | 17.30 min |

The frozen scorer records `malformed_final` for `frontier-03`: every arm
submitted `FINAL: undefined`. The supplied Artin question fixes its denominator
at the number of primes through `x` while the numerator cutoff `t` tends to
infinity. The responses prove the numerator is unbounded. The same formula is
on Epoch AI's public page. The [adjudication](artin-adjudication.md) explains why
this is not an ordinary mathematical model error. The original score, responses,
key, statement and manifest remain unchanged. This finding concerns the public
statement used here, not the private benchmark.

The other four requested values all match their published references, including
both Tier 4 questions. The BMO expression is checked by exact symbolic
arithmetic, not numerical proximity. Final-answer agreement does not certify
every proof step.

The paired frozen comparison has four both-correct cases, one shared malformed
case and no wins or losses. No adaptive owner requested `CHECK`. This shows that
the selective path avoided extra review calls here; it does not measure its
ability to detect confidently wrong claims. The near-equal Astra times are
individual observations, not evidence of noninferiority or a general speed result.

## Tier 4 verification prompts

The same two core owner submissions were reviewed with each Sol policy. `v1`
requests substantive verification; `v2` requests a discriminating independent
derivation, boundary case or counterexample. Each actual `PROBE` could trigger
one independent Astra continuation. All four reviews returned `ACCEPT`.

| Same two owner prefixes | Final answers | Added Sol calls | Added Astra calls | Standalone agent time, including owner |
| --- | --- | --- | --- | --- |
| Owner submissions alone | 2/2 | 0 | 0 | 10.95 min |
| Commitment review, v1 | 2/2 | 2 | 0 | 15.34 min |
| Commitment review, v2 | 2/2 | 2 | 0 | 19.81 min |

The reviews add mathematical work, including independent norm calculations and
scrutiny of the BMO splitting argument. They do not add correct answers or repair
an observed wrong answer. This does not justify a mandatory review on every task
or a winning prompt choice. It also does not show that checking has no value on
harder or less justified claims.

This comparison used **19 actual worker requests**: 10 Astra and 9 Sol. The
per-arm ledgers contain 23 completed records because four owner-prefix records
were explicitly reused in the commitment forks. Each reused prompt, model,
effort, original source identity and unedited response agrees. Shared owners
count once in the campaign total and once in each policy's standalone cost.
The unique calls sum to 70.85 observed agent-minutes; calls overlapped, so this
is not elapsed campaign duration. No FrontierMath call exceeded 540 observed
seconds. Token counts were unavailable and remain `null`.
These counts identify logical host requests, not inaccessible internal model/tool
round trips. Design work and independent source/proof adjudication are outside
the trial dispatch counts.

## Earlier calibration and proof-gap diagnosis

Sol answered all eight frozen June ArXivMath development questions correctly
under the exact-integer metric (Wilson interval 67.6% to 100%, with selected-sample
limitations). This did not establish difficulty near 40% Sol accuracy. Four
already-started Astra answers were preserved. Four remaining Astra requests and
all eight unstarted core development requests were cancelled after calibration;
they are not model failures. The original 16-question holdout and eight-question
extension remain unexecuted.

Some correct integer submissions still had proof obligations. On `dev-01`, Astra
verified a large finite prefix but explicitly did not prove global nonvanishing
beyond it. A separate retrospective development diagnosis gives that exact
sealed question and submission to fresh Sol reviewers under `v1` and `v2`, with
one independent Astra continuation only after an actual `PROBE`. Its selection
is post hoc and its results are not merged into the cohort scores. Merely
repeating the already admitted gap is not new mathematical evidence.

`proof_audit.py` records the original owner as cited evidence, with its real
source identity and hashes, not as a new invocation under a different prompt.
Only newly executed reviewer and conditional continuation calls count as
diagnostic cost. All three additional requests are now sealed.

| Diagnostic branch | Additional requests | Observed time | Result |
| --- | --- | --- | --- |
| v1 | 1 Sol review, 1 Astra continuation | 22.14 min | New partition identity and finite computation; global exhaustiveness remains explicitly unproved |
| v2 | 1 Sol review, no owner continuation | 8.87 min | New global sign argument; returned ACCEPT; limited independent Astra inspection found no decisive error |

The v1 driver supplied a partition-sum identity and a finite check modulo
1,000,000,007. An operator replay of its archived C++ program reproduced exactly
the five zero residues through one million. Nonzero residues certify the other
coefficients in that finite range. The Astra continuation retained `45` as a
candidate for the unrestricted sum and explicitly left the global obligation open.

The v2 driver supplied major- and minor-arc estimates covering all indices at
least one million. The separate [proof adjudication](proof-audit-adjudication.md)
checks the generating-function transformation, eta phase, main-arc margin and
the numerical constants in its complementary-arc bounds. It found no decisive
error in that bounded inspection. This is credible additional global-scope
support in the review artifact, not a formal certificate or an external
verification of every step. `ACCEPT` scheduled no owner continuation and did not
replace the original owner's qualified answer. No new mathematical discovery
or improvement in frozen answer accuracy is claimed.

The v1 continuation took 860.25 observed seconds, exceeding the 540-second soft
allowance. The host subsequently reported `pending_init`; the operator
interrupted it and requested only preservation of existing work. The receipt
records that seal-only continuation. Its timing includes delay and cannot serve
as a resource-matched comparison. The other diagnostic durations were 467.98
and 532.44 seconds. All **34 logical trial requests** across calibration (12),
the public comparison (19), and this diagnosis (3) are accounted for. This does
not include hidden backend round trips, design work or the independent adjudication.

The concrete design lesson is to return materially new justification to the
strong owner before adopting it. A reviewer saying `ACCEPT` can contribute a
new proof while the stored owner conclusion still correctly says that the proof
is missing. Answer preservation and evidence adoption need distinct decisions.

## Execution and interpretation

These are **session-hosted** calls. Every initial worker had a fresh context,
received only its question or exact review packet, and wrote an authoritative
`answer.txt` that the bridge ingested without editing. The host assignment is
not independent backend attestation. All arms allowed offline calculations and
used the same nine-minute soft allowance per invocation. Recorded time runs from
host preparation to the answer file's modification time, including overhead.
Answer isolation used task instructions, not OS-level read isolation.

The local Codex App Server probe was signed out. Native protocol, interruption,
route and recovery paths were tested with fixtures; authenticated standalone
CLI inference was not tested. Fable, Opus, Terra, subscription quota scheduling
and multi-day external research campaigns were not evaluated in this pilot.

Public questions may have appeared in training; these traces cannot decide
whether they did. The small, partly defective cohort, absent token counts and
extra review compute prevent claims of a higher ceiling, noninferiority,
token efficiency or equal-compute superiority. The [architecture findings](../../../../docs/core-findings.md)
identify next steps separately from implemented behavior: fresh or private
questions with independent validators, evidence obligations distinct from
numerical candidates, and a resource-matched direct-Astra self-check control.

## Files and credit

The [original protocol](../../session-protocol-20261130.md) and its
[prospective amendment](../../session-amendment-20261130.md) describe the executed
and suspended portions of this session. The data files preserve complete public
submissions and explicit host-assignment receipts. `usage: null` means that the
host did not expose token counters.

- `sol-calibration.json`: all eight ArXivMath Sol development answers, graded only
  after that profile was sealed.
- `dev-sol-v1.json`: all eight original Sol submissions and traces.
- `dev-astra.json`: four completed original Astra submissions and four requests
  cancelled after the difficulty calibration. The cancellation is not an error
  by the model and this is not a completed eight-question comparison.
- [frontier-score.json](frontier-score.json): unchanged frozen-key score,
  tier-specific outcomes and paired comparisons.
- [frontier-costs.json](frontier-costs.json): deduplicated real calls, source
  identities, per-arm cost and timing definitions.
- [frontier-sol.json](frontier-sol.json), [frontier-astra.json](frontier-astra.json),
  [frontier-core-v1.json](frontier-core-v1.json): all initial submissions and traces.
- [frontier-commit-v1.json](frontier-commit-v1.json) and
  [frontier-commit-v2.json](frontier-commit-v2.json): shared-prefix provenance
  and unedited verifier outputs.
- [proof-audit](proof-audit): original source evidence, exact retrospective
  request packets, all three new receipts, interruption metadata, status, costs,
  and the finite-check program with its operator replay output.

Recompute the frozen result from the repository root:

```sh
python3 -B evals/math/frontier_score.py \
  --arm sol=evals/math/results/20261130/frontier-sol.json \
  --arm native=evals/math/results/20261130/frontier-astra.json \
  --arm core=evals/math/results/20261130/frontier-core-v1.json \
  --arm commitment_v1=evals/math/results/20261130/frontier-commit-v1.json \
  --arm commitment_v2=evals/math/results/20261130/frontier-commit-v2.json \
  --compare native core
```

The scorer downloads only the pinned public key archive into evaluator memory.
Do not give that archive to solving workers.

ArXivMath statement excerpts in traces are credited to MathArena and the source
papers identified in [the manifest](../../manifest.json), under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). These trace files
retain that license for the included and adapted dataset text. Public FrontierMath
statement excerpts are credited to Epoch AI and contributing mathematicians under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with attribution and
source identifiers in [the FrontierMath manifest](../../frontier-manifest.json).
Model solution artifacts are evidence of a submission, not certified proofs.
