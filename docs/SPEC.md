# Specification

This document records what the project is. It is derived only from the project brief; details
that are not yet settled live in [DECISIONS.md](DECISIONS.md) as open questions.

## Project

**Verified Too Early**: anytime-valid testing of scale-dependent ML claims.

## Motivation

In the Hugging Face ICML 2026 reproduction audit, many papers' claims failed to reproduce. A
recurring pattern is that a claim looks verified at a small or early scale (model size, compute,
data, checkpoints, seeds) and stops holding at larger scale.

## Research question

Can sequential, anytime-valid statistical tools (e-values, e-processes, confidence sequences) tell
us when a scale-dependent claim is safe to call verified, and how often would naive early
verification have been wrong?

## Target venue

ICML 2027. The repository must be reproducible and paper-ready.

## Constraints

- **Hardware.** Everything must run on CPU or Apple Silicon (MacBook Air M2) in reasonable time.
  No GPU assumptions.
- **Data.** The Hugging Face ICML 2026 reproduction verdict data: the frozen
  `ICML-2026-agent-repro/verdicts` dataset and the claim lists in the
  `ICML-2026-agent-repro/challenge` Space, at pinned revisions (see
  [notes/data.md](notes/data.md)). Raw data is downloaded by `make data` and never committed.

## Deliverables by phase

| Phase | Deliverable | Tag |
|-------|-------------|-----|
| 0 | Scaffold, CI, SPEC, open questions | v0.1.0 |
| 1 | Data loader, schema, validation, data audit | v0.2.0 |
| 2 | Core library (fixed-sample baselines, peeking, e-processes, confidence sequences, decision rule) and simulations | v0.3.0 |
| 3 | Real-data experiments on the verdict data | v0.4.0 |
| 4 | Figures, generated README, paper-ready release | v1.0.0 |
