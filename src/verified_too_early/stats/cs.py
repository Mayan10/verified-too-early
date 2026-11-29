"""Anytime-valid confidence sequences for the mean of observations in ``[0, 1]``.

A ``(1 - alpha)`` confidence sequence is a sequence of intervals ``C_t`` with
``P(mu in C_t for all t) >= 1 - alpha``. Two constructions from Waudby-Smith and Ramdas (2024):

* predictable plug-in Hoeffding (closed form), and
* hedged capital (betting), computed on a grid of candidate means.

Both assume a constant mean ``mu`` over the observations they use. ``scale_local_cs`` restarts
the sequence at each scale step, so it covers the mean at the current scale even when the mean
changes between scales.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from verified_too_early.stats.eprocess import DEFAULT_TRUNC, running_estimates

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class ConfidenceSequence:
    """Lower and upper bounds at every time ``t = 1..T``."""

    lower: FloatArray
    upper: FloatArray

    def intersected(self) -> ConfidenceSequence:
        """Running intersection, still a valid confidence sequence and never wider."""
        lo = np.maximum.accumulate(self.lower, axis=-1)
        hi = np.minimum.accumulate(self.upper, axis=-1)
        return ConfidenceSequence(lo, np.maximum(hi, lo))

    def contains(self, mu: ArrayLike) -> NDArray[np.bool_]:
        """Whether ``mu`` lies in ``C_t`` at each ``t``."""
        m = np.asarray(mu, dtype=np.float64)
        return (self.lower <= m) & (m <= self.upper)


def _as_obs(x: ArrayLike) -> FloatArray:
    arr = np.asarray(x, dtype=np.float64)
    if bool((arr < 0).any()) or bool((arr > 1).any()):
        raise ValueError("observations must lie in [0, 1]")
    return arr


def hoeffding_cs(x: ArrayLike, alpha: float = 0.05) -> ConfidenceSequence:
    """Predictable plug-in Hoeffding confidence sequence.

    With ``lambda_t = min(sqrt(8 log(2/alpha) / (t log(t + 1))), 1)``,
    ``C_t = sum(lambda X) / sum(lambda) +/- (log(2/alpha) + sum(lambda^2) / 8) / sum(lambda)``.
    """
    arr = _as_obs(x)
    t = np.arange(1, arr.shape[-1] + 1, dtype=np.float64)
    lam = np.minimum(np.sqrt(8 * np.log(2 / alpha) / (t * np.log(t + 1))), 1.0)
    s_lam = np.cumsum(lam)
    centre = np.cumsum(lam * arr, axis=-1) / s_lam
    half = (np.log(2 / alpha) + np.cumsum(lam**2) / 8) / s_lam
    return ConfidenceSequence(np.clip(centre - half, 0, 1), np.clip(centre + half, 0, 1))


def _prpl_bet(x: FloatArray, alpha: float) -> FloatArray:
    _, sigma2 = running_estimates(x)
    t = np.arange(1, x.shape[-1] + 1, dtype=np.float64)
    return np.asarray(np.sqrt(2 * np.log(2 / alpha) / (sigma2 * t * np.log(t + 1))))


def hedged_log_capital(
    x: ArrayLike, m: ArrayLike, alpha: float = 0.05, trunc: float = DEFAULT_TRUNC
) -> FloatArray:
    """Log of the hedged capital ``max(K+/2, K-/2)`` for candidate means ``m``.

    ``x`` has shape ``(..., T)`` and ``m`` broadcasts against ``x[..., None]`` minus the time
    axis; the result has shape ``broadcast(x.shape[:-1], m.shape) + (T,)``. The candidate ``m``
    is excluded at time ``t`` when the value reaches ``log(1/alpha)``.
    """
    arr = _as_obs(x)
    lam = _prpl_bet(arr, alpha)
    m_a = np.asarray(m, dtype=np.float64)[..., None]
    with np.errstate(divide="ignore"):
        lam_plus = np.minimum(lam, trunc / m_a)
        lam_minus = np.minimum(lam, trunc / (1 - m_a))
    log_plus = np.cumsum(np.log1p(lam_plus * (arr - m_a)), axis=-1)
    log_minus = np.cumsum(np.log1p(-lam_minus * (arr - m_a)), axis=-1)
    return np.asarray(np.logaddexp(log_plus, log_minus) - np.log(2), dtype=np.float64)


def betting_cs(
    x: ArrayLike, alpha: float = 0.05, grid_size: int = 1000, trunc: float = DEFAULT_TRUNC
) -> ConfidenceSequence:
    """Hedged-capital confidence sequence for a single path ``x`` of shape ``(T,)``.

    The set of non-excluded grid points is reported by its smallest and largest elements, with
    half a grid cell of padding so that grid resolution never makes the interval too narrow.
    """
    arr = _as_obs(x)
    if arr.ndim != 1:
        raise ValueError("betting_cs takes a single path of shape (T,)")
    grid = (np.arange(grid_size) + 0.5) / grid_size
    keep = hedged_log_capital(arr, grid, alpha, trunc) < np.log(1 / alpha)  # (G, T)
    pad = 0.5 / grid_size
    any_keep = keep.any(axis=0)
    first = keep.argmax(axis=0)
    last = grid_size - 1 - keep[::-1].argmax(axis=0)
    lower = np.where(any_keep, grid[first] - pad, np.nan)
    upper = np.where(any_keep, grid[last] + pad, np.nan)
    return ConfidenceSequence(np.clip(lower, 0, 1), np.clip(upper, 0, 1))


def scale_local_cs(
    x: ArrayLike,
    looks: ArrayLike,
    alpha: float = 0.05,
    method: str = "betting",
    alpha_weights: ArrayLike | None = None,
) -> list[ConfidenceSequence]:
    """A confidence sequence per scale step, using only that step's observations.

    Each sequence covers the mean at its own scale uniformly over time within the step. Pass
    ``alpha_weights`` (nonnegative, summing to at most 1) to spend ``alpha * w_k`` at step
    ``k``; then all steps are covered simultaneously with probability at least ``1 - alpha``
    by a union bound. By default each step uses the full ``alpha``.
    """
    arr = _as_obs(x)
    bounds = np.concatenate([[0], np.asarray(looks, dtype=np.int64)])
    n_steps = bounds.size - 1
    weights = np.ones(n_steps) if alpha_weights is None else np.asarray(alpha_weights, float)
    if weights.size != n_steps:
        raise ValueError("alpha_weights needs one entry per step")
    if alpha_weights is not None and (bool((weights < 0).any()) or weights.sum() > 1 + 1e-12):
        raise ValueError("alpha_weights must be nonnegative and sum to at most 1")
    out = []
    for k in range(n_steps):
        chunk = arr[..., bounds[k] : bounds[k + 1]]
        a_k = alpha * float(weights[k])
        cs = betting_cs(chunk, a_k) if method == "betting" else hoeffding_cs(chunk, a_k)
        out.append(cs.intersected())
    return out
