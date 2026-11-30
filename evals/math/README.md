# Mathematics evaluation

## Public FrontierMath high-tier cohort

The [executed session report](results/20261130/README.md) preserves the actual
submissions, scores and cost records. Its [Artin adjudication](results/20261130/artin-adjudication.md)
documents a defective density normalization in the supplied public statement.
The archived loader and frozen-key scorer intentionally preserve that original
experiment. Future use must distinguish this frozen reproduction from a newly
corrected, separately versioned question.

Native Sol answered all eight ArXivMath development questions correctly under the exact-integer metric (Wilson 95% interval 67.6% to 100%). The original integer holdout was suspended before its scores were opened. Its frozen manifest and selection rule remain available below. The revised comparison takes all five publicly released Tier 3 and Tier 4 examples from [Epoch AI's sample page](https://epoch.ai/frontiermath/tiers-1-4/benchmark-problems). Three examples are Tier 3 and two are Tier 4. They provide five paired case studies with an externally assigned difficulty level. They cannot establish accuracy on Epoch's private benchmark or a stable population success rate.

The questions and published results are credited to Epoch AI and its contributing mathematicians under the [Creative Commons Attribution 4.0 license](https://creativecommons.org/licenses/by/4.0/). The BMO problem is credited by Epoch to Paata Ivanisvili. The original Artin problem thanks David Matolcsi for pointing out a typo. This editorial acknowledgment is preserved in the manifest and removed from solver input. The mathematical statements retain their published wording. The [pinned transcription](https://github.com/AnyEvalOrg/eval-frontiermath-public/tree/356143df9ecc151519a1231705143a4847cefde9) supplies the machine-readable content. The loader verifies compressed and uncompressed SHA-256 digests before emitting statement-only JSONL. Run data preparation outside solving sessions.

~~~sh
python3 -B evals/math/frontier.py --output /path/to/solver-inputs/frontier.jsonl --manifest /path/to/frontier-manifest.json
diff evals/math/frontier-manifest.json /path/to/frontier-manifest.json
python3 -B evals/math/frontier_score.py --arm sol=/path/to/sol.json --arm native=/path/to/astra.json --arm core=/path/to/core.json --compare native core
~~~

For offline use, both commands accept <code>--archive FILE</code> or <code>--archive -</code> for the original gzip stream on stdin. The archive contains the public keys and belongs with the evaluator. Subjects receive one question at a time. The grader reports each tier and all five items. Four references are exact integers. The symbolic reference is compared with exact rational and quadratic-field arithmetic over finite sums of exponentials. Numerical proximity never certifies equivalence. An unrecognized but potentially meaningful formula is recorded for blinded mathematical adjudication and excluded from scored pairs until that adjudication is documented. The standard-library evaluator is specific to these published final answers. No model-generated Python is evaluated.

## Original ArXivMath integer pilot

The original experiment measured exact final answers on a frozen slice of research mathematics. Its development set calibrated GPT-6.2 Sol on the actual interface. The planned primary comparison was native GPT-6.2 Astra versus a core research episode with Astra as owner and Sol as driver. These configurations can differ in both calls and model composition.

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
