# Track C selection rule: options for preregistration

**Approved 2026-12-14 and preregistered in `docs/DECISIONS.md`.** The public-only screen is
complete; 37 READMEs were flagged for source review. One source-eligible repeated block sweep was
found among those flags; a same-paper duplicate lacks a source artifact. The author-approved
bounded transform and methods analysis are complete for that single post hoc case. The selected
policy is the deterministic hash sample from all eligible cases, but heuristic triage recall is
unknown and does not establish complete-corpus selection.

An eligible unit would be one unique paper–claim–axis sweep where a public logbook artifact has
at least three distinct, explicitly ordered values on a named scale axis; gives units and the
declared range; reports the same metric for the same method and comparator at each value; and
provides a source artifact from which every value can be checked. Do not infer scale from a
paper's title, a model name, or an author's qualitative summary. Do not use verdict direction or
whether the sweep supports the claim to decide eligibility. Deduplicate repeated logbooks for the
same paper, claim, axis, and method using a fixed rule. Record every screened candidate and its
inclusion/exclusion reason. Report the real eligible count if it is below 15.

Three selection policies remain possible:

1. **Deterministic corpus sample (recommended).** Enumerate all eligible cases under the rule
   above, assign each a SHA-256 rank from its canonical paper/claim/axis key, and take the first
   30. This minimizes outcome-driven selection, though it may yield a scientifically unbalanced
   set and does not make the case studies representative of all ML research.
2. **Topic-stratified sample.** Apply the same evidence criteria, then sample across a fixed set
   of method/task categories (with a deterministic rule within each category). This may improve
   coverage, but category definitions and quotas become additional judgment calls and may still
   create selection bias.
3. **Known examples plus eligible cases.** Include the two cases named in the project brief when
   they meet the same extraction criteria, then select the remaining cases deterministically.
   This connects directly to motivating examples, but intentionally overrepresents known
   discoveries and must be labeled as a curated demonstration, not an unbiased sample.

The recommendation is option 1 for the main case-study set, while describing the named examples
only if the deterministic rule selects them. It has the lowest discretion after the eligible
corpus is assembled; the trade-off is that a hash sample may make for less narratively coherent
case studies.

