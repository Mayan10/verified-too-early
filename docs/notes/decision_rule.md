# Decision rule

**Module:** `verified_too_early.stats.decision`.

## The rule

Monitor the e-process $K_t$ after every observation. Declare the claim **verified** at the first
time $K_t \ge 1/\alpha$, and report the scale step that contains that observation:

$$\tau = \min\{k : \exists\, t \le n_k \text{ with } K_t \ge 1/\alpha\},$$

where $n_k$ is the number of observations seen by the end of scale step $k$, and
$\tau = \infty$ if the threshold is never reached. With $\alpha = 0.05$ the threshold is 20.

## What it certifies (Q5)

By Ville's inequality, under

$$H_0:\ \mathbb{E}[X_t \mid \mathcal{F}_{t-1}] \le m_0 \text{ at every step observed so far}$$

(the claim fails at every scale observed so far), $\Pr(\tau < \infty) \le \alpha$, whatever rule
is used to decide when to stop or how many scales to try.

So a verification certifies that **the claim holds at at least one scale observed so far**. It
does **not** certify that the claim holds at the current scale, or that it will hold at larger
scales. A claim that holds at small scale and fails at large scale is not in $H_0$; for it, an
early crossing is not an error of the test, but it is exactly a claim "verified too early".
How often that happens, and how long it takes to show up, is measured empirically (DECISIONS.md,
Metrics), not assumed.

For statements about the most recent scale, use the scale-local confidence sequence (see
`confidence_sequences.md`).

## References

- Ville, J. (1939). *Étude critique de la notion de collectif*. Gauthier-Villars.
- Ramdas, A., Grünwald, P., Vovk, V., and Shafer, G. (2023). Game-theoretic statistics and safe
  anytime-valid inference. *Statistical Science*, 38(4).
