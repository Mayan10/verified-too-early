# Decisions

Two kinds of entries:

- **Engineering decisions (E)** are made during implementation to keep moving. They can be revisited.
- **Scientific questions (Q)** decide what the results mean. Each lists options and a recommendation,
  and stays **OPEN** until the author decides. No experiment depending on an open question is run.

## Engineering decisions

| ID | Decision | Rationale |
|----|----------|-----------|
| E1 | uv for environments, hatchling build backend, `uv.lock` committed | Reproducible installs with one tool; lockfile pins every transitive dependency. |
| E2 | Local default Python 3.12 (`.python-version`); CI on 3.11 and 3.12; `requires-python >=3.11` | Matches the brief; 3.12 is the newest version tested in CI. |
| E3 | ruff (lint and format, line length 100), mypy in strict mode, pytest | Catch errors early in statistical code where silent bugs are costly. |
| E4 | All paths and seeds in `verified_too_early.config`; base seed `2026`; independent streams via `make_rng(*keys)` using `numpy.random.SeedSequence` spawn keys | Results do not depend on run order or parallelism; one place to change a seed. |
| E5 | Makefile targets for unbuilt phases exit non-zero with a message | `make all` must never appear to succeed when steps are missing. |
| E6 | Pull requests are merged with merge commits | Keeps each granular commit visible in history. |
| E7 | Property-style tests in Phase 2 will be Monte Carlo checks with fixed seeds; `hypothesis` will be added as a dev dependency only if a test genuinely needs generated inputs | Keeps dependencies minimal. |

## Scientific questions

### Q1. Where is the verdict data, and what does it contain? (OPEN, blocking Phase 1)

The brief refers to the Hugging Face ICML 2026 reproduction verdict data. No copy exists in this
repository and its location, format and schema are unknown here. Nothing will be assumed about it.

**Needed from the author:** the URL or local path, and (if known) the unit of a row and the
columns. Answers to Q2 to Q4 depend heavily on this.

**Sub-question that decides the Phase 3 design:** does the data record outcomes at *several scales
per claim* (for example results at multiple model sizes, checkpoints or seed counts), or only a
*final verdict per claim or paper*? If only final verdicts exist, there is no within-claim
sequence to monitor, and the real-data analysis needs a different design (for example, treating
the original paper's reported scale and the reproduction's scale as a two-point sequence, or
pairing the verdict data with per-scale numbers reported in the papers).

### Q2. What is a "claim"? (OPEN)

| Option | Description |
|--------|-------------|
| A | Paper-level headline claim (one per paper). |
| B | Individual quantitative claim, e.g. "method X beats baseline Y on benchmark Z by a margin". |
| C | Claim and scale axis pair (the same claim along model size and along data size counts twice). |

**Recommendation:** B, if the data resolves claims at that level, since a verdict is only
meaningful for a specific, falsifiable statement. C only as a secondary analysis.

### Q3. What is "scale", and what is the sequential index? (OPEN)

| Option | Description |
|--------|-------------|
| A | One recorded scale axis per claim (parameters, compute, data size, checkpoint step), ordered increasing; each scale point is one "look". |
| B | A canonical common axis (for example log compute) across claims, so claims are comparable. |
| C | Independent replications (seeds) as the sequential index, with scale held fixed. |

**Recommendation:** A as primary, since it matches "looks verified at small scale, fails at larger
scale" most directly. C answers a different question (is the claim verified at a fixed scale) and
is a useful contrast in simulations.

### Q4. How does a "verdict" map to numbers? (OPEN)

| Option | Description |
|--------|-------------|
| A | Binary: reproduced = 1, not reproduced = 0; inconclusive cases dropped. |
| B | Ordinal mapped to [0, 1], for example reproduced 1, partial 0.5, failed 0. |
| C | Verdict used only as the external ground truth ("did the claim hold at the larger scale?"), while the monitored stream consists of per-scale effect measurements. |

