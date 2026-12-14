# Hostile ICML review: strongest case for rejection

**Recommendation: Reject.**

## Summary

The paper studies whether anytime-valid tests prevent claims from being verified before a scale
dependent effect disappears. Its simulations confirm that e-processes control false rejection of
the stated all-scales null, while naive repeated tests do not, and also show that a test of “the
claim holds at some observed scale” does not imply the claim holds at later scales. This is
correct, but the central negative result appears to follow from the null definition rather than
from a new statistical insight.

## Main reasons to reject

1. **The claimed gap is built into the estimand.** The e-process tests whether an effect has been
   positive at some point in the observed history. A sequence that first has a positive mean and
   later has a non-positive mean is outside the all-time null. Its early rejection is therefore
   not a type-I error. The paper repeatedly emphasizes this distinction, but its main empirical
   result is a simulation of that logical fact. A useful paper would define and solve a target
   that penalizes stale evidence or certifies the current scale.
2. **The methodological contribution is unclear.** The e-processes, confidence sequences,
   Bonferroni correction, and group-sequential baselines are existing methods. The paper combines
   them in a scale narrative but does not yet provide a new guarantee or a decision procedure
   suited to claims that can fade.
3. **The real-data component cannot validate the main phenomenon.** The verdict snapshot has no
   scale measurements. `toy` does not say whether evidence supported or contradicted a claim.
   `judged_at` is when a judge processed a logbook, not when an experiment ran. Thus the verdict
   audit can measure disagreement and label mixtures, but cannot show that a claim appeared
   verified at a small scale and then failed at a larger one. Artifact case studies would be
   hand-selected and too small to support population claims.
4. **The claim filter is weakly validated.** A lexical screen can catch a size mention in
   experimental setup without selecting a claim whose truth depends on scale. Until the blind
   hand-check reports precision and recall, analyses of its selected subset risk being about the
   filter rather than scale-dependent claims.
5. **The simulation summary is mixture-dependent.** Premature verification and survival depend
   on the chosen fade rates, onset distribution, per-step sample size, bounded distribution, and
   equal weighting of cells. The headline “gap” is not a universal frequency. The current
   abstract's broad language risks turning a design-specific stress test into a general empirical
   claim.
6. **Some classical comparisons are not calibrated on equal terms.** The group-sequential
   procedures use normal approximations and estimated standard deviations; their observed error
   rates exceed nominal in some bounded settings. Any apparent power comparison is therefore
   difficult to interpret as a clean efficiency trade-off.
7. **There is no compelling evidence that the proposed framework changes practice.** The paper
   needs a worked protocol that tells a practitioner when to say “verified,” how the decision
   changes when evidence fades, and what error guarantee attaches to both confirming and
   withdrawing that statement. A post-hoc warning that the original guarantee does not cover
   future scales is not enough.

## What would change my recommendation

Make current-scale status part of the decision rule, with a transparent guarantee for both
verification and withdrawal; compare it to the existing one-shot and non-revocable rules on the
same replicates; demonstrate its delay and false-revocation costs; and sharply limit conclusions
from the verdict audit to what its labels and timestamps actually encode. If that extension is
not sufficiently distinct from sequential change-point detection via confidence sequences, the
paper should instead be framed as a careful negative-result / evaluation paper and judged on the
quality of its preregistered stress tests and real artifact evidence.

