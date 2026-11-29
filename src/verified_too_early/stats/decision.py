"""The verification rule: declare a claim verified once evidence reaches ``1 / alpha``.

Meaning of a verification (DECISIONS.md, Q5): under ``H0: the claim fails at every scale
observed so far`` (conditional mean at most ``m0`` at every step), the probability that the
e-process *ever* reaches ``1 / alpha`` is at most ``alpha`` (Ville's inequality). So crossing
certifies that the claim holds at **at least one** observed scale. It does **not** certify that
the claim holds at larger scales.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]


def first_index_at_or_above(log_wealth: ArrayLike, alpha: float) -> FloatArray:
    """1-based observation index at which ``log K_t >= log(1/alpha)`` first holds, else ``inf``."""
    lw = np.asarray(log_wealth, dtype=np.float64)
    hit = lw >= np.log(1 / alpha)
    return np.where(hit.any(axis=-1), hit.argmax(axis=-1) + 1.0, np.inf)


def verification_times(log_wealth: ArrayLike, looks: ArrayLike, alpha: float) -> FloatArray:
    """1-based scale step during which the e-process first reaches ``1/alpha``, else ``inf``.

    Monitoring is continuous: the claim is verified in the step that contains the first
    crossing, which is valid at any stopping time.
    """
    obs = first_index_at_or_above(log_wealth, alpha)
    looks_a = np.asarray(looks, dtype=np.float64)
    step = np.searchsorted(looks_a, np.where(np.isfinite(obs), obs, 0.0), side="left") + 1.0
    return np.where(np.isfinite(obs), step, np.inf)
