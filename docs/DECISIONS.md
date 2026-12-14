# Decisions

Two kinds of entries:

- **Engineering decisions (E)** are made during implementation to keep moving. They can be revisited.
- **Scientific questions (Q)** decide what the results mean. Each lists the options considered, the
  recommendation, and the author's decision with its date. A question stays **OPEN** until the
  author decides, and no experiment depending on an open question is run.

Items marked **REPORT BACK** must be reported to the author before anything is built on them.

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
| E8 | Binomial proportions in all reported tables carry 95% Wilson score intervals | Well behaved near 0 and 1, which is where error rates live. |

### 2026-12-14: revocable verification extension (approved for evaluation)

Use the registered verification level `alpha_V = 0.05` and a separate revocation level
`alpha_R = 0.05`, uniformly spent across the 20 registered scale steps (`alpha_R / 20` per
step). Use the vectorized Hoeffding confidence sequence within each scale. Revoke only at a
later scale than the initial e-process verification, when that scale's upper confidence endpoint
falls at or below `m0`. Report the combined bound `alpha_V + alpha_R = 0.10` for either a false
verification under the all-scales null or a false revocation at a scale where the claim holds.
This is approved as an evaluated extension, not as a novelty claim. The assumptions and limits
in `EXTENSION_PROPOSAL.md` apply.

### 2026-12-14: Track B label-noise sensitivity

For sensitivity (c) in Q4, independently flip each decisive claim judgement (`verified` or
`falsified`) to its opposite with probability 0.05, 0.10, or 0.20. Keep `toy` and `inconclusive`
unchanged and count them as not verified in the primary binary summary. Use a fixed seed derived
from the registered base seed, run 1,000 perturbation replicates per rate, and report the mean and
2.5th/97.5th percentiles of the fraction of selected scale-dependent claims with conflicting
decisive labels after perturbation. This is a sensitivity illustration under
symmetric independent errors, not an estimate of judge accuracy or a correction to the labels.
Raw verdict labels are not e-values; e-BH will only be applied to valid e-values from a procedure,
not to counts or binary verdicts.

## Decision log

### 2026-11-30: author answers to Q1 to Q13

The author answered every open question on this date. The decisions are recorded under each
question below, and the three-track Phase 3 design and the metric definitions are recorded in
their own sections.

## Scientific questions

### Q1. Where is the verdict data, and is there a scale sequence?

**Status: DECIDED 2026-11-30 (source); REPORT BACK after the schema audit.**

**Source (author).** The Hugging Face ICML 2026 Open Reproductions challenge: organisation
`ICML-2026-agent-repro`, challenge Space `ICML-2026-agent-repro/challenge`, described in the
Hugging Face post "What We Learned by Reproducing 2,200 papers from ICML". Verdicts were frozen in
a public dataset at challenge close. The exact dataset repo id was not known to the author and was
not to be guessed; it is to be located with `huggingface_hub` by listing the organisation's repos,
inspecting the challenge Space, and following links. If it cannot be located, or needs
authentication, stop and report.

**Working assumption (author).** Do not assume a scale sequence exists. Per the public
description, verdicts are per claim and per logbook, with labels `verified`, `falsified`, `toy`
(evidence at reduced scale) and `inconclusive`. The post describes about 6,816 logbooks over
2,226 papers and 35,908 judged claims; many papers have several independent teams, and 242 papers
have teams with opposite verdicts. These figures are the author's reading of the post; the audit
reports the counts actually found in the data. Treat the data as final verdicts only until the
schema audit shows otherwise.

**The audit must report back:**

1. the fields available, and any timestamps, team or logbook ids, and scale or tier fields;
2. whether any per-claim ordered scale axis or sequence exists;
3. counts by label, by paper, and by claim;
4. the number of claims with at least two logbooks, and with both a toy and a non-toy verdict;
5. how many claims look quantitative and scale-dependent, using a rule written down before
   looking at outcomes (see Q2).

### Q2. What is a "claim"?

Options considered: A, paper-level headline claim; B, individual quantitative claim; C, claim and
scale axis pair. Recommendation was B.

