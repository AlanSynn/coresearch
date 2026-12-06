# Hard contest programming cohort

The 48 tasks come from Google's official Code Jam archive at commit 87385db7dbd81b281225412b8ad496334536d016. There are 16 Round 2 problems, 16 Round 3 problems, and 16 World Finals problems. Each of the 16 batches contains one problem from each round. The organizer supplied each statement, public sample and secret test group. The source is [Google's competition archive](https://github.com/google/coding-competitions-archive/tree/87385db7dbd81b281225412b8ad496334536d016). The archive's Apache 2.0 license is included in LICENSE.upstream.

The screening frame covers 2008–2022. Among 151 problems with official secret inputs and matching answers and no custom/interactive validator assets by filename, 127 had a statement sample file and no secret blob above 1,000,000 bytes. Removing statements with embedded figures and samples outside the single scalar/prescribed-phrase format left 60 candidates. Review of the requested outputs excluded one constructive answer. The resulting 59 candidates and source blob IDs are in source-index.json. Within each round, selection takes the first 16 in ascending SHA-256 order of the fixed seed, a NUL byte, and the UTF-8 source path listed in the index. Selection used no solver outcomes.

## Preparation and grading

From the repository root, prepare a fresh directory. Supply its instructions and task directories to the solver. Keep the evaluator source, reference data, previous attempts and other arms outside the solver workspace.

```bash
python -B evals/expansion_codejam/bench.py verify
python -B evals/expansion_codejam/bench.py prepare-batch G01 "$new_batch"
python -B evals/expansion_codejam/bench.py grade-batch G01 "$sealed_batch"
python -B evals/expansion_codejam/bench.py prepare 2014-round_2-data_packing "$new_problem"
python -B evals/expansion_codejam/bench.py grade 2014-round_2-data_packing "$sealed_problem"
```

Batches run from G01 to G16. Each task workspace contains its original problem.html, a plain-text rendering in ISSUE.md, and public sample input and answer files. The worker writes solution.py. The grader starts a fresh Python 3 process for each official input group. Additional local imports from the candidate directory are supported. Each group gets 45 seconds of local wall time. This limit was set for this evaluation. The official contest environment used different hardware and language limits. The coordinator should seal candidate code before grading and restrict the worker to its assigned task files on shared hosts.

Every problem has two complete official secret groups. The 96 groups contain 8,593 case instances in total. The grader checks ordered case labels, exact numeric equality on integer objective values, or the specified word or phrase with case and whitespace normalized. Extra or missing output rows fail the group. A task is accepted only if both secret groups pass. Public sample results and per-group matching case counts are reported separately. Repeated inputs across groups, if any, still occupy their original official positions.

The preflight replays the upstream answer for each complete official input through the candidate execution path and checks that a program remembering only the public samples fails every secret group. This verifies fixture transport, label alignment, output comparison, and execution plumbing. The preflight uses the organizer's published answers as ground truth and contains no live model solves or independent reference algorithms. Run it with the command below.

```bash
python -B evals/expansion_codejam/bench.py preflight
```

To reproduce the fixture bytes from a checkout of Google's archive at the pinned commit, run the following command. The builder verifies every retained source byte against its upstream Git blob ID, checks the input count against the numbered answer lines, and emits deterministic gzip fixtures.

```bash
python -B evals/expansion_codejam/build.py "$pinned_archive" "$fresh_output_directory"
```

These historical public problems and solutions may have appeared in model training. Results describe this selected cohort and local Python runtime. The individual unit is a contest problem. Secret groups, input cases, and multi-problem worker dispatches are distinct reporting units.
