# Project walkthrough

This guide follows one observation from a data source through the decision rule and into the
reported outputs. All paths are relative to the repository root.

## Repository map

| Path | What it does |
| --- | --- |
| `src/verified_too_early/config.py` | Finds the repo root and defines the shared seed and result paths. |
| `src/verified_too_early/data/sources.py` | Pins the public verdict snapshot and challenge files by revision and SHA-256. |
| `src/verified_too_early/data/load.py` | Converts the snapshot to one row per logbook-claim judgement and derives a stable claim ID. |
| `src/verified_too_early/data/schema.py` | Defines the verdict and quality labels and their table columns. |
| `src/verified_too_early/data/validate.py` | Checks the frozen raw files and records problems before analysis. |
| `src/verified_too_early/data/claim_filter.py` | Applies the registered claim-text-only quantitative and scale-referencing screen. |
| `src/verified_too_early/data/audit.py` | Produces counts, overlap, source-schema findings and a blinded hand-check sheet. |
| `src/verified_too_early/stats/eprocess.py` | Builds nonnegative wealth processes from predictable bets or mixtures. |
| `src/verified_too_early/stats/cs.py` | Builds confidence sequences, including the per-scale Hoeffding CS used by the revocation extension. |
| `src/verified_too_early/stats/fixed.py` | Fixed-sample tests, intervals and Wilson uncertainty intervals. |
| `src/verified_too_early/stats/sequential.py` | Peeking, Bonferroni and group-sequential comparison procedures. |
| `src/verified_too_early/stats/decision.py` | Converts wealth paths into first threshold-crossing times. |
| `src/verified_too_early/sim/settings.py` | Sets the means, scale grid and observation distributions for each simulation cell. |
| `src/verified_too_early/sim/methods.py` | Applies each registered method to the same observations. |
| `src/verified_too_early/sim/runner.py` | Reproduces each cell, seed stream and summary table. |
| `src/verified_too_early/metrics.py` | Computes the registered verification, premature-verification and survival metrics. |
| `src/verified_too_early/dashboard.py` | Reads local results for the six-screen Textual dashboard. |
| `src/verified_too_early/cli.py` | Implements `vte dashboard`, `vte demo` and `vte replicate`. |
| `src/verified_too_early/readme.py` | Regenerates numeric README sections from saved result files. |
| `scripts/data_audit.py` | Runs the frozen-data audit and writes its JSON and Markdown summaries. |
| `scripts/track_b_audit.py` | Writes descriptive claim-label co-occurrences and the seeded label-noise sensitivity. |
| `scripts/track_c_scan.py` | Fetches pinned public logbook README files as inert text for outcome-blind Track C screening. |
| `scripts/simulate.py` | Writes the primary simulation curves, metrics, survival data and example paths. |
| `scripts/revocable_simulation.py` | Applies the approved current-scale revocation rule to every registered verification method on the same random streams. |
| `scripts/make_figures.py` | Produces PDF/PNG figures and headless dashboard screenshots from saved outputs. |

## How a verification works

Each bounded observation is in `[0, 1]`. The null says the conditional mean is at most `m0` at
every scale observed so far. A predictable bet is chosen from past observations and updates
wealth by `1 + lambda * (x - m0)`. Under the null this wealth is a test supermartingale. Ville's
inequality bounds the chance it ever reaches `1/alpha` by `alpha`, even when checked repeatedly.

The first crossing certifies that the claim holds at at least one observed scale under the
registered assumptions. It does not certify the next scale or the largest scale. The simulations
make that distinction visible: a claim can cross early and then fade.

The confidence-sequence code has two roles. The pooled CS estimates a mean over its accumulated
observations. A scale-local CS restarts at each scale and uses only that scale's observations.
The approved revocation extension uses a Hoeffding CS at level `alpha_R / 20` within each of 20
scales. A later scale revokes after its upper endpoint falls to or below `m0`. Its separate
coverage budget controls false revocation at any scale where the claim holds. The combined
`alpha_V + alpha_R` statement applies only to the anytime-valid verification methods.