**Status: DECIDED 2026-11-30.** B, with a filter. Use the Hugging Face claim ids. Many claims
(proofs, qualitative statements) are not scale-dependent, so restrict the analysis to the
scale-dependent quantitative subset selected by a rule fixed before looking at outcomes (Q1, item 5).

### Q3. What is "scale", and what is the sequential index?

Options considered: A, the claim's own recorded scale axis in increasing order; B, a canonical
common axis; C, seeds as the index. Recommendation was A.

**Status: DECIDED 2026-11-30.** A, conditional on the data. For verdict data the axis may only be
toy then full. For Track C the axis comes from scale sweeps found in logbook artifacts. The axis
name and its units are recorded per claim.

### Q4. How does a "verdict" map to numbers?

Options considered: A, binary; B, ordinal in [0, 1]; C, verdict as external ground truth with
per-scale measurements as the monitored stream. Recommendation was C if per-scale data exists,
otherwise A, with partial verdicts analysed both ways.

**Status: DECIDED 2026-11-30.** Approved, with the label treated as noisy. The judge is a language
model, the Hugging Face post documents at least one false falsification, and teams disagree on
some papers. Required sensitivity analyses:

- (a) only claims with unanimous verdicts across teams;
- (b) conflicted claims reported as their own category;
- (c) a simple label-noise sweep.

`toy` and `inconclusive` count as "not verified" in the primary analysis and as weak evidence in
the sensitivity analysis.

### Q5. What null hypothesis is tested?

Options considered: A, $H_0: \mathbb{E}[X_s \mid \mathcal{F}_{s-1}] \le m_0$ for every $s$ (the
claim fails at every scale observed so far); B, the claim fails at the largest scale; C, A plus
monitoring for later failure. Recommendation was A primary, C as extension, B as a limitation.

**Status: DECIDED 2026-11-30.** Do not commit to a model of how effects change with scale in the
headline result. Use null A, and state its meaning precisely everywhere it appears:

> Crossing the threshold $1/\alpha$ certifies that the claim holds at **at least one scale
> observed so far**, with type I error at most $\alpha$ at any stopping time. It does **not**
> certify that the claim survives at larger scales.

That gap is the "verified too early" phenomenon. It is the object of study, not a flaw to hide.

The analysis has three layers:

1. **Guarantee layer (rigorous).** The e-process for null A, plus a scale-local anytime-valid
   confidence sequence for the effect at the most recent scale, so that statements about the
   current scale are also covered.
2. **Empirical layer (measured, not assumed).** Phase 3 measures how often early verifications
   survive, using the metrics defined below, written down before anything is run.
3. **Simulation layer.** The fade settings show where the guarantee stops protecting and how
   large the gap is.

**Optional secondary extension**, only after the primary results: one clearly labelled parametric
drift model (for example, an effect decaying log-linearly in scale), reported as
assumption-dependent, with no guarantee claimed beyond its assumptions.

**Headline to write toward:** "Anytime-valid evidence is necessary but not sufficient for scale
robustness; we quantify the gap."

### Q6. How are observations bounded?

Options considered: A, binary; B, effect size clipped to an a priori range and rescaled to
[0, 1]; C, sign only. Recommendation was B, with A as the binary case.

**Status: DECIDED 2026-11-30.** Approved. The range is fixed before looking at results and logged
here per claim or per setting. Binary verdict outcomes are 0 or 1 and need no scaling.

### Q7. Which test statistic or betting strategy is primary?

The wealth process is $K_t = \prod_{s \le t} \bigl(1 + \lambda_s (X_s - m_0)\bigr)$ with
predictable bets $\lambda_s \in [0, 1/m_0)$.

**Status: DECIDED 2026-11-30.** Primary: predictable plug-in or aGRAPA bets for bounded data, and a
conjugate Beta mixture for binary data. Robustness checks: a constant-bet baseline and a mixture
over bet sizes. Online Newton step bets may be added in the ablations.

### Q8. Significance level

**Status: DECIDED 2026-11-30.** $\alpha = 0.05$ primary (verify when the e-process reaches
$1/\alpha = 20$), with sensitivity at $\alpha \in \{0.01, 0.1\}$.

### Q9. What is "naive early verification", and which classical competitors are used?

Options considered: A, peeking; B, smallest-scale only; C, point estimate only. Recommendation was
A, with B as secondary.

