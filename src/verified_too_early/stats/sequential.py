"""Classical procedures that look at accumulating data once per scale step.

* naive peeking: a level-alpha fixed-sample test at every look (does not control error);
* Bonferroni: a level-alpha/S test at every look;
* group-sequential designs with Pocock or O'Brien-Fleming boundaries for S looks.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy import optimize, stats

from verified_too_early.stats.fixed import binomial_pvalue, t_pvalue, z_statistic

FloatArray = NDArray[np.float64]
Test = Literal["t", "binomial"]
Boundary = Literal["pocock", "obf"]


def look_statistics(x: ArrayLike, looks: ArrayLike) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Running mean, sample sd (ddof=1), and count at each look.

    Returns three arrays of shape ``(..., S)``.
    """
    arr = np.asarray(x, dtype=np.float64)
    idx = np.asarray(looks, dtype=np.int64) - 1
    if bool((idx < 0).any()) or bool((idx >= arr.shape[-1]).any()):
        raise ValueError("looks must lie in 1..T")
    s1 = np.cumsum(arr, axis=-1)[..., idx]
    s2 = np.cumsum(arr**2, axis=-1)[..., idx]
    n = (idx + 1).astype(np.float64)
    mean = s1 / n
    with np.errstate(invalid="ignore", divide="ignore"):
        var = np.where(n > 1, (s2 - n * mean**2) / (n - 1), 0.0)
    return mean, np.sqrt(np.maximum(var, 0.0)), np.broadcast_to(n, mean.shape)


def first_crossing(reject: NDArray[np.bool_]) -> FloatArray:
    """1-based index of the first True along the last axis, or ``inf`` if none."""
    any_hit = reject.any(axis=-1)
    first = reject.argmax(axis=-1).astype(np.float64) + 1
    return np.where(any_hit, first, np.inf)


def look_pvalues(x: ArrayLike, looks: ArrayLike, m0: float, test: Test) -> FloatArray:
    """Fixed-sample p-value at every look, shape ``(..., S)``."""
    mean, sd, n = look_statistics(x, looks)
    if test == "binomial":
        return binomial_pvalue(np.rint(mean * n), n, m0)
    return t_pvalue(mean, sd, n, m0)


def peeking_times(
    x: ArrayLike, looks: ArrayLike, m0: float, alpha: float, test: Test = "t"
) -> FloatArray:
    """Naive peeking: verify at the first look whose fixed-sample p-value is below ``alpha``."""
    return first_crossing(look_pvalues(x, looks, m0, test) < alpha)


def bonferroni_times(
    x: ArrayLike, looks: ArrayLike, m0: float, alpha: float, test: Test = "t"
) -> FloatArray:
    """Peeking at level ``alpha / S``; controls the error over all S looks by a union bound."""
    n_looks = np.asarray(looks).size
    return first_crossing(look_pvalues(x, looks, m0, test) < alpha / n_looks)


def _crossing_probability(bounds: FloatArray, info: FloatArray, grid_size: int = 1001) -> float:
    """P(Z_k >= bounds[k] for some k) for Brownian motion observed at information ``info``.

    Uses the standard recursive numerical integration over the density of the partial sum
    below the boundary (Armitage, McPherson and Rowe, 1969).
    """
    upper = bounds * np.sqrt(info)  # boundaries on the partial-sum scale
    total = float(stats.norm.sf(bounds[0]))
    sd0 = np.sqrt(info[0])
    lo = -8.0 * np.sqrt(info[-1])
    grid = np.linspace(lo, upper[0], grid_size)
    h = grid[1] - grid[0]
    dens = stats.norm.pdf(grid, scale=sd0)
    weights = np.full(grid_size, h)
    weights[0] = weights[-1] = h / 2
    for k in range(1, len(info)):
        step_sd = np.sqrt(info[k] - info[k - 1])
        mass = dens * weights
        total += float(mass @ stats.norm.sf((upper[k] - grid) / step_sd))
        if k == len(info) - 1:
            break
        new_grid = np.linspace(lo, upper[k], grid_size)
        kernel = stats.norm.pdf((new_grid[:, None] - grid[None, :]) / step_sd) / step_sd
        dens = kernel @ mass
        grid = new_grid
        h = grid[1] - grid[0]
        weights = np.full(grid_size, h)
        weights[0] = weights[-1] = h / 2
    return total


def boundary_shape(kind: Boundary, info: FloatArray) -> FloatArray:
    """Boundary on the z scale up to a constant: flat (Pocock) or ``sqrt(I_S / I_k)`` (OBF)."""
    if kind == "pocock":
        return np.ones(info.shape, dtype=np.float64)
    if kind == "obf":
        return np.asarray(np.sqrt(info[-1] / info), dtype=np.float64)
    raise ValueError(f"unknown boundary kind {kind!r}")


def group_sequential_boundaries(
    n_looks: int, alpha: float, kind: Boundary, info: ArrayLike | None = None
) -> FloatArray:
    """One-sided z boundaries with total type I error ``alpha`` under the normal approximation.

    ``info`` defaults to equally spaced looks. Returns an array of length ``n_looks``.
    """
    info_a = (
        np.arange(1, n_looks + 1, dtype=np.float64)
        if info is None
        else np.asarray(info, dtype=np.float64)
    )
    if info_a.size != n_looks:
        raise ValueError("info must have one entry per look")
    shape = boundary_shape(kind, info_a)

    def excess(c: float) -> float:
        return _crossing_probability(c * shape, info_a) - alpha

    c = optimize.brentq(excess, 0.5, 10.0, xtol=1e-8)
    return np.asarray(c * shape, dtype=np.float64)


def group_sequential_times(
    x: ArrayLike,
    looks: ArrayLike,
    m0: float,
    boundaries: ArrayLike,
    null_sd: float | None = None,
) -> FloatArray:
    """Verify at the first look where the z statistic reaches its boundary.

    ``null_sd`` fixes the standard deviation (for binary data, ``sqrt(m0 (1 - m0))``);
    otherwise the running sample sd is plugged in.
    """
    mean, sd, n = look_statistics(x, looks)
    z = z_statistic(mean, sd if null_sd is None else np.full_like(sd, null_sd), n, m0)
    return first_crossing(z >= np.asarray(boundaries))
