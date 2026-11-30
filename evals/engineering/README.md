# Paired ordinary coding pilot

Two internal regressions in the frozen source tree `cb07e9ed08f725585cd768a61038aebc76561a45` have executable acceptance criteria. The published commit is `9982d2155819101dac930f4052cfbbe51228a20e`. The session checkout uses `802313c4f561dabaffe1ef20c9a409d9602dc62b` with the identical tree. The first issue concerns the CLI contacting an account on a locally idle run. The second concerns falsely attributing historical tokens to a resumed turn when the starting telemetry is partial. Both were chosen from the implementation audit before any solver attempt. They form a development convenience sample.

Compare a fresh session-hosted GPT-6.2 Astra `max` owner with a fresh instance of the same model assigned through the explicit core `v3`, general, zero-probe route. The per-arm allowance is 540 seconds of observed worker occupancy from dispatch. Both get the exact same raw task bytes, working path, permissions and original checkout. The comparison uses the session host's available tools. Provider tokens and dollars remain unknown. A historical account fixture inside a test does not measure either.

The [frozen manifest](manifest.json) records task order, paired crossover order, base commit, frame, grader and reference hashes. Its order uses the low bit of the first SHA-256 byte of the stated seed material to assign the first task's first arm. The second task reverses the order. Use fresh independent workers without inherited conversation. The shared host enforces source isolation by instruction. Neither the current implementation, grader, reference patch nor earlier arm is in the solver checkout.

## Preparing an attempt

Run these commands from the research repository. Use one absolute work path per task across both arms. Solvers for distinct tasks can run concurrently. The directory supplied to `prepare` must be new.

```bash
python -B evals/engineering/bench.py verify
python -B evals/engineering/bench.py prepare "$work"
python -B evals/engineering/bench.py prompt "$task" "$work" > "$record/prompt.txt"
```

The frame written to `prompt.txt` has no trailing newline. Deliver it verbatim. For the core arm, initialize one question containing those exact bytes with `--domain general --policy v3 --max-probes 0 --max-calls 1`, then compare the dispatched prompt byte for byte to the file. Record route assignment, prompt hash, worker handle and dispatch time outside the checkout. Give both workers the same opportunity to finish early. Keep the original final response, and charge any operator intervention separately.

At the deadline interrupt the worker if needed and record its status. Seal only edits known to exist by the deadline. When a host cannot capture the cutoff reliably, retain later data separately and mark the attempt timing-ineligible. After sealing, move the finished checkout outside the solver location and prepare the second arm from the pinned commit at the original path.

```bash
python -B evals/engineering/bench.py seal "$work" "$record/solution.patch"
python -B evals/engineering/bench.py grade "$task" "$record/solution.patch" > "$record/grade.json"
```

The grader applies the sealed patch in a fresh repository. It compiles the core modules, runs the issue-specific offline protocol checks and runs the pinned visible regression suite after restoring its original tests. Acceptance requires all three. Keep red/green preflight, live results and synthetic overhead measurements distinguishable. Report all four planned arms, patch and prompt hashes, elapsed worker occupancy and added model calls. With two selected issues, success or a tie cannot establish a general quality, latency or token-cost advantage.