**Status: DECIDED 2026-11-30.** Peeking is included but is a strawman on its own, so the fair
classical competitors are also included:

- naive peeking: a fixed-sample test at level $\alpha$ after every scale step;
- Bonferroni over scale steps: each look at level $\alpha / S$ for a known number of scales $S$;
- group-sequential designs with Pocock and O'Brien-Fleming style boundaries for the known number
  of scales.

### Q10. What is the ground truth for "failed later"?

**Status: DECIDED 2026-11-30** as part of Q4: the audit verdict, treated as a noisy label, with
the sensitivity analyses listed under Q4. In simulation the ground truth is the known mean.

### Q11. Simulation design

**Status: DECIDED 2026-11-30.** The four settings are approved: null, true claim, claim that fades
with scale, and claim that appears late. Modifications:

- the fade setting becomes a sweep over **fade rate** and **fade onset scale**;
- one robustness setting where **noise grows with scale** or the **declared range is slightly
  wrong**, to test the boundedness assumption.

Exact parameter grids are fixed in `docs/notes/simulations.md` before the simulations run.

### Q12. Multiplicity across claims

**Status: DECIDED 2026-11-30.** Per-claim results are primary. e-BH (Wang and Ramdas, 2022) is the
secondary analysis; it is valid under arbitrary dependence between e-values, which matters because
claims within a paper are dependent.

### Q13. Metrics

**Status: DECIDED 2026-11-30.** The metric definitions are in the "Metrics" section below. They
were written before any simulation or real-data experiment was run.

## Pre-registered claim filter (fixed 2026-11-30)

Required by Q1 item 5 and Q2. The rule uses **only the claim text**, never the verdict, the
evidence text, or the logbook. It was written and committed before any per-claim outcome was
tabulated against it. (During data discovery, the overall label totals and about twenty claim
texts were seen; nothing was cross-tabulated with this rule.) It is a coarse screen, not a
classifier with known accuracy; its precision should be checked by hand on a random sample before
it is used to select Track C cases.

Matching is case-insensitive on the claim text.

**Quantitative (Q)** if either holds:

- the text contains a digit, or
- the text contains a quantitative comparison word: `outperform`, `improv`, `better`, `worse`,
  `higher`, `lower`, `faster`, `slower`, `reduc`, `increas`, `decreas`, `exceed`, `surpass`,
  `accuracy`, `error`, `loss`, `speedup`, `gain`, `rate`, `bound`, `complexity`, `regret`.

**Scale-referencing (S)** if any of these patterns matches:

1. explicit scaling language: the word `scale`, `scales`, `scaled`, `scaling`;
2. a comparative of size applied to a scale object: `larger|smaller|bigger|deeper|wider|more`
   followed by `model(s)`, `network(s)`, `dataset(s)`, `data`, `batch(es)`, `budget(s)`,
   `context`, `parameters`, `compute`, `layers`;
3. growth phrasing: `as <one or two words> grows|increases|decreases`, `with increasing|growing`,
   `grows`, `growth`;
4. a model or data size token: a number followed by `B`, `M`, `K` or `T` as a unit (for example
   `7B`, `1.3B`, `125M`), or the words `billion`, `million`, `parameters`, `tokens`, `FLOPs`;
5. asymptotic or rate language: `asymptotic`, `power law` or `power-law`, `polylog`,
   `sublinear`, `superlinear`, `linear in`, `quadratic in`, `exponential in`, `logarithmic`,
   `log(`, `O(`, `Õ(`, `Θ(`.

A claim is **quantitative and scale-dependent** if it is both Q and S. The exact regular
expressions live in `src/verified_too_early/data/claim_filter.py`, and that module's tests pin them
to the rule above.

## Phase 3 design (decided 2026-11-30)

There is no native scale sequence assumed in the verdict data, so Phase 3 has three tracks, each
labelled honestly in every output.

**Track A: simulation (primary evidence for the method).** All four settings from Q11 plus the
fade sweep and the robustness setting, with every method from Q7 and Q9.

