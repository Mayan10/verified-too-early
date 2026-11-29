"""E-processes for ``H0: E[X_t | past] <= m0`` with observations in ``[0, 1]``.

Betting (testing by betting): a gambler starts with wealth 1 and at each step stakes a
fraction ``lambda_t >= 0`` chosen from past data only, so wealth evolves as

    K_t = prod_{i <= t} (1 + lambda_i (X_i - m0)).

Under H0 each factor has conditional mean at most 1, so ``K_t`` is a nonnegative
supermartingale, and Ville's inequality gives ``P(sup_t K_t >= 1/alpha) <= alpha``.
Bets are capped at ``trunc / m0`` with ``trunc < 1`` so every factor is at least
``1 - trunc > 0``.

All functions return the **log** wealth, shape ``(..., T)``, to avoid overflow.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy import special, stats

FloatArray = NDArray[np.float64]
Strategy = Literal["constant", "agrapa", "prpl"]

DEFAULT_TRUNC = 0.5


def _as_obs(x: ArrayLike) -> FloatArray:
    arr = np.asarray(x, dtype=np.float64)
    if arr.ndim == 0:
        raise ValueError("observations must have a time axis")
    if bool((arr < 0).any()) or bool((arr > 1).any()):
        raise ValueError("observations must lie in [0, 1]")
    return arr


def running_estimates(x: ArrayLike) -> tuple[FloatArray, FloatArray]:
    """Predictable regularised mean and variance (Waudby-Smith and Ramdas, 2024).

    ``mu_hat_t = (1/2 + sum_{i<=t} X_i) / (t + 1)`` and
    ``sigma2_hat_t = (1/4 + sum_{i<=t} (X_i - mu_hat_i)^2) / (t + 1)``.
    The returned arrays are shifted by one step, so entry ``t`` uses only ``X_1..X_{t-1}``
    (entry 0 holds the prior values 1/2 and 1/4).
    """
    arr = _as_obs(x)
    t = np.arange(1, arr.shape[-1] + 1, dtype=np.float64)
    mu = (0.5 + np.cumsum(arr, axis=-1)) / (t + 1)
    sigma2 = (0.25 + np.cumsum((arr - mu) ** 2, axis=-1)) / (t + 1)
    pad = [(0, 0)] * (arr.ndim - 1) + [(1, 0)]
    mu_prev = np.pad(mu[..., :-1], pad, constant_values=0.5)
    sigma2_prev = np.pad(sigma2[..., :-1], pad, constant_values=0.25)
    return mu_prev, sigma2_prev


def bets(
    x: ArrayLike,
    m0: float,
    strategy: Strategy,
    alpha: float = 0.05,
    trunc: float = DEFAULT_TRUNC,
    constant: float | None = None,
) -> FloatArray:
    """Predictable bets ``lambda_t`` in ``[0, trunc / m0]`` for each strategy.

    * ``constant``: a fixed bet (default ``trunc / (2 m0)``).
    * ``agrapa``: ``(mu_hat - m0) / (sigma2_hat + (mu_hat - m0)^2)``, an approximation to the
      growth-rate-optimal bet.
    * ``prpl``: predictable plug-in, ``sqrt(2 log(1/alpha) / (sigma2_hat t log(t + 1)))``.
    """
    if not 0 < m0 < 1:
        raise ValueError("m0 must lie in (0, 1)")
    if not 0 < trunc < 1:
        raise ValueError("trunc must lie in (0, 1)")
    arr = _as_obs(x)
    cap = trunc / m0
    if strategy == "constant":
        lam = np.full(arr.shape, cap / 2 if constant is None else constant)
    else:
        mu, sigma2 = running_estimates(arr)
        if strategy == "agrapa":
            lam = (mu - m0) / (sigma2 + (mu - m0) ** 2)
        elif strategy == "prpl":
            t = np.arange(1, arr.shape[-1] + 1, dtype=np.float64)
            lam = np.sqrt(2 * np.log(1 / alpha) / (sigma2 * t * np.log(t + 1)))
        else:
            raise ValueError(f"unknown strategy {strategy!r}")
    return np.asarray(np.clip(lam, 0.0, cap), dtype=np.float64)


def betting_log_wealth(
    x: ArrayLike,
    m0: float,
    strategy: Strategy = "agrapa",
    alpha: float = 0.05,
    trunc: float = DEFAULT_TRUNC,
    constant: float | None = None,
) -> FloatArray:
    """Log wealth ``log K_t`` of the betting e-process for ``H0: mean <= m0``."""
    arr = _as_obs(x)
    lam = bets(arr, m0, strategy, alpha=alpha, trunc=trunc, constant=constant)
    return np.asarray(np.cumsum(np.log1p(lam * (arr - m0)), axis=-1), dtype=np.float64)


def mixture_log_wealth(
    x: ArrayLike, m0: float, n_grid: int = 20, trunc: float = DEFAULT_TRUNC
) -> FloatArray:
    """Average of constant-bet wealth processes over an evenly spaced grid of bets.

    An average of test supermartingales is a test supermartingale, so this is an e-process.
    The grid is ``trunc / m0 * j / n_grid`` for ``j = 1..n_grid`` with equal weights.
    """
    arr = _as_obs(x)
    grid = trunc / m0 * np.arange(1, n_grid + 1) / n_grid
    total = np.full(arr.shape, -np.inf)
    for lam in grid:  # accumulate in log space to keep memory at O(size of x)
        total = np.logaddexp(total, np.cumsum(np.log1p(lam * (arr - m0)), axis=-1))
    return np.asarray(total - np.log(n_grid), dtype=np.float64)


def beta_mixture_log_wealth(x: ArrayLike, p0: float, a: float = 1.0, b: float = 1.0) -> FloatArray:
    """Conjugate Beta mixture e-process for binary data and ``H0: p <= p0``.

    ``K_t = int_{p0}^1 L_t(q) dpi(q) / L_t(p0)``, where ``L_t`` is the Bernoulli likelihood and
    ``pi`` is ``Beta(a, b)`` truncated to ``[p0, 1]``. For every ``q >= p0`` the likelihood
    ratio against ``p0`` is a supermartingale under any ``p <= p0``, so the mixture is an
    e-process for the composite null. Closed form via the regularised incomplete beta function.
    """
    arr = _as_obs(x)
    if bool(((arr != 0) & (arr != 1)).any()):
        raise ValueError("the Beta mixture needs binary observations")
    t = np.arange(1, arr.shape[-1] + 1, dtype=np.float64)
    s = np.cumsum(arr, axis=-1)
    f = t - s
    log_num = special.betaln(a + s, b + f) + stats.beta.logsf(p0, a + s, b + f)
    log_den = special.betaln(a, b) + stats.beta.logsf(p0, a, b)
    log_null = s * np.log(p0) + f * np.log1p(-p0)
    return np.asarray(log_num - log_den - log_null, dtype=np.float64)
