"""Metrics for verification times, as defined in docs/DECISIONS.md ("Metrics").

``tau`` holds 1-based verification steps (``inf`` if never verified). ``h`` is a boolean array
of length ``S`` with ``h[k - 1]`` true iff the claim holds at step ``k``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike, NDArray

from verified_too_early.stats.fixed import wilson_interval

FloatArray = NDArray[np.float64]


def proportion(k: int, n: int, alpha: float = 0.05) -> dict[str, float]:
    """A proportion with its Wilson interval."""
    lo, hi = wilson_interval(k, n, alpha)
    return {"p": k / n if n else float("nan"), "lo": float(lo), "hi": float(hi), "n": n}


def cumulative_curve(tau: ArrayLike, n_steps: int) -> FloatArray:
    """``P(tau <= k)`` for ``k = 1..n_steps``."""
    t = np.asarray(tau, dtype=np.float64)
    return np.array([(t <= k).mean() for k in range(1, n_steps + 1)])


def summarize(tau: ArrayLike, h: ArrayLike) -> dict[str, Any]:
    """Per-cell metrics: verification rate, PVR at S, stale rate, and time to verification."""
    t = np.asarray(tau, dtype=np.float64)
    truth = np.asarray(h, dtype=bool)
    n_steps = truth.size
    n = t.size
    verified = np.isfinite(t) & (t <= n_steps)
    idx = np.where(verified, t, 1).astype(np.int64) - 1
    stale = verified & ~truth[idx]
    finite = t[verified]
    out: dict[str, Any] = {"n_reps": n, "holds_at_S": bool(truth[-1])}
    for name, k in [
        ("verified", int(verified.sum())),
        ("pvr_S", int(verified.sum()) if not truth[-1] else 0),
        ("stale", int(stale.sum())),
    ]:
        prop = proportion(k, n)
        out.update({f"{name}": prop["p"], f"{name}_lo": prop["lo"], f"{name}_hi": prop["hi"]})
    out["p_never"] = 1 - out["verified"]
    if finite.size:
        q25, q50, q75 = np.quantile(finite, [0.25, 0.5, 0.75])
        out.update({"tau_q25": q25, "tau_median": q50, "tau_q75": q75})
    else:
        out.update({"tau_q25": np.nan, "tau_median": np.nan, "tau_q75": np.nan})
    return out


def survival_table(
    taus: Sequence[ArrayLike], holds_at_s: Sequence[bool], n_steps: int
) -> pd.DataFrame:
    """Survival and premature verification over a population of claims.

    ``taus[j]`` are the verification times of claims in cell ``j`` and ``holds_at_s[j]`` says
    whether those claims hold at the largest scale. Every claim gets equal weight.
    """
    t = np.concatenate([np.asarray(x, dtype=np.float64) for x in taus])
    ok = np.concatenate(
        [np.full(np.asarray(x).size, bool(s)) for x, s in zip(taus, holds_at_s, strict=True)]
    )
    rows = []
    for k in range(1, n_steps + 1):
        at, by = t == k, t <= k
        exact = proportion(int((at & ok).sum()), int(at.sum()))
        cum = proportion(int((by & ok).sum()), int(by.sum()))
        pvr = proportion(int((by & ~ok).sum()), t.size)
        rows.append(
            {
                "step": k,
                "n_verified_at": int(at.sum()),
                "surv_exact": exact["p"],
                "surv_exact_lo": exact["lo"],
                "surv_exact_hi": exact["hi"],
                "n_verified_by": int(by.sum()),
                "surv_cum": cum["p"],
                "surv_cum_lo": cum["lo"],
                "surv_cum_hi": cum["hi"],
                "pvr": pvr["p"],
                "pvr_lo": pvr["lo"],
                "pvr_hi": pvr["hi"],
            }
        )
    return pd.DataFrame(rows)
