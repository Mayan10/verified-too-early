# Reviewer questions and candid answers

## Scientific question and guarantee

1. **What does “verified too early” mean here?** An anytime-valid procedure can correctly verify that a claim holds at one observed scale even if the claim fails later. The phrase names the gap between evidence at observed scales and an unsupported extrapolation to larger scales.

2. **What exactly is the null?** At every observation through the current time, the conditional mean is at most `m0`. It is a claim-fails-at-every-observed-scale null, not a largest-scale null.

3. **What does crossing `1/alpha` certify?** Under the registered boundedness and conditional-mean assumptions, it gives evidence that the claim holds at at least one scale already observed. It does not guarantee future or largest-scale behavior.

4. **Why not make largest-scale validity the primary null?** That requires a different inferential target and scale model. The registered primary target avoids imposing a decay model. Largest-scale behavior is measured empirically in simulation and remains a limitation for the verdict data.

5. **Does Ville’s inequality require independent observations?** The e-process guarantee uses conditional supermartingale validity and predictable bets. The synthetic observations are independent by design. For real benchmark streams, dependence and conditional-mean assumptions would need to be justified before applying the guarantee.

6. **Why are observations bounded?** The betting supermartingale construction needs a known range. The simulation maps data to `[0, 1]`. An unknown or violated range can break validity, so the robustness simulation tests only specified mild violations.

7. **Why these betting strategies?** The preregistration uses predictable plug-in or aGRAPA bets for bounded observations, a Beta mixture for binary observations, and simpler baselines for comparison. All methods see the same seeded observations.

8. **Why do classical methods sometimes have more power?** They spend error probability at a fixed set of looks, whereas the e-process remains valid under continuous monitoring and arbitrary stopping. Power comparisons must be read alongside the different monitoring guarantees.

9. **Does a low observed type-I rate prove the theorem?** No. Simulation checks implementation behavior in the registered settings. The mathematical guarantee follows from the supermartingale argument and its assumptions, not from Monte Carlo frequencies.

10. **What does the revocation threshold do?** After a first verification, the extension waits for a later scale where a scale-local Hoeffding CS lies entirely at or below `m0`. It then marks the prior verification as revoked for the current observed scale sequence.

11. **Why is revocation allocated a separate `alpha_R`?** The current-scale CS must cover each scale while the original e-process retains its verification level. Uniform Bonferroni allocation uses `alpha_R / 20` at each registered scale and gives simultaneous scale coverage by a union bound.

12. **What is the combined error guarantee?** For an e-process verification rule with `alpha_V=0.05`, a false verification under the all-scales null is bounded by `alpha_V`. False revocation at any holding scale is bounded by `alpha_R=0.05`. A union bound gives at most 0.10 for either wrong action in those relevant regimes. Classical baselines do not inherit the anytime-valid verification guarantee.

13. **Why does the extension revoke so few fading claims?** The scale-local Hoeffding sequence spends only 0.0025 at each of 20 scales, which makes intervals wide. In the simulation, roughly 29% to 37% of already verified failing fades are revoked, depending on the verification method and data family. Many remain active through the horizon.

14. **Is revocable verification novel?** Not by itself. It is closely related to confidence-sequence change detection, including Shekhar and Ramdas (ICML 2023). The extension is an evaluated protocol pairing claim verification with later current-scale revocation. Its contribution is incremental and should not be sold as a new change-detection method.

15. **Could a better spending rule improve revocation power?** Possibly, but a nonuniform schedule is another design choice and was not registered. The current result uses the approved uniform schedule; alternative schedules belong in future work or a separately registered analysis.

## Real verdict data

16. **Does Track B prove early verification in real systems?** No. It reports verdict co-occurrences across independent logbooks. The data contains no native scale sequence, so these are descriptive outcomes rather than sequential evidence.

17. **Does `toy` mean the claim was verified at small scale?** No. `toy` means a simplified setup or reduced scope. It carries no direction about whether the result supported the claim.

18. **Can `judged_at` order the experiments?** No. It records when a final logbook revision was judged. A later timestamp can order judge activity, but not when the underlying experiment ran.

19. **How stable is claim identity across logbooks?** The source has no claim IDs. The loader combines paper ID with a truncated SHA-256 of whitespace-normalized claim text. A changed claim wording may split one scientific idea into separate IDs; identical text can merge claims that differ in interpretation.

20. **What does the filter select?** It applies the preregistered text-only rule for quantitative, scale-referencing claims. It is intentionally coarse. The snapshot yields 2,723 selected claims out of 10,925, but selection precision and recall remain unknown until the author returns the blind labels.

21. **How should the hand-check sample be interpreted?** As a blinded, seeded sample containing selected and rejected claims. The author labels it. The analysis will compute precision and recall with Wilson intervals only after those labels exist.

22. **What do the disagreement counts show?** They show judge-label co-occurrence across logbooks, not a latent truth. The frozen snapshot includes verified/falsified disagreements for some claims; this motivates reporting conflict rather than silently resolving it.

23. **What does the random-flip sensitivity establish?** Only how conflict rates move if decisive labels were independently flipped with symmetric probabilities of 5%, 10%, or 20%. These probabilities are scenarios, not estimates of the judge’s error rate.

24. **Why not run an e-process or e-BH on the verdict labels?** A verdict or a disagreement count is not an e-value. The raw labels provide neither a null distribution nor a valid e-value. e-BH can be applied only when the Track C procedures produce valid per-claim e-values, with the dependence and multiplicity plan stated in advance.

## Simulations and external validity

25. **Why these simulation means and fade rates?** They are the registered settings in `docs/notes/simulations.md`. They are examples used to map performance across specified effects, onsets, and noise levels, not estimates of how often ML claims fade in practice.

26. **What is the denominator of the fading result?** Cell-level rates use the declared replicate count. The aggregate survival metric gives each registered fade cell and the constant-true cell equal weight. These are different estimands and the README labels them separately.

27. **What does the single confidence-sequence plot show?** One deterministic path that illustrates how a pooled interval can lag a changing current-scale mean. It is not a frequency estimate; coverage is assessed through the registered repeated simulations and the CS construction.

28. **How do the synthetic results transfer to real ML?** They do not establish a real-world frequency. They show consequences of continued monitoring and scale-dependent means under stated synthetic models. Real-data conclusions depend on Track C artifact coverage and quality.

## Contribution and remaining work

29. **What is the main contribution after the reviewer’s novelty objection?** The defensible claim is an empirical and methodological characterization of the distinction between anytime validity and scale persistence, with a transparent revocation extension. If Track C yields too few validated cases, the paper should remain explicitly a simulation and descriptive-audit study.

30. **What cannot the current project answer?** It cannot estimate the population rate of “verified too early” from the verdict snapshot, validate the claim filter before the author labels the blind sample, infer experiment order from `judged_at`, or claim representative Track C coverage. It also cannot claim novelty for confidence-sequence change detection.
