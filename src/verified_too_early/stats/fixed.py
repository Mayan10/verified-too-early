"""Fixed-sample tests and intervals for a mean, one-sided against ``H0: mean <= m0``."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy import stats

FloatArray = NDArray[np.float64]


def binomial_pvalue(successes: ArrayLike, n: ArrayLike, p0: float) -> FloatArray:
    """Exact one-sided binomial p-value ``P(Bin(n, p0) >= successes)``."""
    k = np.asarray(successes, dtype=np.float64)
    return np.asarray(stats.binom.sf(k - 1, np.asarray(n), p0), dtype=np.float64)


def t_pvalue(mean: ArrayLike, sd: ArrayLike, n: ArrayLike, m0: float) -> FloatArray:
    """One-sided one-sample t-test p-value from summary statistics.

    ``sd`` is the sample standard deviation (``ddof=1``). Cases with ``n < 2`` or zero spread
    are handled conservatively: p = 1 unless the mean exceeds ``m0`` with zero spread.
    """
    mean_a, sd_a, n_a = (np.asarray(v, dtype=np.float64) for v in (mean, sd, n))
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (mean_a - m0) / (sd_a / np.sqrt(n_a))
        p = stats.t.sf(t, np.maximum(n_a - 1, 1))
    p = np.where(n_a < 2, 1.0, p)
    p = np.where((n_a >= 2) & (sd_a == 0), np.where(mean_a > m0, 0.0, 1.0), p)
    return np.asarray(p, dtype=np.float64)


def z_statistic(mean: ArrayLike, sd: ArrayLike, n: ArrayLike, m0: float) -> FloatArray:
    """``(mean - m0) / (sd / sqrt(n))``, with 0 where ``sd`` is 0 and the mean equals m0."""
    mean_a, sd_a, n_a = (np.asarray(v, dtype=np.float64) for v in (mean, sd, n))
    with np.errstate(divide="ignore", invalid="ignore"):
        z = (mean_a - m0) / (sd_a / np.sqrt(n_a))
    return np.asarray(np.nan_to_num(z, nan=0.0), dtype=np.float64)


def wilson_interval(successes: ArrayLike, n: ArrayLike, alpha: float = 0.05) -> FloatArray:
    """Two-sided Wilson score interval; returns an array of shape ``(..., 2)``."""
    k = np.asarray(successes, dtype=np.float64)
    n_a = np.asarray(n, dtype=np.float64)
    z = stats.norm.isf(alpha / 2)
    with np.errstate(divide="ignore", invalid="ignore"):
        p = k / n_a
        centre = (p + z**2 / (2 * n_a)) / (1 + z**2 / n_a)
        half = z * np.sqrt(p * (1 - p) / n_a + z**2 / (4 * n_a**2)) / (1 + z**2 / n_a)
    lo = np.where(n_a > 0, centre - half, 0.0)
    hi = np.where(n_a > 0, centre + half, 1.0)
    return np.stack([np.clip(lo, 0, 1), np.clip(hi, 0, 1)], axis=-1)


def t_interval(x: ArrayLike, alpha: float = 0.05) -> tuple[float, float]:
    """Two-sided fixed-sample t interval for the mean of ``x``."""
    arr = np.asarray(x, dtype=np.float64)
    n = arr.size
    if n < 2:
        return (-np.inf, np.inf)
    half = stats.t.isf(alpha / 2, n - 1) * arr.std(ddof=1) / np.sqrt(n)
    return (float(arr.mean() - half), float(arr.mean() + half))
