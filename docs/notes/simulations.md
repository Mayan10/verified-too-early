# Simulation design (Track A)

Fixed on 2026-11-30, before any simulation was run (DECISIONS.md, Q11). Any later change to a
grid below must be logged in DECISIONS.md.

## Common structure

- **Null value:** $m_0 = 1/2$ (for example a win rate of the claimed method against its baseline,
  or a rescaled effect whose midpoint means no effect).
- **Scale steps:** $S = 20$, with nominal scale $s_k = 2^{k-1}$ for $k = 1, \dots, 20$, so each step
  doubles the scale and "linear in $k$" means "linear in $\log_2$ scale".
- **Observations per step:** $n = 25$ (for example evaluation items or seeds), so $T = 500$.
- **Mean at step $k$:** $\mu(k)$, constant within a step and clipped to $[0.05, 0.95]$.
- **Families:** binary, $X \sim \mathrm{Bernoulli}(\mu(k))$; bounded,
  $X \sim \mathrm{Beta}\bigl(\kappa\mu(k), \kappa(1-\mu(k))\bigr)$ with $\kappa = 4$.
- **Truth:** the claim holds at step $k$ iff $\mu(k) > m_0$, written $h(k) = 1$.
- **Levels:** $\alpha = 0.05$ primary; $\alpha \in \{0.01, 0.1\}$ for the no-effect, true-claim
  ($\delta = 0.1$), and reference fade ($r = 0.02$, $k_{\mathrm{on}} = 5$) settings.
- **Seeds:** data for a setting, cell, and family come from
  `make_rng(200, setting, cell, family)`; the same data are used for every method and every
  $\alpha$ (common random numbers).

## Settings

The null setting is labelled `no_effect` in code and outputs, because CSV readers such as
`pandas.read_csv` turn the string `null` into a missing value (renamed on 2026-11-30 before any
result was used; nothing else changed).

| Setting | $\mu(k)$ | Grid | Replicates |
|---------|----------|------|-----------|
| no_effect | $1/2$ | none | 10,000 |
| true | $1/2 + \delta$ | $\delta \in \{0.05, 0.1\}$ | 10,000 |
| fade | $1/2 + \delta - r \max(0, k - k_{\mathrm{on}})$, $\delta = 0.1$ | $r \in \{0.005, 0.01, 0.02, 0.05, 0.1\}$, $k_{\mathrm{on}} \in \{1, 3, 5, 10\}$ | 2,000 per cell |
| late | $1/2$ for $k < k_{\mathrm{on}}$, then $1/2 + \delta$, $\delta = 0.1$ | $k_{\mathrm{on}} \in \{5, 10, 15\}$ | 2,000 per cell |
| noise_growth (bounded only) | null and true ($\delta = 0.1$) means, with $\kappa(k) = 4 \cdot 2^{-(k-1)/4}$ | none | 10,000 |
| misdeclared_range (bounded only) | true mean $1/2$; raw support is $[-\varepsilon, 1]$ but declared $[0, 1]$, observations clipped to $[0, 1]$ | $\varepsilon \in \{0, 0.05, 0.1, 0.2\}$ | 10,000 |

In the fade setting the claim holds at the largest scale iff $r (20 - k_{\mathrm{on}}) < \delta$;
so $r = 0.005$ is a control that fades but survives, and every other rate fails by step 20.

In `misdeclared_range`, raw data are $Y = -\varepsilon + (1 + \varepsilon) B$ with
$B \sim \mathrm{Beta}$ of concentration 4 and mean $(1/2 + \varepsilon)/(1 + \varepsilon)$, so
$\mathbb{E}[Y] = 1/2$ exactly (the claim is null). Procedures see $X = \mathrm{clip}(Y, 0, 1)$,
whose mean exceeds $1/2$. This tests what happens when the boundedness assumption is wrong and
the data are clipped, which is common practice.

`noise_growth` makes the variance rise towards its Bernoulli maximum as scale grows, with the
mean unchanged.

## Methods

| Method | Binary data | Bounded data |
|--------|-------------|--------------|
| peeking | exact binomial test at level $\alpha$ at every step | $t$-test at level $\alpha$ at every step |
| bonferroni | binomial at $\alpha/20$ | $t$ at $\alpha/20$ |
| pocock, obf | $z$ with null sd $1/2$ | $z$ with running sample sd |
| e_constant, e_agrapa, e_prpl | betting e-process, cap $0.5/m_0$ | same |
| e_mixture | mixture over 20 constant bets | same |
| e_beta | Beta(1, 1) mixture truncated to $[m_0, 1]$ | not applicable |

Classical methods look at the end of each step. E-processes are monitored after every
observation, and the verification step is the step containing the first crossing.

## Metrics

The five metrics of DECISIONS.md ("Metrics"), computed per setting and cell from the
verification times $\tau$ of each method:

1. survival rate $\mathrm{Surv}_P(t)$, see the population below;
2. premature verification rate $\mathrm{PVR}_P(t) = \Pr(\tau \le t,\ h(S) = 0)$;
3. time to verification: median and quartiles of finite $\tau$, and $\Pr(\tau = \infty)$;
4. power $\Pr(\tau \le t)$ when $h(k) = 1$ for every $k$;
5. type I error $\Pr(\tau \le t)$ against $t$ in the no-effect setting.

Within one simulation cell every replicate has the same truth, so $\mathrm{Surv}_P(t)$ is 0 or 1
there. Survival is therefore computed on a declared **claim population**: the 20 fade cells plus
the true-claim setting with $\delta = 0.1$, with equal weight per cell (2,000 replicates each).
The result depends on this mixture, and is reported as such.

**Secondary, descriptive:** the **stale verification rate** $\Pr(\tau \le S,\ h(\tau) = 0)$, the
probability of being verified at a step where the claim no longer holds at that step (possible
because the e-process accumulates evidence from earlier steps).

All proportions carry 95% Wilson intervals.

## Outputs (`results/sim/`)

| File | Content |
|------|---------|
| `config.json` | every parameter above, seeds, package version, runtime |
| `curves.csv` | $\Pr(\tau \le k)$ for $k = 1..20$ per setting, cell, family, $\alpha$, method |
| `metrics.csv` | one row per setting, cell, family, $\alpha$, method: rate of ever verifying, PVR, stale rate, time to verification |
| `survival.csv` | $\mathrm{Surv}_P(t)$ (exact and cumulative) and $\mathrm{PVR}_P(t)$ on the claim population |
| `trajectories.csv` | log wealth paths of a few replicates (true, fade, no-effect settings) for figures |
| `cs_example.csv` | one fade path: scale-local and pooled betting CS, and the pooled fixed-sample $t$ interval, at the end of each step |
