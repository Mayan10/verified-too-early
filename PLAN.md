# Project plan: Verified Too Early for ICML 2027

This plan follows the repository brief and the scientific decisions in `docs/DECISIONS.md`.
Engineering estimates are effort estimates, not calendar promises. The author's hand labels and
source-level Track C eligibility review remain gates; work not depending on them proceeds.

## Phases and current state

| Phase | Work | Estimate | State / exit condition |
|---|---|---:|---|
| 0. Baseline and repo hygiene | Reproduce setup, lint, tests, pinned data audit, simulations; inspect existing edits; install the required commit hook. | 0.5 day | Done. Baseline outputs and 81 tests reproduced. |
| 1. Track B audit | Prepare the blinded author-label sheet; describe verdict tiers, unanimous/conflicted claims, and label-noise sensitivity; compute filter precision/recall only after author labels; apply e-BH only if valid per-claim e-values exist. | 1–2 days plus label turnaround | Descriptive audit and noise sweep generated. e-BH is inapplicable to raw labels. Filter precision/recall await author labels. |
| 2. Track C | Screen all frozen logbooks anonymously, triage READMEs and static linked artifacts, document access failures, source-check eligible sweeps, deterministically hash-rank them, and analyze them if valid observations can be defined. | 2–4 days, uncertain | 37 README triage candidates reviewed. One source-eligible raw sweep was found (400 block means across four widths); a same-paper duplicate lacks the source artifact. The bounded transform awaits approval; no method has run. The keyword triage recall is unknown. |
| 3. Contribution review | Write the hostile reviewer case, check relevant literature, and propose the revocable rule; wait for author approval before preregistering and evaluating it. | 1 day | Approved, preregistered, and evaluated on shared simulation streams. It is an extension using existing confidence-sequence ideas, not a novelty claim. |
| 4. Figures and README | Generate plots with shared styling, inspect exports, generate result-driven README and measured runtime notes. | 2–3 days | Simulation figures, dashboard screenshots, README, and supporting Track B figure are generated. Track C case-study figure awaits eligible data. |
| 5. Offline dashboard and CLI | Results-only Textual screens, guided demo, isolated replication command, headless tests and CI coverage. | 3–5 days | Implemented; quick replication and all 81 local tests pass. |
| 6. Paper and archive | Verify current ICML instructions and citations, generate values/tables from results, compile anonymously, build and scan source archive. | 3–5 days | Draft compiles in four pages; official style, author-confirmed AI disclosure, impact statement, and archive check are present. |
| 7. Talk and explanatory docs | 15-minute slides with notes, one-slide summary, short pitch, module/result walkthrough, and 30 reviewer questions. | 2–3 days | Draft materials are generated; review wording against final Track C results after eligibility review. |
| 8. End-to-end release check | Run all supported phases in a clean copy, compare outputs, inspect CI and anonymity, then tag only at the stated milestones. | 1–2 days | Quick isolated replication passes with 0 result differences. Full replication stops at gated real experiments until author labels and Track C analysis are complete. |

## Risks and author-owned inputs

- The filter precision/recall estimate needs the author's labels on the blind sheet in ignored
  `data/cache/filter_hand_check.md`. Do not infer or fill them.
- The frozen verdict snapshot has no native scale axis and `toy` has no direction. Track B stays
  descriptive; judge timestamps are not experiment chronology.
- The public scan has 6,135 anonymously readable logbooks, 510 inaccessible without credentials,
  and 240 unavailable at the pinned revision. No credentials will be used. Automated triage is
  not an eligibility decision.
- Track C requires source-checked raw per-scale observations and an approved bounded transform.
  One candidate is source-eligible among 37 README triage flags, but triage recall is unknown and
  the candidate's summary was seen before the transform proposal. Any method comparison is
  exploratory/post hoc. Report the actual candidate and usable counts and explain the shortfall.
- The revocation rule uses separate `alpha_V=0.05` and `alpha_R=0.05`, with uniform spending over
  20 scales. The combined wrong-action bound is at most 0.10 under the stated assumptions.
- ICML's published instructions and deadlines can change; recheck the official call near
  submission. The current call gives an 8-page main-paper limit and requires AI and impact
  statements.

## Progress update — 2026-12-14

Core simulations, revocation experiment, Track B audit, generated figures and README, offline TUI,
CLI, paper draft, talk materials, and explanatory docs are in place. Source review found one raw
Track C candidate among the 37 keyword-triaged README files and a same-paper duplicate with no
source artifact. The transform awaits approval; no method comparison has run. Filter precision
and recall still await the author's blind labels. The 37-item keyword triage may miss eligible
cases. No push has been made.
