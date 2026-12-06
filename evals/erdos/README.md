# FrontierMath Erdős

The frozen cohort contains all 68 Lean conjectures in Thomas Bloom's selection. A resolution is a kernel-checked proof of the selected statement or its formal negation. The primary comparison is between independent native Astra and core attempts on the same 68 cases. The existing five public FrontierMath Tier 3 and Tier 4 examples measure a different task. Epoch lists 43 Tier 4 v2 problems and has released two publicly. [Erdős methodology](https://epoch.ai/benchmarks/frontiermath-erdos) · [Paper, sections 3.1 through 3.5](https://arxiv.org/html/2609.25050v1) · [Tier 4 v2](https://epoch.ai/benchmarks/frontiermath-tier-4-v2)

## Frozen inputs

The September 1 scaffold commit captures the paper-era configuration. On October 6 the project moved all 68 items into a newer Formal Conjectures checkout. Keep the data and verifier revisions together when comparing results. [Pinned benchmark configuration](https://github.com/epoch-research/LeanOpenProblems/blob/77882c437ca1dfefab3b27fa00f1d29788100311/configs/bloom68.yaml) · [October migration](https://github.com/epoch-research/LeanOpenProblems/commit/0cc3d23)

| Upstream Bloom subset | Statements | Distinct problem numbers | Formal Conjectures revision |
| --- | ---: | ---: | --- |
| `erdos` | 50 | 48 | `488aade228ec37880b8fec178c173c07d279bb53` |
| `erdos_autoformalized` | 18 | 17 | `9cbe1d3c12998c786b7c2cd99ce28a21b6631f66` |

Both use Lean 4.27.0 and Mathlib `a3a10db0e9d66acbebf76c5e6a135066525ac900`. Problem 508 contributes the three possible chromatic numbers 5, 6 and 7. Problem 713 contributes two parts. The manifest preserves each target's declaration, source path, byte-level source hash and solver-input hash. Epoch strips the leading copyright block when present and passes the resulting sketch to the solver and checker. Every emitted sketch was compared byte for byte with the pinned upstream normalization. The original statement files, notices and licenses remain available from the source repository. [50-statement selection](https://github.com/epoch-research/LeanOpenProblems/blob/77882c437ca1dfefab3b27fa00f1d29788100311/apn/data/erdos/subsets/bloom_selection.json) · [18-statement selection](https://github.com/epoch-research/LeanOpenProblems/blob/77882c437ca1dfefab3b27fa00f1d29788100311/apn/data/erdos_autoformalized/subsets/bloom_selection.json) · [Upstream dataset reader](https://github.com/epoch-research/LeanOpenProblems/blob/77882c437ca1dfefab3b27fa00f1d29788100311/apn/dataset.py)

Run acquisition on the evaluator. Only give a worker its own `Submission/Spec.lean` inside its network-isolated project. The example keeps the evaluator checkout and sibling inputs outside that worker's filesystem.

```sh
git clone --filter=blob:none --no-checkout https://github.com/epoch-research/LeanOpenProblems.git /tmp/epoch-erdos
python3 -B -m evals.erdos.cohort audit --upstream /tmp/epoch-erdos
python3 -B -m evals.erdos.cohort prepare --upstream /tmp/epoch-erdos --output /tmp/erdos-inputs
```

`prepare --item Erdos86.erdos_86` limits materialization to one case. A partial Git clone may fetch missing blobs on the evaluator during the first audit. Without `--upstream`, preparation retrieves only the selected immutable statement URLs and checks both fingerprints. Preserve upstream notices and licenses when redistributing the original material.

## Verification

The official Dockerfile pins Comparator `19e111e2141cf333c7daff0f64c5f24acc91dd2e`, lean4export `cacf989bd75f608700820f6afc595f32e7a99a4d` and Landrun `811cfff51ceaf3d9843708aa6d22e9b84ccac8b4`. The exporter builds against the project's Lean 4.27.0. Comparator builds with its own 4.34.0-rc2 kernel. This adapter builds the Comparator target from the pinned Git tree, records the resulting image ID and runs one fresh networkless container per check. The ordinary host needs Python 3.10+, Git and Docker. Each FC revision needs a separate evaluator image. [Pinned Dockerfile](https://github.com/epoch-research/LeanOpenProblems/blob/77882c437ca1dfefab3b27fa00f1d29788100311/apn/lean/Dockerfile) · [Upstream checker](https://github.com/epoch-research/LeanOpenProblems/blob/77882c437ca1dfefab3b27fa00f1d29788100311/apn/checker.py)

```sh
python3 -B -m evals.erdos.verify preflight
for dataset in erdos erdos_autoformalized
do
    python3 -B -m evals.erdos.verify build --dataset "$dataset" --upstream /tmp/epoch-erdos || exit 1
    python3 -B -m evals.erdos.verify controls --dataset "$dataset" > "/tmp/$dataset-controls.json" || exit 1
done
python3 -B -m evals.erdos.verify verify --upstream /tmp/epoch-erdos \
    --item Erdos86.erdos_86 --claim disproof --submission /path/to/sealed/Spec.lean \
    --calibration /tmp/erdos_autoformalized-controls.json
```

The trusted side reconstructs `Challenge.lean` from the manifest and uses the declared polarity to select the original target or its named `.disproof`. It transfers only the owner's submitted source as `Solution.lean`. The nonprivileged Comparator checks the target's definition closure, allows only `propext`, `Classical.choice` and `Quot.sound`, and replays the proof through the kernel. An untouched placeholder in the unselected direction can remain outside the verified proof's dependency closure. The launcher checks effective Landlock file-write denial and restricts AF_UNIX sockets before elaboration. These runtime checks follow the maintainer's sandbox requirements. [Comparator guarantees and operating assumptions](https://github.com/leanprover/comparator#introduction)

Calibration exercises a valid proof, valid disproof, changed target, placeholder and extra axiom on synthetic equations. It is independent of the research cohort. A reusable receipt must match the complete expected control matrix, FC pin, immutable image ID, evaluator controller, verifier launcher and Docker host identity. Keep it in the evaluator's workspace. With no receipt, the command runs the controls first. The source SHA-256, selected target, verifier configuration and exit status identify each checked submission. The upstream Dockerfile uses tagged base images and Debian packages, so record the actual image ID for every experiment.

The branch workflow can exercise both FC profiles in parallel on separate standard Ubuntu runners. Each job builds its own pinned image, tests the five controls, and uploads a profile-specific receipt. Both profiles use the `FormalConjecturesUtil` import present in their original statements. For verifier changes, request the jobs with `workflow_dispatch` or include `[erdos-controls]` in the head commit message of a push touching the configured source paths. The ordinary unit tests run independently. A CI receipt applies to the identified run, commit, image and runtime. The control suite contains zero Erdős problem attempts. Archive both profile receipts before a dual-profile experiment. Both profiles passed all five synthetic controls on November 30, 2026. The [executed receipts and retained failures](results/20261130/README.md) record the exact calibrated code and images; no Erdős model attempt was run.

| Status | Meaning |
| --- | --- |
| `verified` | Comparator accepted the exact submitted target. |
| `rejected` | Comparator exited unsuccessfully or Docker recorded an out-of-memory termination after it started. |
| `invalid_submission` | The delivered source could not serve as the single UTF-8 Lean entry file. |
| `comparator_timeout` | Verification exhausted its one-hour limit after entering the checking phase. |
| `unverified` | A required artifact, tool, runtime property or control was unavailable. Preserve and report this infrastructure outcome separately. |

`preflight` reports host capabilities and Docker daemon reachability. The control suite establishes readiness on the actual verifier image. The trusted supervisor records when the Comparator binary has launched and its actual process return code, including negative signal codes. The receipt also records Docker's terminal exit and OOM flag. A launcher failure before Comparator starts leaves the submission unverified. After launch, a nonzero Comparator exit or confirmed out-of-memory termination is a failed check. A post-launch timeout has its own outcome. On November 30, 2026, this workspace had no Docker client or daemon, Lean, Lake, Sage or Comparator. Its Landlock ABI query returned `ENOSYS`. A separate outer namespace probe also failed to set up a complete isolated filesystem. The local validation covered the 68 real input files and the controller's failure handling. It produced no formal submission scores.

## Budget and interpretation

This implementation prepares the full cohort and verifies individual sealed Lean files. Executing the planned 136 attempts still requires isolated solver containers with Lean, an owner-artifact handoff from each model arm, and a controller that enforces and meters the aggregate budget across workers.

Epoch's paper-era setting gives each conjecture one autonomous agent attempt with up to 72 working hours and $300 at actual model prices. Its solver has an isolated Lean and Sage environment, an offline literature snapshot and access to verifier feedback. A two-arm 68-case experiment has 136 planned attempts. Match total resources per arm including consultations, retries and final owner integration. Record available token categories, spend, working time and hardware. The session-hosted mailbox exposes no trustworthy token or dollar meter. Comparisons there can match event or worker-time allowances and must identify that different measurement. The detailed paired design specifies the native baseline, missing outcomes and the partial-progress assessment. [Paired protocol](../../docs/core-next-evaluation.md) · [Official settings](https://epoch.ai/benchmarks/frontiermath-erdos)

Epoch's manually maintained October 29, 2026 snapshot listed 17 conjectures with published resolutions. It explicitly listed problems 1, 3, 74, 126, 138, 172, 181, 184, 371, 431, 508 (case 5), 548, 571, 821, 952, 970 and 1083. Keep this dated exposure information away from solvers. Report all 68, and separately report analyses using documented publication dates and the model's established training cutoff. The other 51 were unlisted in that snapshot. A current claim of new mathematical progress requires a fresh literature and formalization check after submissions are sealed. Natural-language arguments, auxiliary lemmas and independent reviews can document partial progress. They supply no points toward the 68 exact resolutions. [Epoch's dated solution register](https://epoch.ai/benchmarks/frontiermath-erdos) · [Paper limitations](https://arxiv.org/html/2609.25050v1)
