# ArXivMath integer pilot

This experiment measures exact final answers on a frozen slice of research mathematics. The development set calibrates GPT-6.2 Sol on the actual interface. The primary comparison is native GPT-6.2 Astra versus a core research episode with Astra as owner and Sol as driver. It evaluates these complete configurations. Additional calls and heterogeneous models can contribute to a difference.

## Frozen inputs and credit

MathArena derives self-contained questions from recent mathematics papers. The four upstream editions are [June](https://huggingface.co/datasets/MathArena/arxivmath-0626), [August](https://huggingface.co/datasets/MathArena/arxivmath-0826), [September](https://huggingface.co/datasets/MathArena/arxivmath-0926), and [October 2026](https://huggingface.co/datasets/MathArena/arxivmath-1026). The questions and answers are by MathArena and its credited source-paper authors under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See [MathArena's methodology](https://matharena.ai/arxivmath/). Each source paper is identified in `manifest.json` and can be opened at `https://arxiv.org/abs/<source>`. Question text is unchanged. Filtering, splitting and opaque item labels are local modifications. Redistribution of extracted examples must retain the upstream attribution and data license.

The standard-library loader uses a [public JSONL snapshot](https://github.com/wenhaochai/llm-sampling/tree/c6e2d3ca8d11b80f29fccc75eb6f098b2dbb876f/data/raw) of those editions. It verifies all four pinned Git blob fingerprints and original row counts. This avoids a Parquet dependency. The manifest also fingerprints every selected statement and each solver-facing file.

| Split | Source | Number and use |
| --- | --- | --- |
| Development | June | 8 distinct papers for native Sol calibration and policy development |
| Primary holdout | August, September, October | 16 distinct papers for one preselected final policy comparison |
| Extension | August and September | 8 further papers for a separately reported, resource-dependent extension |

Eligibility requires a literal scalar integer reference, allowing common TeX wrappers. June had 17 eligible of 48, August 18 of 57, September 20 of 53 and October 2 of 47. Within each month questions are ordered by a fixed SHA-256 seed and their original index. The evaluation draws round-robin from October, September and August until 24 distinct source papers have been selected. It takes the first 16 as primary. No target-model output enters selection.

Produce solver files and check the committed manifest before opening any model session.

```sh
python3 -B evals/math/prepare.py --output /path/to/solver-inputs --manifest /path/to/generated-manifest.json
diff evals/math/manifest.json /path/to/generated-manifest.json
```

For offline reproduction pass `--sources DIR` with the four pinned JSONL files. Relay only the individual question and the common instructions. Keep source files, metadata, other submissions, and the answer key outside each solving workspace. Offline Python and installed mathematical libraries are allowed in all arms. Web search, source-paper lookup and access to other agents are excluded. A shared host with prompt-level restrictions does not provide OS-enforced isolation.

## Comparison

Fix model, effort, tool access, per-problem wall allowance, ordering and the policy for retries before the holdout. Give each actor a fresh context. Use the same problem and base instructions in each arm. Preserve each unedited submission, dispatch identity, requested route, effective route when observable and measured cost. Report actual provider calls and observed work. Extra review calls are additional compute even if the owner uses the same effort setting. If resource counters are unavailable, report them as unknown and qualify any compute-matched claim.

Tune only on development results. Freeze the chosen policy before opening held-out scores. Report each item once per arm in the primary analysis. Any repeat, prompt ablation or extension gets its own label and denominator. Report paired wins, losses, ties and unresolved cases. Native Sol accuracy and its interval describe this sample. Public data may have been seen before. Source-paper results and final answers can be disputed. Check a suspected key against the primary paper and report any adjudication separately from the frozen-key score.

## Scoring

After sealing model output, run `prepare.py` again with the same arguments and an additional `--key /path/to/evaluator-only/key.json`. Export individual run results using `python3 -m core export RUN`. For example, with two JSON exports:

```sh
python3 -B evals/math/score.py --split holdout --key /path/to/evaluator-only/key.json \
  --arm native=/path/to/native.json --arm core=/path/to/core.json --compare native core
```

The scorer takes the payload of the last physical line beginning `FINAL:` in each owner's original text and recognizes a signed decimal integer. It executes no model-generated code. A wrong integer, a malformed submission and exhaustion of an explicit solver deadline score zero. Incomplete runs, execution failures and stops are reported separately. The report includes confirmed correct over planned, accuracy on scored cases with a Wilson 95% interval, and an exact two-sided McNemar comparison on completed pairs. Read these small-sample intervals in light of the fixed difficulty and month selection. Sum of reported call durations measures agent work. It differs from end-to-end elapsed time when calls overlap. Answer grading alone cannot certify a proof or a novel result. This budget and grader differ from MathArena's official evaluation.