**Track B: verdict-tier audit (descriptive, no e-process).** For claims with both toy and
full-scale verdicts, treat toy then full as a two-point scale. If timestamps exist, also order
independent logbooks in time. Measure how often a claim that was verified early was later
falsified or contested. Independent teams are not exchangeable draws from one effect, so no
e-process is run over them as if they were iid. This limitation is stated in the README.

**Track C: real scale-sweep case studies.** Genuine sweeps mined from logbook artifacts for a small
curated set (target 15 to 30 claims) selected by a rule fixed in advance, with provenance per case
(logbook URL and artifact id). Seed cases named in the Hugging Face post: the learning-augmented
paging paper (an additive term growing like $\log k$, visible only at large $k$, up to
$k = 1024$), and the attention / Frank-Wolfe paper (counterexample violations first appearing at
$t = 224$, about 3,800, and 6,416 steps). E-processes and confidence sequences are applied only
here, where a real sequence over scale exists.

### 2026-12-14: Track C case selection preregistration

The eligible unit is one unique paper–claim–axis sweep. It must meet all of these criteria using
source availability and extraction quality alone, without inspecting whether the outcome supports
or contradicts the claim:

1. It appears in a public logbook included in the frozen verdict snapshot.
2. A source-linked artifact reports at least three distinct, explicitly ordered values on a named
   scale axis, with units and a declared range.
3. It reports the same numeric metric for the same method and comparator at each value.
4. The logbook URL and artifact identifier can be recorded, and every extracted value can be
   checked against that artifact.
5. If multiple logbooks report the same paper, claim, axis, and measurement definition, retain the
   lexicographically smallest Hugging Face Space id that meets the evidence criteria. Do not
   select among duplicates based on verdict or direction of the results.

Enumerate and screen the complete candidate corpus. Rank eligible cases by the SHA-256 digest of
the canonical key `orid:claim_id:axis_name:measurement_definition`; take the first 30 by digest
order. This deterministic hash sample is the primary Track C set. It reduces discretion after
eligibility screening but is not a representative sample of ML research. Do not add named seed
cases by hand; include them only if selected by this rule. If fewer than 15 eligible cases exist,
report the actual count and reasons. Log every screened candidate and its inclusion or exclusion
reason before running any method on the extracted values.

### 2026-12-14: Track C raw-observation requirement (author approved)

For a case to be usable by the sequential methods, require source-verified repeated per-scale
block observations and a bounded transform specified before those methods are run. One aggregate
mean per scale, standard errors, and confidence intervals alone do not qualify. The author
approved this rule on 2026-12-14.

### 2026-12-14: Exploratory Track C transform (author approved)

During source screening, one candidate was found with 100 raw block means at each of four hidden
widths. The source and its existing summary report were read before specifying a transform.
Therefore any method comparison using this case must be reported as exploratory/post hoc, not
confirmatory preregistered evidence. The author approved the proposed transform on 2026-12-14. For
each stored `theta_00` block mean `y` at width `w`, set `X=1` if
`|y-first_order(w)| < |y-infinite_width(w)|`, `X=0` if the latter is smaller, and `X=0.5` for an
exact tie at stored full precision. Set `m0=0.5`; process the 100 blocks within each width in
stored order, with widths 32, 56, 100, and 220 in ascending order. The primary metric is
`theta_00`; do not analyze `theta_01`.

Apply the registered bounded-data methods to the same 400-value sequence at `alpha=0.05`. The
classical fixed-sample and group-sequential comparators inspect after each 100-observation width
block (four looks); use one-sided t statistics for the potentially nonbinary score and four-look
Pocock/O'Brien--Fleming boundaries with equal information increments. Monitor each e-process at
every observation, recording its first crossing and corresponding width. Run the Beta-mixture
e-process only if all scores are binary; otherwise mark it not applicable. For revocation, use the
same `alpha_R/20 = 0.0025` Hoeffding CS level at each observed width, even though only four of the
registered 20 scale budgets are used. Check for revocation only at later widths after a method's
crossing. Report this as one descriptive case, with no population estimate.

## Metrics

Fixed on 2026-11-30, before any simulation or experiment was run.

**Setup.** A claim is observed at scale steps $s = 1, \dots, S$ in increasing order. A procedure
$P$ (an anytime-valid method, or a classical competitor) produces a verification time

$$\tau_P = \min\{t \le S : P \text{ declares the claim verified after step } t\},$$

