# Confidence sequences

**Module:** `verified_too_early.stats.cs`.

## What a confidence sequence is

A $(1-\alpha)$ **confidence sequence** (CS) is a sequence of intervals $C_1, C_2, \dots$ such that

$$\Pr\bigl(\mu \in C_t \text{ for all } t \ge 1\bigr) \ge 1 - \alpha .$$

The guarantee is **time-uniform**: it holds simultaneously over all times, so the interval can
be reported after every observation and at a data-dependent stopping time. A fixed-sample
confidence interval only guarantees $\Pr(\mu \in C_n) \ge 1 - \alpha$ for one $n$ fixed in
advance (Darling and Robbins, 1967; Howard et al., 2021). The running intersection
$\bigcap_{s \le t} C_s$ is also a CS and is never wider.

## Constructions (Waudby-Smith and Ramdas, 2024)

**Predictable plug-in Hoeffding.** With deterministic weights
$\lambda_t = \min\bigl(\sqrt{8 \log(2/\alpha) / (t \log(t+1))}, 1\bigr)$,

$$C_t = \frac{\sum_{i \le t} \lambda_i X_i}{\sum_{i \le t} \lambda_i}
\pm \frac{\log(2/\alpha) + \sum_{i \le t} \lambda_i^2 / 8}{\sum_{i \le t} \lambda_i}.$$

It follows from Hoeffding's lemma, which makes $\exp\bigl(\lambda (X - \mu) - \lambda^2/8\bigr)$
a supermartingale factor for $X \in [0, 1]$, plus Ville's inequality on each side at level
$\alpha/2$. It ignores the variance, so it is loose for low-variance data.

**Hedged capital (betting).** For each candidate mean $m$, run two bettors, one betting that
the mean is above $m$ and one that it is below:

$$K_t^{\pm}(m) = \prod_{i \le t} \bigl(1 \pm \lambda_i^{\pm}(m) (X_i - m)\bigr), \qquad
C_t = \Bigl\{ m : \tfrac12 K_t^{+}(m) + \tfrac12 K_t^{-}(m) < \tfrac{1}{\alpha} \Bigr\},$$

with predictable plug-in bets $\lambda_t = \sqrt{2 \log(2/\alpha) / (\hat\sigma^2_{t-1} t \log(t+1))}$
capped at $c/m$ and $c/(1-m)$ (here $c = 1/2$). At the true mean, the hedged capital is a test
supermartingale, so Ville's inequality gives coverage. Because it adapts to the variance, it is
typically much tighter than Hoeffding. It is computed on a grid of 1,000 candidate means, padded
by half a grid cell, and reported as the hull of the non-excluded points (conservative if that
set is not an interval).

Waudby-Smith and Ramdas (2024, Section 4.4) define the hedged capital using the maximum
$\max\{\theta K_t^{+}, (1-\theta) K_t^{-}\}$. The repository instead uses the equal-weight
mixture $\tfrac12 K_t^{+} + \tfrac12 K_t^{-}$. Each component is a test supermartingale at the
candidate mean, so their average is also a test supermartingale and gives valid coverage. The
average is no larger than the maximum, so it can exclude fewer candidate means and produce a
wider confidence sequence. We refer to the implementation as the mixture confidence sequence;
it is a valid variant, not an exact reproduction of the paper's hedged-capital construction.

## Scale-local confidence sequence (Q5, guarantee layer)

All of the above assume one fixed mean. Under scale dependence the mean changes between scale
steps, so a CS pooled over all scales covers a moving target and can exclude the mean at the
current scale. The **scale-local** CS restarts at each scale step and uses only that step's
observations, so it covers the mean **at that scale**, uniformly over time within the step.

To cover every step simultaneously, spend $\alpha w_k$ at step $k$ with $\sum_k w_k \le 1$
(argument `alpha_weights`); the union bound then gives joint coverage $1 - \alpha$. By default
each step uses the full $\alpha$, which is the right choice when only the most recent scale is
reported.

## What the tests check

- Hoeffding: the probability of ever missing the true mean is at most $\alpha$ within Monte
  Carlo error (4,000 replicates of 500 observations).
- Betting: the same, checked directly by evaluating the hedged capital at the true mean.
- The betting CS contains the sample mean, shrinks over time, and is narrower than Hoeffding on
  low-variance data.
- The scale-local CS covers each step's mean when the mean jumps between steps; the pooled CS
  does not.

## References

- Darling, D. A., and Robbins, H. (1967). Confidence sequences for mean, variance, and median.
  *Proceedings of the National Academy of Sciences*, 58(1).
- Howard, S. R., Ramdas, A., McAuliffe, J., and Sekhon, J. (2021). Time-uniform, nonparametric,
  nonasymptotic confidence sequences. *Annals of Statistics*, 49(2).
- Waudby-Smith, I., and Ramdas, A. (2024). Estimating means of bounded random variables by
  betting. *Journal of the Royal Statistical Society: Series B (Statistical Methodology)*,
  86(1), 1–27. https://doi.org/10.1093/jrsssb/qkad009.
