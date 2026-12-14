# Proposed extension: revocable current-scale verification

**Status: approved for evaluation on 2026-12-14.** Use `alpha_V = 0.05` for verification and
`alpha_R = 0.05` for revocation, with `alpha_R / 20` spent at each registered scale. The user
selected the Hoeffding CS for its vectorized implementation. The combined wrong-action bound is
`alpha_V + alpha_R = 0.10` under the conditions below.

## Rule

Keep the registered e-process and its original first-crossing time. Add a second state to the
decision: *revoked at scale k* if the current-scale confidence sequence's upper endpoint is at
or below the null boundary, (U_k \le m_0). The current-scale sequence uses only observations
from that scale. Spend a separate revocation error budget \(\alpha_R\) across the known finite
scale grid using the existing `scale_local_cs(..., alpha_weights=...)` mechanism. The original
verification error budget remains \(\alpha_V\).

## Guarantee and assumptions

Assume observations are bounded in the registered range and the confidence-sequence conditions
hold within each scale (the current implementation assumes a constant mean within a scale; the
between-scale means may vary). If the weights are nonnegative and sum to at most one, the union
bound gives simultaneous coverage of every scale's mean with probability at least
\(1-\alpha_R\). Consequently, the probability of revoking at any scale where the claim truly
holds, \(\mu_k > m_0\), is at most \(\alpha_R\). The original e-process still has probability
at most \(\alpha_V\) of verifying under its all-observed-scales null. A union bound therefore
limits either kind of wrong action to \(\alpha_V+\alpha_R\) in the relevant regimes.

The rule says nothing about unobserved scales. It does not promise to revoke every fading claim:
the upper confidence bound may cross below \(m_0\) late or not at all. It also does not replace
the original “holds at some observed scale” interpretation of a crossing.

## Expected price

- **Power / delay:** spending \(\alpha_R\) across scales widens the confidence sequences. A
  genuinely faded claim may take more observations to revoke or remain active through the
  horizon. The separate verification process still pays its original anytime-validity cost.
- **False revocations:** a claim whose mean stays above \(m_0\) can be falsely revoked with
  probability at most \(\alpha_R\); the finite-scale spending rule can be conservative.
- **Interpretation:** the method detects observed current-scale failure. It is not a guarantee
  that an effect will persist to a future, unobserved scale.

## Prior work and novelty risk

This idea is close to existing sequential change-point methods. Shekhar and Ramdas construct
sequential change detectors by checking forward and backward confidence sequences for
intersection; they establish false-alarm and detection-delay guarantees. Their paper explicitly
includes a simpler forward-CS inconsistency detector with a false-alarm guarantee. Therefore a
confidence-sequence-based withdrawal rule is not, by itself, a novel contribution. The possible
distinction here is the paired *claim verification plus current-scale revocation* protocol for
scale-indexed claims and its comparative evaluation, but that may be too incremental for ICML.

Primary source: [Shekhar and Ramdas, *Sequential Changepoint Detection via Backward Confidence
Sequences*, ICML 2023](https://proceedings.mlr.press/v202/shekhar23a.html).

## Preregistered evaluation choice

Evaluate the extension on the same seeded simulation streams, without changing the primary
simulation outputs or claims. For binary data use the registered Beta-mixture e-process; for
bounded data use the registered aGRAPA e-process. A revocation can occur only at a later scale
than verification. Report false revocation for always-holding claims, the proportion of verified
fading claims later revoked, and the timing of revocation. This is a secondary evaluation of an
approved proposal, so it does not replace or alter the original simulation preregistration.

