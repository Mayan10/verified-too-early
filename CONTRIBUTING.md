# Contributing

This is a research codebase. Changes should keep every reported number reproducible.

## Workflow

1. Open an issue describing the change and its acceptance criteria.
2. Branch from `main` (`feat/...`, `fix/...`, `exp/...`, `docs/...`).
3. Make small commits with conventional prefixes (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`, `ci:`, `data:`, `exp:`).
4. Run `make lint` and `make test` before each commit.
5. Open a pull request that closes the issue and explains how it was tested.

## Rules for results

- Every number, table and figure must be produced by a script in this repository from real data or a clearly labelled simulation.
- Raw data and caches stay out of git; fetch them with `make data`.
- Small derived results (JSON or CSV under `results/`) are committed so figures can be rebuilt.
- Seeds come from `verified_too_early.config`.
- Scientific choices (null hypotheses, test statistics, metric definitions) are recorded in `docs/DECISIONS.md` before experiments are run.

## Setup

```bash
make setup   # uv sync --locked
make lint
make test
```