**Recommendation:** C if per-scale measurements exist (see Q1), otherwise A. Partial verdicts
should be analysed both ways (as held and as failed) as a sensitivity check rather than given an
arbitrary 0.5.

### Q5. What null hypothesis is tested? (OPEN, most important)

Let $X_s \in [0,1]$ be the observation at scale step $s$ (for example a rescaled effect of the
claimed method over its baseline) and $m_0$ the value at which the claim is "not true" (for
example $m_0 = 1/2$ for a win rate). "Verified" means rejecting a null of no effect.

| Option | Null | Comment |
|--------|------|---------|
| A | $H_0: \mathbb{E}[X_s \mid \mathcal{F}_{s-1}] \le m_0$ for every $s$ (the claim fails at every scale so far) | Standard null for betting e-processes on bounded data; Ville's inequality gives anytime-valid type I error control. |
| B | $H_0$: the claim fails at the *largest* scale (or at some scale) | This is the null that really matches "verified too early", but it is not testable from small-scale data alone without assumptions linking scales (for example monotone or smooth trends in log scale). |
| C | Option A plus monitoring for a later failure (for example a change detection or forgetting e-process run after verification) | Adds a revocation mechanism for claims that hold early and fail later. |

**Important caveat for the paper.** A claim that holds at small scale and fails at large scale is
*not* in the null of option A. So an anytime-valid test under option A does not, by itself,
guarantee that claims verified early keep holding later. What it does guarantee is that
peeking across scales does not inflate the false verification rate for claims that never held.
Whether it also reduces "verified too early" failures in practice is an empirical question, which
is exactly what Phase 3 should measure rather than assume.

**Recommendation:** A as the primary test (it is what the theory guarantees), C as the main
extension, and B discussed explicitly as a limitation, unless the author wants to commit to a
model of how effects change with scale.

### Q6. How are observations bounded? (OPEN)

Betting e-processes and the confidence sequences planned here need bounded observations.

| Option | Description |
|--------|-------------|
| A | Binary outcomes (claim holds at this scale or seed: yes or no). |
| B | Effect size clipped to an a priori range $[a, b]$ and rescaled to $[0, 1]$. |
| C | Sign of the effect only. |

**Recommendation:** B with the range fixed before seeing data and reported, A as the binary
special case. C discards information.

### Q7. Which test statistic or betting strategy is primary? (OPEN)

The wealth process is $K_t = \prod_{s \le t} \bigl(1 + \lambda_s (X_s - m_0)\bigr)$ with
predictable bets $\lambda_s \in [0, 1/m_0)$ (one-sided). Candidates:

| Option | Strategy |
|--------|----------|
| A | Fixed bet $\lambda$ (simple, but sensitive to the choice of $\lambda$). |
| B | Predictable plug-in or aGRAPA bets (Waudby-Smith and Ramdas, 2024). |
| C | Online Newton step bets (as used for testing by betting, e.g. Shekhar and Ramdas, 2023). |
| D | Mixture over a grid of fixed bets (average of A over $\lambda$), and a conjugate Beta mixture for binary data. |

**Recommendation:** B as primary for bounded data, D as the primary for binary data and as a
robustness check, A and C in the ablations.

### Q8. Significance level (OPEN)

**Recommendation:** $\alpha = 0.05$ as primary (verify when $K_t \ge 1/\alpha = 20$), with
sensitivity analysis at $\alpha \in \{0.01, 0.1\}$.

### Q9. What is "naive early verification"? (OPEN)

| Option | Description |
|--------|-------------|
| A | Peeking: after each scale step, run a fixed-sample test (t-test or binomial test) on all data so far, and declare verified at the first $p < \alpha$. |
| B | Smallest-scale only: a single fixed-sample test at the first scale. |
| C | Point estimate above $m_0$ at the first scale, with no test. |

