# What the first math trials established

**The adaptive harness returned the same frozen exact-answer score as direct Astra on five public FrontierMath cases. It did not call a driver on any of them.** This measures the behavior of the one-owner path under this task and prompt. These cases did not test whether a driver can rescue an incorrect adaptive owner. The two commitment-review experiments tested what an explicitly requested review could add. [Experiment amendment](../evals/math/session-amendment-20261130.md) · [Frozen scores](../evals/math/results/20261130/frontier-score.json)

| Observation | Interpretation |
| --- | --- |
| Direct Sol, direct Astra and adaptive core each scored 4/5. | The same item accounts for every missed key. On each of the other four, including both Tier 4 items, all three submitted an exact answer recognized by the scorer. |
| All three identified the fixed-denominator defect in the Artin statement. | Independently assigned calls gave a valid mathematical reason the requested integer is undefined. This is behavior of all three configurations. The stored score and the separate source adjudication answer different questions. |
| Adaptive owners requested zero checks out of five. | The system avoided five default review calls. This observation says little about how often a confident owner can miss a consequential weakness. |
| On the two Tier 4 submissions, both review prompts accepted both shared owner prefixes. | Four actual Sol calls produced four reviews and no owner continuation. The 15 initial solves plus these four reviews count as 19 distinct calls. Shared owner prefixes count once in that total. |

The reviews sometimes added mathematical evidence despite leaving the answers unchanged. On the elliptic-curves problem, one reviewer checked the radial series cancellation numerically and recomputed the polynomial by another route. On the BMO problem, one reviewer tested a shortcut that would split an interval directly at the variance cap, explained why it can fail, and checked why the owner's strict-bound limiting argument avoids that obstruction. The scope of this evidence is limited to the steps checked. [Artin adjudication](../evals/math/results/20261130/artin-adjudication.md)

## Limits and stopping decision

The June ArXivMath integer calibration yielded 8/8 for direct Sol. The originally selected 16 integer holdouts and eight extension items stayed unexecuted. The five revised cases constitute the entire *public* Tier 3 and Tier 4 sample. A public sample can be familiar to a model. Neither publication date nor correct reproduction identifies prior exposure. The sample supplies no estimate of a near-40% Sol success rate on genuinely unseen research mathematics. One changed answer would move the four-item unaffected score by 25 percentage points. Identical outcomes on all pairs give no empirical separation of the systems and cannot establish noninferiority.

The fixed five-case comparison ends with its registered review branches. Adding the only two October integers from the older manifest would provide two recent examples under the same narrow answer-type filter. Their publication dates, intrinsic difficulty and possible exposure would remain entangled. That comparison would spend additional calls without isolating either novelty or verification quality. Token counts were unavailable on this host. Reported response times include host overhead.

## A separate proof diagnostic

The archived Astra owner gave 45 for the sum of all zero indices of a generating function. It exhibited five exact zeros and excluded others through one million, explicitly leaving the infinite tail open. Two Sol reviewers received that same sealed answer in isolation. The original call added no cost to the audit. We selected this case because its proof obligation was known. It supplies no estimate of how often a reviewer will improve a proof. [Original submission and audit provenance](../evals/math/results/20261130/proof-audit/audit.json)

Both branches kept 45. The v1 reviewer independently checked the finite range using a second modulus and derived an exact partition identity. It returned `PROBE`. The subsequent Astra owner still left the tail open. Its 860.25 seconds of observed wall time exceeded its nine-minute soft allowance and included an operator interruption and a seal-only follow-up. The v2 reviewer returned `ACCEPT` with a new analytic argument for strict coefficient signs at *every* index from one million onward. A bounded independent review reproduced the generating-function reduction, phase and decisive error margins, and found the tail argument consistent with the finite certificate. This supports a substantive repair in the reviewer record. The engine retained the original owner's explicitly finite answer. The audit used two Sol reviews and one Astra continuation. Its unequal resource use and single selected item preclude ranking the prompts. [Proof adjudication and limits of verification](../evals/math/results/20261130/proof-audit-adjudication.md) · [Resource receipts](../evals/math/results/20261130/proof-audit/costs.json)

## Recommended next changes

1. **Keep the single-owner default.** Use independent work when there is an identifiable check or a consequential commitment. The four additional Tier 4 reviews support charging their cost to the specific evidence they produced. They provide no basis for routinely reviewing every answer or preferring one driver prompt on accuracy.
2. **Represent the answer and its evidential status separately.** Today's engine stores the owner text, final line and execution decision. A future proof-sensitive episode should be able to preserve a numerical candidate, the domain actually verified, and the outstanding step. An extremum may have a construction but no matching upper bound. Finite enumeration may establish a finite prefix but leave the universal statement open. A machine-checked certificate, a model's review, and an unresolved lemma should remain distinguishable.
3. **Give a challenged problem statement a separate disposition.** A claim that a premise or definition is inconsistent should point to the served text and a counterexample or argument. Preserve the original benchmark score and record any later adjudication alongside it. Extracting an integer from anywhere in Sol's Artin discussion would silently substitute its answer to a different question.
4. **Return consequential new evidence to the owner.** The v2 reviewer supplied an entire tail argument under `ACCEPT`, which scheduled no continuation. A future decision should carry a separate indication that the evidence supporting the claim has materially changed. Keep the reviewer artifact intact. When that evidence would promote a finite observation to a universal claim, route it to the owner or a suitable verifier before updating the claim. Routine confirmations can still close in one call. Independently sampled development audits can expose omissions that an owner never flags.
5. **Evaluate repairs on cases with independent verification.** Use withheld or newly generated cases with validated answers and, where feasible, checkable witnesses or proofs. Include known-good and materially incomplete arguments. Measure valid repairs, spurious revisions, evidence gained, and resource use. When evaluating the benefit of another model call, include an independent native self-check using a comparable allowance. These recommendations were made after the first math trials; they are not retrospective changes to their protocol or scores.

## Subsequent iteration

The opt-in `v3` policy addresses the observed evidence-adoption defect using the
existing two driver actions. `ACCEPT` means that the existing owner submission is
sufficient. A material new justification, including a proof of a previously open
tail when the numerical answer stays the same, calls for `PROBE` and an owner
continuation. A requested investigation that reaches the per-item limit remains
unresolved. This is an implemented routing change, not evidence of improved
mathematical accuracy. The original `v1` and `v2` prompts and archived outcomes
remain the historical record.

The [next evaluation protocol](core-next-evaluation.md) fixes the 68-statement
FrontierMath Erdős cohort, requires independently checked proofs or disproofs,
and compares consultation against a strong owner's continued work under the same
total allowance. It also separates ordinary coding overhead and interrupted-run
recovery from mathematical success. The [Erdős integration](../evals/erdos/README.md)
records source identity, readiness and verifier controls. None of the 136 planned
solver attempts has run. Their resolution rates remain unmeasured.