## What the result files mean

| Output | Contents and interpretation |
| --- | --- |
| `results/data_audit.json` | Counts and schema checks for the pinned snapshot. Counts are not estimates for all ML papers. |
| `results/verdict_history.json` | Dataset commit metadata. It contains no historical per-claim snapshots, so it cannot reconstruct experiment order. |
| `results/sim/metrics.csv` | Per-method simulation estimates and Wilson intervals. The denominator is the replicate count for one cell. |
| `results/sim/curves.csv` | Cumulative fraction first verified by each scale step. |
| `results/sim/survival.csv` | Survival of first verifications across the declared population of fading and constant-true cells. |
| `results/sim/revocable_metrics.csv` | Paired verification and revocation estimates for every registered test method on the same generated observations. |
| `results/sim/cs_example.csv` | One seeded path comparing current-scale and pooled intervals with a fixed-sample t interval. |
| `results/real/track_b_claims.csv` | One row per derived claim ID, with verdict co-occurrences and judgement times. |
| `results/real/track_b_label_noise.csv` | Variation across the registered random-flip perturbations, not a confidence interval for judge accuracy. |
| `results/real/track_c_scale_observations.csv` | 400 source-verified raw block means from one public four-width sweep, with pinned artifact provenance and source predictions. |
| `results/real/track_c_case_review.csv` | The candidate's SHA-256 rank and a same-paper duplicate exclusion. |
| `results/real/track_c_transformed_observations.csv` | The approved bounded closeness score for each of the 400 block observations. |
| `results/real/track_c_method_results.csv` | First crossing widths and later-width revocation status for all applicable procedures. |
| `results/real/track_c_scale_summary.csv` | Per-width score means and the registered Hoeffding confidence sequences. |
| `docs/figures/*.pdf` and `*.png` | Plot exports derived from the result tables. |

## Reading Track B carefully

The final snapshot has one `judged_at` value per logbook revision, not per claim or experiment.
The audit may sort those judge timestamps, but that gives only a sequence of adjudications. A
`toy` verdict indicates reduced setup or scope and carries no direction. Track B therefore reports
co-occurrence and disagreement. It does not provide a sequential data stream for a test.

The filter is fixed in `docs/DECISIONS.md`. It selects claim texts that look quantitative and
scale-referencing. This is a coarse screen, not a validated classifier. Its blind hand-check sheet
is in ignored `data/cache/filter_hand_check.md`. Only the author should label that sheet. Precision
and recall remain pending until those labels are returned.

## Reproduction flow

`make setup` creates the locked environment. `make lint` runs Ruff, formatting checks and strict
mypy. `make test` runs the unit and fixed-seed Monte Carlo checks. `make data audit` verifies and
summarizes the pinned public data. `make simulate revocable track-b` produces simulation and
descriptive verdict outputs. `make track-c-extract track-c-analyze` verifies the pinned raw
artifact and runs the approved exploratory analysis. `make figures readme` rebuilds the plots and README. The offline TUI
reads those outputs; it does not fetch data. `vte replicate --quick` checks the saved-output
pipeline in a disposable copy without downloading data or rerunning simulations. The full
`vte replicate` remains gated by the author's blind filter labels through `make experiments`.

The Track C screen found one public sweep with 100 block means of 1,000 initializations at each
of four hidden widths. The approved transform maps each `theta_00` block mean to whether it is
closer to the source's first-order or infinite-width prediction, with exact ties scored 0.5. The
source and summary were read before the formula was fixed, so the method comparison is exploratory
and post hoc. All applicable procedures were run on the same 400-value stream; no method was later
revoked by the per-width Hoeffding monitor. This is one case, not a population estimate. The claim
says ReLU while the logbook source describes GeLU. A second logbook for the same paper has no
source-linked scale artifact and is excluded. The 37 README keyword flags are heuristic, so the
screen does not establish corpus-wide recall or representativeness; the usable case count found
so far is well below the 15-case target.
