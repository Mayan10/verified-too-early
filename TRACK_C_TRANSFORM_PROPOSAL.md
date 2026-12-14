# Track C bounded-observation proposal

**Status: approved 2026-12-14; analysis is exploratory/post hoc.** The source artifact and its
summary results were read during eligibility screening before this transform was specified.
Therefore no resulting Track C comparison is confirmatory preregistered evidence.

## Source-eligible sweep found

The public-only artifact inventory surfaced one candidate with per-scale raw block measurements
at four widths: Claim 4 in the frozen `DineshAI/SOlPHMdSY3` logbook. Its immutable source is
`data/cumulative_run.json` at revision
`beea5e8b4af3e149d85796bd4922b6d03339a6ac` (SHA-256
`40df913db734bc65b7b4da5913f929e1be9a49d71b30d91caac6fcb80a790a52`). The verifier reports 100
block means of 1,000 independent network initializations at each hidden width 32, 56, 100, and
220. The same diagonal NTK component (`theta_00`) and the same two source predictions are recorded
at every width. The logbook clarifies that this is a four-layer GeLU experiment; the frozen claim
text says ReLU, so the paper's activation/sample-count discrepancy must be disclosed.

The extraction script commits those 400 raw block means and their source predictions to
`results/real/track_c_scale_observations.csv`, with the artifact URL, hash, revision, width units,
seed, and block index. The source-checked case table records the frozen paper claim identifier
and deterministic SHA-256 rank. Other triage candidates have aggregate tables, fewer than three
scale values, no pairable run-level data, or no matching repeated metric/comparator in the public
static artifacts reviewed so far. The count is scoped to anonymously retrievable, README-linked
artifacts; the lexical triage is not known to have perfect recall.

## Proposed transform

For each raw block mean `y` of `theta_00` at width `w`, compare its absolute error to the two
source predictions at that same width:

- `X = 1` if `|y - first_order_prediction(w)| < |y - infinite_width_prediction(w)|`;
- `X = 0` if the infinite-width prediction is closer;
- `X = 0.5` for an exact tie at the stored full precision.

This gives a fixed, source-defined score in `[0, 1]` for whether the finite-width measurement is
closer to the first-order curve than to the infinite-width curve. Use `m0 = 0.5`. Process blocks
in the stored order, with widths sorted increasingly and block indices 0–99 within each width.
The primary metric is only the diagonal component `theta_00`; `theta_01` is excluded to avoid a
second outcome. The inference assumes independent network initializations within and across
widths, as documented by the artifact. The resulting estimand is comparative curve agreement for
this reproduced experiment; it is not a population estimate about machine-learning claims.

The author approved this transform for an exploratory application of every registered method to
the same 400-value stream. Classical procedures inspect at each width endpoint (four looks), while
e-processes are monitored after every block observation. The Beta-mixture process applies only if
the score stream contains no exact-tie values of 0.5. Revocation uses the already-approved
per-width Hoeffding-CS error spending of `alpha_R/20 = 0.0025` at the four observed widths, and
checks only widths after the initial verification. The transform is bounded without a
data-dependent clipping range and uses the logbook's pre-existing first-order and infinite-width
comparators. It measures comparative curve agreement, not the magnitude of the finite-width
correction.
