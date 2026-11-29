"""Run every procedure on a batch of simulated data and return verification times."""

from __future__ import annotations

from functools import cache

import numpy as np
from numpy.typing import NDArray

from verified_too_early.sim.settings import M0, N_PER_STEP, N_STEPS, Family
from verified_too_early.stats import eprocess as ep
from verified_too_early.stats import sequential as seq
from verified_too_early.stats.decision import verification_times

FloatArray = NDArray[np.float64]

CLASSICAL = ("peeking", "bonferroni", "pocock", "obf")
EPROCESSES = ("e_constant", "e_agrapa", "e_prpl", "e_mixture", "e_beta")
LOOKS = np.arange(1, N_STEPS + 1) * N_PER_STEP


@cache
def _boundaries(kind: seq.Boundary, alpha: float) -> FloatArray:
    return seq.group_sequential_boundaries(N_STEPS, alpha, kind)


def methods_for(family: Family) -> tuple[str, ...]:
    """Methods that apply to a data family (the Beta mixture needs binary data)."""
    return CLASSICAL + tuple(m for m in EPROCESSES if family == "binary" or m != "e_beta")


def log_wealth(x: FloatArray, method: str, alpha: float) -> FloatArray:
    """Log wealth of an e-process method."""
    if method == "e_mixture":
        return ep.mixture_log_wealth(x, M0)
    if method == "e_beta":
        return ep.beta_mixture_log_wealth(x, M0)
    strategy = method.removeprefix("e_")
    return ep.betting_log_wealth(x, M0, strategy, alpha=alpha)  # type: ignore[arg-type]


def verification_steps(x: FloatArray, family: Family, alpha: float) -> dict[str, FloatArray]:
    """Verification step of every method for every replicate in ``x``."""
    test: seq.Test = "binomial" if family == "binary" else "t"
    null_sd = np.sqrt(M0 * (1 - M0)) if family == "binary" else None
    out: dict[str, FloatArray] = {
        "peeking": seq.peeking_times(x, LOOKS, M0, alpha, test),
        "bonferroni": seq.bonferroni_times(x, LOOKS, M0, alpha, test),
    }
    for kind in ("pocock", "obf"):
        b = _boundaries(kind, alpha)
        out[kind] = seq.group_sequential_times(x, LOOKS, M0, b, null_sd=null_sd)
    for method in methods_for(family):
        if method.startswith("e_"):
            out[method] = verification_times(log_wealth(x, method, alpha), LOOKS, alpha)
    return out
