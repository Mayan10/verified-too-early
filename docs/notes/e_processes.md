# E-processes

**Module:** `verified_too_early.stats.eprocess`.

## What an e-process is

An **e-value** for a null $H_0$ is a nonnegative statistic $E$ with $\mathbb{E}_P[E] \le 1$ for
every $P \in H_0$. Large values are evidence against $H_0$; by Markov's inequality,
$P(E \ge 1/\alpha) \le \alpha$.

An **e-process** is a sequence $(K_t)$ that is an e-value at every stopping time. The simplest
case is a **test supermartingale**: $K_0 = 1$, $K_t \ge 0$, and
$\mathbb{E}[K_t \mid \mathcal{F}_{t-1}] \le K_{t-1}$ under the null. For these, **Ville's
inequality** (Ville, 1939) bounds the whole path at once:

$$\Pr_{H_0}\Bigl(\exists t \ge 1 : K_t \ge \tfrac{1}{\alpha}\Bigr) \le \alpha .$$

This is why an e-process can be monitored after every observation, and the monitoring can stop
whenever convenient, without inflating the type I error. Naive peeking with p-values does not
have this property.

## Testing by betting

The null here is $H_0: \mathbb{E}[X_t \mid \mathcal{F}_{t-1}] \le m_0$ for every $t$, with
$X_t \in [0, 1]$. A gambler starts with wealth 1 and at each step bets a fraction
$\lambda_t \ge 0$ that may depend only on $X_1, \dots, X_{t-1}$:

$$K_t = \prod_{i=1}^{t} \bigl(1 + \lambda_i (X_i - m_0)\bigr).$$

Under $H_0$, $\mathbb{E}[1 + \lambda_t (X_t - m_0) \mid \mathcal{F}_{t-1}] \le 1$ because
$\lambda_t \ge 0$, so $K_t$ is a test supermartingale. Bets are capped at $c / m_0$ with
$c = 1/2$, so every factor is at least $1 - c > 0$ (Shafer and Vovk, 2019; Ramdas et al., 2023;
Waudby-Smith and Ramdas, 2024).

Bet strategies (Q7), using the predictable regularised estimates
$\hat\mu_{t} = \bigl(\tfrac12 + \sum_{i \le t} X_i\bigr)/(t+1)$ and
$\hat\sigma^2_{t} = \bigl(\tfrac14 + \sum_{i \le t} (X_i - \hat\mu_i)^2\bigr)/(t+1)$:

| Strategy | Bet $\lambda_t$ (before clipping to $[0, c/m_0]$) | Role |
|----------|------------------------------------------|------|
| constant | $c / (2 m_0)$ | baseline |
| aGRAPA | $\dfrac{\hat\mu_{t-1} - m_0}{\hat\sigma^2_{t-1} + (\hat\mu_{t-1} - m_0)^2}$ | primary, bounded data |
| predictable plug-in | $\sqrt{\dfrac{2 \log(1/\alpha)}{\hat\sigma^2_{t-1}\, t \log(t+1)}}$ | primary, bounded data |

aGRAPA approximates the bet that maximises the expected log growth of wealth; it bets zero
when the running mean is at or below $m_0$. The predictable plug-in bet shrinks like
$1/\sqrt{t \log t}$ and is the bet behind the predictable plug-in confidence sequences of
Waudby-Smith and Ramdas (2024).

## Mixtures

**Mixture over bet sizes.** An average of test supermartingales is a test supermartingale, so

$$K_t^{\mathrm{mix}} = \frac{1}{J} \sum_{j=1}^{J} \prod_{i \le t} \bigl(1 + \lambda^{(j)} (X_i - m_0)\bigr),
\qquad \lambda^{(j)} = \frac{c}{m_0} \cdot \frac{j}{J},$$

is an e-process. It is a robustness check against having to choose one bet (the method of
mixtures, Robbins, 1970).

**Beta mixture for binary data.** For $X_t \in \{0, 1\}$ and $H_0: p \le p_0$, mix the
likelihood ratio over a prior $\pi$ = Beta$(a, b)$ truncated to $[p_0, 1]$:

$$K_t = \frac{\int_{p_0}^{1} q^{S_t} (1-q)^{t - S_t} \, d\pi(q)}{p_0^{S_t} (1-p_0)^{t - S_t}}
= \frac{B(a + S_t, b + t - S_t)\, \bigl(1 - I_{p_0}(a + S_t, b + t - S_t)\bigr)}
{B(a, b)\, \bigl(1 - I_{p_0}(a, b)\bigr)\, p_0^{S_t} (1 - p_0)^{t - S_t}},$$

where $S_t$ is the number of successes and $I$ the regularised incomplete beta function. For a
single $q \ge p_0$, the one-step ratio has expectation $1 + (p - p_0)\bigl(q/p_0 - (1-q)/(1-p_0)\bigr) \le 1$
under any $p \le p_0$, so each ratio is a test supermartingale for the whole composite null, and
so is the mixture. Truncating the prior is what makes this hold; an untruncated prior would
only give validity at $p = p_0$. The default is $a = b = 1$.

## What the tests check

- Bets are predictable (changing $X_t$ does not change $\lambda_1, \dots, \lambda_t$).
- Wealth stays finite and positive at extreme data.
- Under the null (Bernoulli at and below $m_0$, and Beta data), $\mathbb{E}[K_T] \le 1$ and
  $\Pr(\sup_t K_t \ge 1/\alpha) \le \alpha$ hold within Monte Carlo error, for every strategy.
- The Beta mixture closed form matches numerical integration.

## References

- Ville, J. (1939). *Étude critique de la notion de collectif*. Gauthier-Villars.
- Robbins, H. (1970). Statistical methods related to the law of the iterated logarithm.
  *Annals of Mathematical Statistics*, 41(5).
- Shafer, G., and Vovk, V. (2019). *Game-Theoretic Foundations for Probability and Finance*.
  Wiley.
- Ramdas, A., Grünwald, P., Vovk, V., and Shafer, G. (2023). Game-theoretic statistics and safe
  anytime-valid inference. *Statistical Science*, 38(4).
- Waudby-Smith, I., and Ramdas, A. (2024). Estimating means of bounded random variables by
  betting. *Journal of the Royal Statistical Society, Series B*, 86(1).
