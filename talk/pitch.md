# Two-minute pitch

When a machine-learning result is checked repeatedly, an anytime-valid test protects against false rejection of its stated null at whichever stopping point the analyst chooses. But there is a separate question: does the effect remain as models, data, or compute get larger?

Our project studies that gap. We register simulations where the mean is constant, absent, late, or fades with scale. Under the simulated all-scales null, naïve repeated peeking accumulates false positives, while the e-process controls the specified error. In the fading cases, an early crossing can still be correct for the claim “the effect held at at least one scale we observed” even when it no longer holds at the largest scale.

We evaluate an explicit extension: after verification, monitor a scale-local Hoeffding confidence sequence with a separate error budget spread across the registered scales. A later upper bound below the threshold revokes the earlier status. The extension makes the cost visible: its intervals can be wide, so it can revoke late or miss a fade. This combines established methods and is not presented as a new change-detection result.

We also audit frozen reproduction verdicts. Those labels show disagreement across logbooks, but they do not contain an ordered scale axis; “toy” does not say whether the result succeeded or failed, and judge timestamps are not experiment times. So the real-data audit cannot estimate how often findings fade. Our conclusion is limited but useful: anytime validity answers a stopping-time question, while persistence needs later-scale evidence and its own assumptions.
