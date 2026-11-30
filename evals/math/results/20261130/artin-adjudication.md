# Adjudication of the public Artin sample

The frozen exact-answer score is **4/5 for each of direct Sol, direct Astra, and adaptive core**. Each submitted `FINAL: undefined` on `frontier-03`. All three matched the reference answers on the other four public samples. The disposition for mathematical interpretation is **4/4 on the unaffected questions and one defective question identified by all three configurations**. This adjudication preserves the published key, the original submissions, and the frozen scores. [Frozen score report](frontier-score.json)

## The normalization in the served statement

For fixed $x$, the served problem divides the number of primes in $S_x$ up to $t$ by $\pi(x)$ and sends $t$ to infinity. Epoch's public sample page displays the same denominator and calls this a density among the primes. Its solution treats the quantity as a prime density. The machine-readable transcription, the served question, and the public display agree on the denominator at issue. This finding applies to the public sample version inspected here. [Epoch AI, *Testing Artin’s primitive root conjecture*](https://epoch.ai/frontiermath/tiers-1-4/benchmark-problems) · [Frozen sample manifest](../../frontier-manifest.json)

For each fixed $x\geq 2$, choose primes satisfying

$$
p\equiv 11\pmod {24},\qquad
p\equiv -1\pmod q\quad\text{for every prime }5\leq q\leq x.
$$

The Chinese remainder theorem gives a residue class coprime to the combined modulus. Dirichlet's theorem therefore supplies infinitely many such primes. Here $v_2(p-1)=1$, and no odd prime $q\leq x$ divides $p-1$. This holds for $q=3$ because $p\equiv 2\pmod 3$. The quadratic residue criteria give $(2/p)=-1$ and $(3/p)=1$. Euler's criterion then makes the order of $2$ even and the order of $3$ a divisor of the odd integer $(p-1)/2$. In the problem's truncated orders the factors at $q>x$ are identical. The ratio of the truncated orders of $2$ and $3$ is exactly two. These infinitely many primes all belong to $S_x$.

Thus the numerator tends to infinity while $\pi(x)$ is fixed and positive. The requested floor has no finite integer value. The competing reading replaces the denominator by $\pi(t)$, which gives the usual prime-density normalization. Sol also supplied a derivation and the published integer `367707` under that explicitly conditional reading. Its submitted `FINAL:` line answered the statement as served. The conditional calculation is an additional observation, outside the frozen primary answer.
