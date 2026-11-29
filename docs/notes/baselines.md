# Classical baselines

**Modules:** `verified_too_early.stats.fixed`, `verified_too_early.stats.sequential`.

All tests are one-sided for $H_0: \mu \le m_0$ against $H_1: \mu > m_0$, where $\mu$ is the mean
of observations in $[0, 1]$. Data arrive in scale steps; after step $k$ the procedure has seen
$n_k$ observations in total and may "look".

## Fixed-sample tests

- **Binary data:** the exact binomial test, $p = \Pr\bigl(\mathrm{Bin}(n, m_0) \ge S_n\bigr)$, where
  $S_n$ is the number of successes.
- **Bounded data:** the one-sample $t$-test, $t = (\bar X_n - m_0) / (s_n / \sqrt{n})$, with
  $p = \Pr(T_{n-1} \ge t)$.

Each is valid **only if $n$ is fixed in advance** and the test is run once.

## Naive peeking

Run the fixed-sample test after every step and declare "verified" at the first $p_k < \alpha$.
Each look spends up to $\alpha$, so the probability of ever rejecting a true null grows with
the number of looks $S$ and tends to 1 as $S \to \infty$ (by the law of the iterated
logarithm). Armitage, McPherson and Rowe (1969) computed this inflation for repeated
significance tests. This is the practice that "verified too early" describes.

## Bonferroni over scale steps

Test at level $\alpha / S$ at every look. By the union bound,
$\Pr(\exists k \le S: p_k < \alpha/S) \le \alpha$. It is valid for any dependence between
looks but conservative, and it requires $S$ to be known in advance.

## Group-sequential designs

With the $z$ statistic $Z_k = (\bar X_{n_k} - m_0)/(\sigma/\sqrt{n_k})$ and information
$I_k \propto n_k$, under $H_0$ the partial sums behave like Brownian motion observed at
$I_1 < \dots < I_S$. Boundaries $b_k$ are chosen so that

$$\Pr_{H_0}\bigl(\exists k \le S : Z_k \ge b_k\bigr) = \alpha .$$

- **Pocock (1977):** a constant boundary, $b_k = c_P$.
- **O'Brien and Fleming (1979):** $b_k = c_B \sqrt{I_S / I_k}$, which is very strict early and
  close to the fixed-sample value at the last look.

The constant is found by root-finding on the crossing probability, which is computed by
recursive numerical integration of the density of the partial sum below the boundary
(the method of Armitage, McPherson and Rowe, 1969). The tests check the constants against the
published tables in Jennison and Turnbull (2000) to two decimals. For binary data the null
standard deviation $\sqrt{m_0(1 - m_0)}$ is used; for bounded data the running sample standard
deviation is plugged in.

## Why these are the fair competitors

Bonferroni and group-sequential designs **do** control the type I error over $S$ looks, unlike
peeking. Their cost is that $S$ (and, for group-sequential designs, the information at each look)
must be fixed before the data are seen, and they offer no guarantee if monitoring continues past
step $S$. The anytime-valid methods in this repository need neither.

## References

- Armitage, P., McPherson, C. K., and Rowe, B. C. (1969). Repeated significance tests on
  accumulating data. *Journal of the Royal Statistical Society, Series A*, 132(2).
- Pocock, S. J. (1977). Group sequential methods in the design and analysis of clinical trials.
  *Biometrika*, 64(2).
- O'Brien, P. C., and Fleming, T. R. (1979). A multiple testing procedure for clinical trials.
  *Biometrics*, 35(3).
- Jennison, C., and Turnbull, B. W. (2000). *Group Sequential Methods with Applications to
  Clinical Trials*. Chapman and Hall/CRC.
