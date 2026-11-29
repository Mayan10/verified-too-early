"""Single source of truth for repository paths and random seeds.

Every script and experiment should take its paths and seeds from here so
that results are reproducible and nothing is hard-coded twice.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np

#: Base seed for every random number generator in the project.
DEFAULT_SEED: int = 2026


def _find_root() -> Path:
    """Return the repository root, honouring the ``VTE_ROOT`` override."""
    override = os.environ.get("VTE_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    # src/verified_too_early/config.py -> repository root is two levels above src/
    return Path(__file__).resolve().parents[2]


ROOT: Path = _find_root()
DATA_DIR: Path = ROOT / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"
RESULTS_DIR: Path = ROOT / "results"
SIM_RESULTS_DIR: Path = RESULTS_DIR / "sim"
REAL_RESULTS_DIR: Path = RESULTS_DIR / "real"
FIGURES_DIR: Path = ROOT / "docs" / "figures"


def make_rng(*keys: int, seed: int = DEFAULT_SEED) -> np.random.Generator:
    """Return a generator derived deterministically from ``seed`` and ``keys``.

    Distinct ``keys`` (for example ``(experiment_id, replicate)``) give
    statistically independent streams, so parallel or reordered runs do not
    change results.
    """
    if any(k < 0 for k in keys):
        raise ValueError("rng keys must be non-negative integers")
    return np.random.default_rng(np.random.SeedSequence(seed, spawn_key=tuple(keys)))