with $\tau_P = \infty$ if it never does. A procedure never revokes a verification in these metrics.
Let $h(u) \in \{0, 1\}$ indicate that the claim holds at scale $u$. In simulation,
$h(u) = \mathbb{1}\{\mu(u) > m_0\}$ for the known mean $\mu(u)$. In Tracks B and C, $h$ comes from
the verdict or the sweep measurement at that scale, as described for each track.

All probabilities below are estimated by proportions over simulation replicates or over claims,
with 95% Wilson intervals (E8).

1. **Early-verification survival rate at scale $t$:**
   $\mathrm{Surv}_P(t) = \Pr\bigl(h(S) = 1 \mid \tau_P = t\bigr)$, the fraction of claims first
   verified at step $t$ that still hold at the largest scale. Also reported cumulatively,
   conditioning on $\tau_P \le t$.
2. **Premature verification rate at scale $t$:**
   $\mathrm{PVR}_P(t) = \Pr\bigl(\tau_P \le t,\ h(S) = 0\bigr)$, the fraction of all claims that
   are verified by step $t$ but fail at the largest scale. When the claim fails at every scale,
   $\mathrm{PVR}_P(S)$ is the type I error.
3. **Time to verification:** the distribution of $\tau_P$ (median and quartiles among finite
   values, plus $\Pr(\tau_P = \infty)$), reported separately for claims with $h(S) = 1$ and
   $h(S) = 0$.
4. **Power:** $\Pr(\tau_P \le S)$ for claims that hold at every scale, and as a function of scale
   ($\Pr(\tau_P \le t)$ against $t$).
5. **Type I error against the number of looks:** $\Pr(\tau_P \le t)$ against $t$ for claims that
   fail at every scale.

All five metrics are compared across procedures on the same replicates or claims.

## References

- Ville, J. (1939). *Étude critique de la notion de collectif*. Gauthier-Villars.
- Darling, D. A., and Robbins, H. (1967). Confidence sequences for mean, variance, and median.
  *Proceedings of the National Academy of Sciences*, 58(1).
- Armitage, P., McPherson, C. K., and Rowe, B. C. (1969). Repeated significance tests on
  accumulating data. *Journal of the Royal Statistical Society, Series A*, 132(2).
- Pocock, S. J. (1977). Group sequential methods in the design and analysis of clinical trials.
  *Biometrika*, 64(2).
- O'Brien, P. C., and Fleming, T. R. (1979). A multiple testing procedure for clinical trials.
  *Biometrics*, 35(3).
- Howard, S. R., Ramdas, A., McAuliffe, J., and Sekhon, J. (2021). Time-uniform, nonparametric,
  nonasymptotic confidence sequences. *Annals of Statistics*, 49(2).
- Wang, R., and Ramdas, A. (2022). False discovery rate control with e-values. *Journal of the
  Royal Statistical Society, Series B*, 84(3).
- Ramdas, A., Grünwald, P., Vovk, V., and Shafer, G. (2023). Game-theoretic statistics and safe
  anytime-valid inference. *Statistical Science*, 38(4).
- Shekhar, S., and Ramdas, A. (2024). Nonparametric two-sample testing by betting. *IEEE
  Transactions on Information Theory*, 70(2), 1178–1203. https://doi.org/10.1109/TIT.2023.3305867.
- Shekhar, S., and Ramdas, A. (2025). Corrections to “Nonparametric two-sample testing by
  betting.” *IEEE Transactions on Information Theory*, 71(12), 9804–9806.
  https://doi.org/10.1109/TIT.2025.3614420.
- Waudby-Smith, I., and Ramdas, A. (2024). Estimating means of bounded random variables by
  betting. *Journal of the Royal Statistical Society, Series B*, 86(1).
- Grünwald, P., de Heide, R., and Koolen, W. (2024). Safe testing. *Journal of the Royal
  Statistical Society: Series B (Statistical Methodology)*, 86(5), 1091–1128.
  https://doi.org/10.1093/jrsssb/qkae011.
- Hugging Face. (2026, August 13). What We Learned by Reproducing 2,200 papers from ICML.
  https://huggingface.co/blog/icml-2026-open-reproductions.
