# Constructed research-harness engineering suite

These twelve independent Python issues were authored for this evaluation. They exercise operations that appear in a research harness. They are a convenience sample of constructed components. The two upstream regressions in the older engineering pilot have separate provenance and scoring.

| Batch | Issues |
| --- | --- |
| A | Journal recovery, paired evaluation summaries, capped allocation |
| B | SQLite lease fencing, critical-path dispatch, pooled paired covariance |
| C | Budget reconciliation, atomic artifact publication, trace attribution |
| D | Incremental UTF-8 framing, event-time windows, layered profile resolution |

Each issue specifies a public API and the observable behavior required for acceptance. Each has its own starting implementation, evaluator-only checks and reference repair. The manifest pins the exact statements, frame, starter and reference sources, grader, checks, batch composition and acceptance test IDs. The retained author preflight reports 0/12 accepted starters and 12/12 accepted references. At the check level the respective results are 11/72 and 72/72. A check can exercise multiple input configurations. The independent scoring unit is the issue.

## Run a batch

Run these commands from the repository root. The destination for preparation must be new.

```bash
python -B evals/expansion_engineering/bench.py verify
python -B evals/expansion_engineering/bench.py prepare-batch A "$batch_workspace"
python -B evals/expansion_engineering/bench.py seal "$batch_workspace/journal-replay" "$record/journal-replay.zip"
python -B evals/expansion_engineering/bench.py grade-batch A "$batch_workspace"
```

The solver receives INSTRUCTIONS.txt and three independent directories. Each contains ISSUE.md and the starting implementation. The same raw frame and issue bytes are available for both arms. Distinct arms require fresh workers and workspaces. Keep the evaluator repository, reference modules, hidden checks, alternate arm and finished work outside the assigned solver workspace. The runner uses process isolation for module imports. Filesystem access on a shared host is governed by the session or worker setup.

Seal each task before showing any grading feedback. The ZIP stores the candidate implementation and supporting files with deterministic ZIP metadata. To regrade a seal, extract it into a fresh task workspace and run the single-issue command below. The grader copies candidate files into a temporary directory, uses an isolated Python subprocess, and reports test IDs and diagnostics. A task passes only when every named check passes. The process timeout is 15 seconds per issue. Increase the model's working budget independently, keeping the two arms comparable.

```bash
python -B evals/expansion_engineering/bench.py prepare journal-replay "$task_workspace"
python -B evals/expansion_engineering/bench.py grade journal-replay "$task_workspace"
python -B evals/expansion_engineering/bench.py preflight
```

Report model task attempts, accepted issues, checks passed, and worker dispatches separately. Four three-issue workers per arm represent twelve issue attempts per arm and eight dispatches across the two arms. Within-batch outcomes share worker context, so individual task outcomes can be correlated.