**Recommendation:** A as the main baseline (it is the practice anytime-valid methods are designed
to fix), B as a secondary baseline. C is too weak to be a fair comparison.

### Q10. What is the ground truth for "failed later"? (OPEN, depends on Q1)

| Option | Description |
|--------|-------------|
| A | The final reproduction audit verdict. |
| B | The effect at the largest available scale is at or below $m_0$. |

**Recommendation:** A, since it is external to the monitored data and avoids using the same
observations both to verify and to judge. B as a sensitivity check if per-scale data exists.

### Q11. Simulation design (OPEN, needed for Phase 2)

Proposed regimes for the mean effect $\mu(s)$ as a function of scale step $s$:

1. Null: $\mu(s) = m_0$ (type I error).
2. True claim: $\mu(s) = m_0 + \delta$ for fixed $\delta > 0$ (power).
3. Scale-dependent false claim: $\mu(s)$ starts above $m_0$ and decreases in $\log s$, crossing
   $m_0$ (the "verified too early" case).
4. Late-emerging claim: $\mu(s)$ starts at $m_0$ and increases.

Observations Bernoulli$(\mu(s))$ and Beta with mean $\mu(s)$. Up to 1000 looks; 10,000
replicates for type I error estimates (Monte Carlo standard error about 0.002 at a true rate of
0.05).

**Recommendation:** adopt these four regimes; exact trend parameters to be fixed in the Phase 2
simulation note before running.

### Q12. Multiplicity across claims (OPEN)

| Option | Description |
|--------|-------------|
| A | Per-claim level $\alpha$ only. |
| B | Also control the false discovery rate across claims with e-BH (Wang and Ramdas, 2022). |

**Recommendation:** A as primary (the question is about individual claims), B as a secondary
analysis, since e-values make this easy.

### Q13. Phase 3 metrics (OPEN, to be specified before Phase 3)

Candidate primary metric: among claims declared verified at an early scale by a procedure, the
fraction that later failed (by the Q10 ground truth), reported for naive peeking and for the
anytime-valid procedure, with confidence intervals. Secondary: the fraction of claims that held
that each procedure verified, and the scale at which verification occurred. Final definitions
will be written here and approved before any real-data experiment is run.

## References

These are cited above or will be used in the method notes.

- Ville, J. (1939). *Étude critique de la notion de collectif*. Gauthier-Villars.
- Darling, D. A., and Robbins, H. (1967). Confidence sequences for mean, variance, and median.
  *Proceedings of the National Academy of Sciences*, 58(1).
- Armitage, P., McPherson, C. K., and Rowe, B. C. (1969). Repeated significance tests on
  accumulating data. *Journal of the Royal Statistical Society, Series A*, 132(2).
- Howard, S. R., Ramdas, A., McAuliffe, J., and Sekhon, J. (2021). Time-uniform, nonparametric,
  nonasymptotic confidence sequences. *Annals of Statistics*, 49(2).
- Wang, R., and Ramdas, A. (2022). False discovery rate control with e-values. *Journal of the
  Royal Statistical Society, Series B*, 84(3).
- Ramdas, A., Grünwald, P., Vovk, V., and Shafer, G. (2023). Game-theoretic statistics and safe
  anytime-valid inference. *Statistical Science*, 38(4).
- Shekhar, S., and Ramdas, A. (2023). Nonparametric two-sample testing by betting. *IEEE
  Transactions on Information Theory*. TODO: verify citation (volume and issue).
- Waudby-Smith, I., and Ramdas, A. (2024). Estimating means of bounded random variables by
  betting. *Journal of the Royal Statistical Society, Series B*, 86(1).
- Grünwald, P., de Heide, R., and Koolen, W. (2024). Safe testing. *Journal of the Royal
  Statistical Society, Series B*. TODO: verify citation (volume and issue).
- Hugging Face ICML 2026 reproduction audit. TODO: verify citation (link to be supplied by the
  author).
