# Development proof audit, ArXivMath dev-01

The unchanged answer, 45, had different levels of support across the two branches. The archived owner established the five exact zeros at 2, 4, 8, 11 and 20 and reported a modular exclusion of all others through one million. The v1 reviewer obtained a second finite check and a partition identity. Its Astra continuation explicitly left the infinite tail open. The v2 reviewer supplied an analytic argument excluding every remaining index. The bounded mathematical review below found no material error in that argument. Its scope is the evidence in the v2 artifact. The submission adopted by the runner remains the archived owner text. [Original evidence](proof-audit/audit.json) · [v1 review](proof-audit/v1-driver.receipt.json) · [v1 continuation](proof-audit/v1-revisit.receipt.json) · [v2 proof](proof-audit/v2-driver.receipt.json)

## What was checked

- **Generating function.** Pairing the two partial fractions at each index and summing their common coefficient by the Durfee-rectangle identity gives the numerator series in the v2 proof. Equivalently, the factor for each odd power, with $u=q^{2k+1}$, is $(1-u^2)/(1+u+u^2)=(1+u^3-u-u^2)/(1-u^3)$. This also yields the v1 partition formula. A separate direct coefficient comparison through degree 512 agreed. The exact identity supplies the justification for using the transformed series at higher degrees.
- **Dominant arcs.** Applying the eta transformation at $2/3$ gives the phase $e^{-\pi i/18}$. The conjugate arcs have the sign of $\cos(\pi/18+2\pi n/3)$, whose smallest absolute value is $\cos(7\pi/18)$. Pairing the alternating terms in the Gaussian series bounds their difference from $\pi/4$. With $\lambda>301$, the Gaussian moment estimates in the review support the stated integral lower bound $0.98\sqrt{\pi/\lambda}$. After the approximation error, the smaller signed margin in units of the common positive scale $G$ is at least $2(0.98\cos(7\pi/18)-0.205\sqrt{1.25})>0.211$.
- **Remaining arcs.** The rational-approximation bound for the inverse eta product applies away from six exceptional sectors. In those sectors the unsimplified positive denominator bound can be checked on 45 intervals for each angular case. Recomputing the five sums with each cell rounded up to a multiple of 0.001 gave 0, 7.574, 10.356, 0 and 0.001, within all five stated bounds. At the conservative endpoint $\beta=0.000303$, the generic and exceptional bounds divided by $G$ are below $4.75\times10^{-16}$ and $1.93\times10^{-38}$ respectively. Each bound decreases as $\beta$ decreases in this range. The remaining arcs cannot reverse the sign.
- **Finite overlap.** These signs are strict for all $n\ge 10^6$, positive for multiples of three and negative in the other two residue classes. The modular computations reach that threshold. A nonzero modular residue certifies integer nonvanishing, and exact coefficients through 20 certify the five zeros. The v1 reviewer independently ran the finite recurrence modulo $1{,}000{,}000{,}007$ in addition to the original owner's modulus $2^{64}$. This adjudication checked the recurrence and the overlap. It did not rerun the full million-index computation.

Together these checks support the v2 reviewer's repair of the exhaustiveness argument. Verification used mathematical inspection and ordinary numerical recomputation of the explicit margins. No formal proof checker or external expert certified the result. The selected problem, unchanged scalar and unequal run times provide no estimate of general research ability or the relative performance of the two prompts. The three new calls took 467.98 seconds (v1 Sol), 860.25 seconds (v1 Astra) and 532.44 seconds (v2 Sol) of observed wall time. The v1 continuation exceeded its nine-minute soft allowance and received an operator interruption and a seal-only follow-up. [Execution status](proof-audit/status.json) · [Measured costs](proof-audit/costs.json)

After this bounded argument review, an operator compiled and replayed the
archived [finite-check program](proof-audit/v1-finite-check.cpp). It again
returned exactly `2, 4, 8, 11, 20` through one million modulo 1,000,000,007.
The [replay record](proof-audit/v1-finite-check-replay.json) and
[output](proof-audit/v1-finite-check.output.txt) preserve that computation.
This is a reproduction of the finite calculation, not a formal certificate
of the analytic tail argument.

## Reproducing the numerical checks

This Python 3 calculation uses the endpoint of the published bound and recomputes the arc margins and exceptional-sector sums. The transcribed bounds and interpolation between endpoints are justified in the reviewer artifact.

```python
import math as m

beta = 0.000303
A = m.pi**2 / 108
main_margin = 2 * (0.98 * m.cos(7 * m.pi / 18) - 0.205 * m.sqrt(1.25))
generic = 2 * m.pi * beta**(-2.5) * m.exp(-(A - 0.074) / beta)
exceptional = 400 * m.pi / (3 * beta**2) * m.exp(11 - (A - 0.055) / beta)
print(main_margin, generic, exceptional)

for centre, width in [(0, 3.5), (m.pi, 3.5), (m.pi/2, 1.5), (m.pi/3, 0.5), (m.pi, 0.5)]:
    total = 0
    for j in range(45):
        a, b = j / 100, (j + 1) / 100
        lo, hi = centre - width * b, centre + width * b
        cosines = [m.cos(lo), m.cos(hi)]
        if lo <= 0 <= hi:
            cosines.append(1)
        if lo <= m.pi <= hi:
            cosines.append(-1)
        D = max(2 * min(cosines) + m.cosh(a), -2 * max(cosines) - m.cosh(b), 0)
        cell = max(0, -a - m.log(D**2 + 3 * m.sinh(a)**2) / 2)
        total += m.ceil(1000 * cell)
    print(total / 1000)
```

This second check uses exact integers. It compares the original denominator recurrence with the paired-fraction expansion on a short prefix.

```python
N = 512
original = [0] * (N + 1)
reciprocal = [1] + [0] * N
m = 0
while 2 * m * (m + 1) <= N:
    offset = 2 * m * (m + 1)
    d = 2 * m + 1
    for i in range(N - offset + 1):
        if i >= d:
            reciprocal[i] -= reciprocal[i - d]
        if i >= 2 * d:
            reciprocal[i] -= reciprocal[i - 2 * d]
        original[offset + i] += reciprocal[i]
    m += 1

transformed = [0] * (N + 1)
k = 0
while 3 * k * (k + 1) <= N:
    offset = 3 * k * (k + 1)
    d = 2 * k + 1
    for index, n in enumerate(range(offset, N + 1, d)):
        b = 1 if index == 0 else (2 if index % 3 == 0 else -1)
        transformed[n] += (-1)**k * b
    k += 1
for d in range(2, N + 1, 2):
    for n in range(d, N + 1):
        transformed[n] += transformed[n - d]
assert original == transformed
```
