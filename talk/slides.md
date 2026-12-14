---
marp: true
paginate: true
theme: default
title: Anytime Evidence and Scale Persistence
---

# Anytime Evidence Does Not Certify Scale Persistence

**Verified Too Early** · ICML 2027 draft talk · 15 minutes

Speaker note: State the narrow question. This talk is about the scope of the guarantee, not a claim that real ML findings commonly fail at scale.

---

## One crossing answers one question

The registered null says the effect is absent at every scale observed so far.

An e-process crossing rejects that all-scales null with anytime error control.

It certifies evidence at **at least one observed scale**. It does not promise persistence at later scales.

Speaker note: Give the audience the distinction before showing simulation results. Define the filtration and bounded observation assumption only as needed; the formal null and guarantee are in the paper.

---

## Repeated peeking and anytime validity behave differently under the null

![Type I error across looks](../docs/figures/type_i_error.png)

Speaker note: Read the null panel and point to the nominal 0.05 line. These estimates come from the registered binary no-effect simulation. Classical naive peeking inflates error, while the e-process stays controlled in these experiments. Bands are Wilson intervals.

---

## A fading effect can cross early and fail later

![Premature verification grid](../docs/figures/fade_grid.png)

Speaker note: The simulation defines ground truth at each scale. The heat varies by fade rate and onset, and by method. Emphasize that this is conditional on the specified synthetic mixture; it is not an estimate of frequency in the literature.

---

## What did the public verdict snapshot contain?

![Descriptive verdict audit](../docs/figures/verdict_audit.png)

Speaker note: The filter selected 2,723 of 10,925 text-linked claims. Some selected claims have verified and falsified labels across logbooks. `toy` has no direction and `judged_at` is not experiment time, so this audit cannot establish sequential fade.

---

## A separately budgeted monitor can revoke

![Revocation extension](../docs/figures/revocable_extension.png)

Speaker note: After primary verification at alpha 0.05, the registered extension spends alpha_R=0.05 uniformly over 20 scale-local Hoeffding intervals. Revoke only if a later upper endpoint is at or below m0. The bound for either specified wrong action is at most 0.10 by a union bound, given assumptions. Wider intervals can delay revocation. This is a transparent combination of known tools, not a novelty claim.

---

## What this evidence supports

- Anytime validity and scale persistence are different properties.
- Synthetic fade rates are measurable under a stated mixture.
- Repeated verdict labels are descriptive, not a scale sequence.
- One public source-checked sweep currently exposes 400 raw block means across four hidden widths; this is a single exploratory case, not a persistence estimate.

Speaker note: Leave time for the limitation. Track C's public-only scan encountered inaccessible repositories and rate limits. One candidate was found among 37 README keyword flags; triage recall is unknown. In the one case, all methods crossed at widths 32 or 56 and the later-width Hoeffding monitor revoked none. Its source and summary were read before the bounded transform was fixed, so these are exploratory/post hoc results, not a population rate.

---

## Takeaway

**A valid crossing is evidence against the registered null, not a certificate that the effect will survive a larger experiment.**

Speaker note: Close with the exact scope of the guarantee. Invite questions about the null, scale axis, and assumptions behind the extension.
