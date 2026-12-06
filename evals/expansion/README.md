# Session-hosted paired evaluation

`session.py` executes explicit direct Astra and adaptive core v3 arms against the real core mailbox. It does not authenticate native Codex, invoke a model by itself, or synthesize provider usage. The root operator dispatches fresh workers with the exact declared model and effort, then seals their observed outputs. The latest experiment protocol is in [core-expanded-evaluation.md](../../docs/core-expanded-evaluation.md).

A freeze initializes separate durable direct and core ledgers, hashes the input bytes and implementation, and fixes task grouping and a balanced initial-arm order. Each task retains its own outcome. A multi-task worker invocation is one host assignment; its internal provider calls and tokens remain unknown. Owner, driver and revisit observations share the same batch-arm working allowance. The direct route uses the same v3 mathematical frame without the CHECK option; general direct work receives its original question.

```sh
python -B evals/expansion/session.py freeze /path/to/new-run --questions questions.jsonl --domain math --seed preregistered-seed --batch-size 4 --soft-seconds 960
python -B evals/expansion/session.py stage /path/to/new-run b01-owner
python -B evals/expansion/session.py start /path/to/new-run b01-owner --source /root/fresh_worker --model gpt-6.2-astra --effort max
# Dispatch the exact generated assignment with the actual collaboration host.
python -B evals/expansion/session.py seal /path/to/new-run b01-owner
python -B evals/expansion/session.py stage /path/to/new-run b01-driver
# A zero-request packet needs no model. A real driver is explicitly Sol max.
python -B evals/expansion/session.py summarize /path/to/new-run --export /path/to/new-export --traces
```

Use the frozen block's `initial_order`; the example is not a replacement for its order. A nonempty driver packet is followed by an owner-revisit packet only when the engine actually requests one. `--assignment-file` captures a different actual launch instruction, such as an instruction-file reference. `--artifact ID=FILE` associates a sealed candidate file with its model response. Record timing-only notices and other host messages separately. The worker must atomically publish each completed response; the cutoff check uses its observed modification time and preserves late files without treating them as in-budget results.

`--direct-only` creates a distinct fresh-model follow-up run. Do not substitute retries for original outcomes. Keep the primary score, missing observations, within-batch dependence, exact response bytes and extra-resource follow-ups explicit. User-supplied task grants and host permissions persist; this runner does not change global host configuration or provide adversarial filesystem isolation.

The included native preflight is read-only and generated no inference. It found routes but required subscription authentication. Actual session-hosted assignments are recorded independently of that unavailable transport.

## Campaign aggregation

`progress.py` reports dispatched packets and deadlines. `aggregate.py` reports paired outcomes only after both initial arms and all applicable continuation stages close. It retains every primary registered ID, leaves pending acceptance as `null`, and preserves prospectively deferred tasks as `registered_deferred_unattempted`. Each completed row references its immutable grade and plan digest. The endpoints remain separate; integer agreement, certificates, program tests and complete theorems do not form one accuracy.

```sh
python -B evals/expansion/aggregate.py /path/to/campaign-root \
  --output /path/to/new-primary-aggregate.json
```

The aggregate requires the final per-block grade before accepting a block as closed. Calibration, selected standalone retries and longer frontier runs remain separate protocols. Observed worker seconds include host and observation overhead and do not estimate provider tokens or compute. A sealed assignment can contain late or missing responses, so assignment counts are not counts of timely submissions.

## Interim per-run analysis

`analyze.py` retains every selected registered row and reports its execution `phase`.
Closure follows the session receipts (sealed initial and sealed or explicitly
empty continuation stages), not just the engine's item state: a requested
continuation may be left active in the ledger after the shared allowance is
exhausted. A closed arm with no timely submission is still unsuccessful.
For an open arm, `accepted` is null and `status` is its execution phase;
an available sealed owner grade is retained under `provisional` rather than
scored as a final result. A closed arm can be graded before its partner closes,
but `paired` contains only closed comparisons with determinate grades.
`phases` counts execution phases, and `verification_pending_pairs` counts
closed comparisons awaiting independent Comparator acceptance separately.
A `requires_comparator` submission has null acceptance, not a verified
success or a rejection. Campaign aggregation interprets legacy grades with
that status the same way without rewriting them. Direct-only diagnostics
have no paired comparisons.

With `--snapshot`, packet phases and eligible sealed responses come from
the archived snapshot's summary, not later receipts. The prospective deferral
manifest is matched to the run and frozen plan digest, as of that snapshot.
Use a new output filename; never replace frozen grades.
