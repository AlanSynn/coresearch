# FrontierMath Erdős evaluation readiness, November 30, 2026

Both pinned verifier profiles passed their five synthetic controls in actual GitHub Actions Docker containers. **No Erdős model attempt was executed: 0 of 136 planned paired attempts are observed. There is no research-performance score.** The machine-readable [summary](summary.json) distinguishes calibrated verification from the unfinished solver integration.

## Executed evidence

The frozen cohort contains 68 formal statements across 65 Erdős problem numbers. Every raw and normalized statement hash was compared with the pinned upstream revision. This establishes source fidelity. It does not establish that all target theorems compile or have been solved.

| Profile | Cohort statements | Proof | Disproof | Changed proposition | Placeholder | Extra axiom |
| --- | ---: | --- | --- | --- | --- | --- |
| `erdos` | 50 | verified | verified | rejected | rejected | rejected |
| `erdos_autoformalized` | 18 | verified | verified | rejected | rejected | rejected |

The controls prove or refute synthetic arithmetic equations. They are independent of the research cohort. Every control used a fresh networkless container. The runtime checks isolation before elaborating a candidate. Its trusted marker, child exit status and Docker state distinguish a failed launch from an unsuccessful check. Acceptance depends on the upstream Comparator's target, definition and axiom checks and kernel replay, not on model claims or text printed by the submitted file.

- [Erdős receipt](ci-erdos-pass/controls.json) and [provenance](ci-erdos-pass/provenance.json).
- [Autoformalized receipt](ci-autoformalized-pass/controls.json) and [provenance](ci-autoformalized-pass/provenance.json).
- [Executed workflow](https://github.com/AlanSynn/coresearch/actions/runs/46505288169), code commit `8b4f5fa170cf1fd95ba062b86ef144d8a4725e60`.

The controller, runtime and launcher hashes in both receipts match the recorded source. Each receipt also binds its FC revision, image ID and Docker host identity. Rebuilds on other hosts require matching calibration. The ten observed control times range from 34.22 to 40.86 seconds, including container execution and checking. These times are neither model inference times nor upper bounds for difficult proofs.

## Failures retained

The first image built, but Docker did not start its first control container. The initial diagnostics hid the cause. The second checkpoint exposed an invalid combination of Docker local-log settings: compression with a single retained log file. The controller now disables that compression and preserves bounded startup diagnostics. Both failed checkpoints remain under [ci-first](ci-first/) and [ci-second](ci-second/); neither generated an accepted control.

At the final code checkpoint, the autoformalized profile passed. The first `erdos` image build downloaded only 431 bytes for the `leantar` archive, which was not a valid gzip file. That build failed before control execution. Its [artifact](ci-third-erdos-download-failure/) is preserved. One retry of the same job on unchanged code then built the image and passed all five controls. The successful retry does not erase the earlier infrastructure failure.

## Remaining boundary

The local [preflight](local-preflight.json) found no Docker or Lean toolchain and an unavailable Landlock ABI. The [native model preflight](../../../engineering/results/20261130/native-preflight.json) advertised Astra and Sol routes but reported `subscription_auth_required`; it performed no inference. The actual coding trials used separately identified session-hosted workers.

The cohort and single-submission verifier are ready for their documented roles. A complete 136-attempt comparison still needs isolated solver-side Lean and Mathlib projects, versioned artifact handoff, verifier feedback into owner continuation, and an aggregate controller that meters all model work and enforces the per-arm allowance. A logical dispatch count cannot establish token spend. No provider API billing was initiated for this calibration.

The [paired protocol](../../../../docs/core-next-evaluation.md) requires native Astra to receive the same tools, workspace, feedback and total allowance as core. It also specifies a matched Astra self-continuation control to attribute any improvement to consultation. Small-budget incomplete attempts provide censored observations, not evidence that the two systems have equal research ability. See the [verifier runbook](../../README.md) for exact pins and commands.
