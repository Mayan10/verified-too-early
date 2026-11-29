"""Run the full Track A design and collect tidy result tables."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from verified_too_early import metrics
from verified_too_early.config import make_rng
from verified_too_early.sim.methods import LOOKS, log_wealth, verification_steps
from verified_too_early.sim.settings import (
    FAMILY_CODES,
    M0,
    N_PER_STEP,
    N_STEPS,
    SETTING_CODES,
    Cell,
    Family,
    all_cells,
    clipped_mean,
    generate,
)
from verified_too_early.stats import cs, fixed

SIM_KEY = 200
PRIMARY_ALPHA = 0.05
SENSITIVITY_ALPHAS = (0.01, 0.1)
TRAJECTORY_METHODS = ("e_agrapa", "e_beta", "e_mixture")
TRAJECTORY_REPS = 5


def is_reference(cell: Cell) -> bool:
    """Cells that are also run at the sensitivity levels of alpha."""
    p = cell.params
    return (
        cell.setting == "no_effect"
        or (cell.setting == "true" and p["delta"] == 0.1)
        or (cell.setting == "fade" and p["rate"] == 0.02 and p["onset"] == 5)
    )


def in_survival_population(cell: Cell) -> bool:
    """The declared claim population: all fade cells plus the true claim with delta 0.1."""
    return cell.setting == "fade" or (cell.setting == "true" and cell.params["delta"] == 0.1)


def cell_rng(cell: Cell, family: Family) -> np.random.Generator:
    return make_rng(SIM_KEY, SETTING_CODES[cell.setting], cell.index, FAMILY_CODES[family])


@dataclass
class Results:
    curves: list[dict[str, Any]] = field(default_factory=list)
    metrics: list[dict[str, Any]] = field(default_factory=list)
    survival_taus: dict[tuple[Family, str], list[tuple[np.ndarray, bool]]] = field(
        default_factory=dict
    )
    trajectories: list[pd.DataFrame] = field(default_factory=list)
    cs_example: pd.DataFrame | None = None


def _labels(cell: Cell, family: Family, alpha: float, method: str) -> dict[str, Any]:
    return {
        "setting": cell.setting,
        "cell": cell.label(),
        **{f"param_{k}": v for k, v in cell.params.items()},
        "family": family,
        "alpha": alpha,
        "method": method,
    }


def _trajectories(cell: Cell, x: np.ndarray) -> pd.DataFrame:
    frames = []
    t = np.arange(1, x.shape[1] + 1)
    step = (t - 1) // N_PER_STEP + 1
    for method in TRAJECTORY_METHODS:
        lw = log_wealth(x[:TRAJECTORY_REPS], method, PRIMARY_ALPHA)
        for r in range(TRAJECTORY_REPS):
            frames.append(
                pd.DataFrame(
                    {
                        "cell": cell.label(),
                        "method": method,
                        "replicate": r,
                        "t": t,
                        "step": step,
                        "mu": np.repeat(cell.mean(), N_PER_STEP),
                        "log_wealth": lw[r],
                    }
                )
            )
    return pd.concat(frames, ignore_index=True)


def _cs_example(cell: Cell, x: np.ndarray) -> pd.DataFrame:
    path = x[0]
    local = cs.scale_local_cs(path, LOOKS, PRIMARY_ALPHA)
    pooled = cs.betting_cs(path, PRIMARY_ALPHA).intersected()
    rows = []
    for k, look in enumerate(map(int, LOOKS), start=1):
        t_lo, t_hi = fixed.t_interval(path[:look], PRIMARY_ALPHA)
        rows.append(
            {
                "cell": cell.label(),
                "step": k,
                "n_obs": look,
                "mu": float(cell.mean()[k - 1]),
                "local_lower": float(local[k - 1].lower[-1]),
                "local_upper": float(local[k - 1].upper[-1]),
                "pooled_lower": float(pooled.lower[look - 1]),
                "pooled_upper": float(pooled.upper[look - 1]),
                "fixed_t_lower": t_lo,
                "fixed_t_upper": t_hi,
                "pooled_mean": float(path[:look].mean()),
            }
        )
    return pd.DataFrame(rows)


def run_cell(cell: Cell, family: Family, out: Results) -> None:
    """Simulate one cell and family, and append every output."""
    x = generate(cell, family, cell_rng(cell, family))
    h = cell.holds()
    alphas = (PRIMARY_ALPHA, *SENSITIVITY_ALPHAS) if is_reference(cell) else (PRIMARY_ALPHA,)
    for alpha in alphas:
        for method, tau in verification_steps(x, family, alpha).items():
            labels = _labels(cell, family, alpha, method)
            out.metrics.append({**labels, **metrics.summarize(tau, h)})
            for k in range(1, N_STEPS + 1):
                prop = metrics.proportion(int((tau <= k).sum()), tau.size)
                out.curves.append(
                    {
                        **labels,
                        "step": k,
                        "holds": bool(h[k - 1]),
                        "p_verified_by": prop["p"],
                        "lo": prop["lo"],
                        "hi": prop["hi"],
                    }
                )
            if alpha == PRIMARY_ALPHA and in_survival_population(cell):
                out.survival_taus.setdefault((family, method), []).append((tau, bool(h[-1])))
    if family == "binary" and (is_reference(cell)):
        out.trajectories.append(_trajectories(cell, x))
    if family == "bounded" and cell.setting == "fade" and is_reference(cell):
        out.cs_example = _cs_example(cell, x)


def run_all(cells: list[Cell] | None = None) -> Results:
    """Run every cell in the design."""
    out = Results()
    for cell in cells or all_cells():
        for family in cell.families:
            run_cell(cell, family, out)
    return out


def survival_frame(out: Results) -> pd.DataFrame:
    frames = []
    for (family, method), items in sorted(out.survival_taus.items()):
        taus = [t for t, _ in items]
        holds = [s for _, s in items]
        table = metrics.survival_table(taus, holds, N_STEPS)
        table.insert(0, "method", method)
        table.insert(0, "family", family)
        frames.append(table)
    return pd.concat(frames, ignore_index=True)


def design_config() -> dict[str, Any]:
    """Every parameter of the design, for results/sim/config.json."""
    return {
        "m0": M0,
        "n_steps": N_STEPS,
        "n_per_step": N_PER_STEP,
        "primary_alpha": PRIMARY_ALPHA,
        "sensitivity_alphas": list(SENSITIVITY_ALPHAS),
        "seed_key": SIM_KEY,
        "cells": [
            {
                "setting": c.setting,
                "index": c.index,
                "label": c.label(),
                "reps": c.reps,
                "families": list(c.families),
                "params": c.params,
                "mean": c.mean().round(6).tolist(),
                "holds": c.holds().tolist(),
                "reference": is_reference(c),
                "in_survival_population": in_survival_population(c),
                **(
                    {"observed_mean_after_clipping": round(clipped_mean(c.params["eps"]), 6)}
                    if c.setting == "misdeclared_range"
                    else {}
                ),
            }
            for c in all_cells()
        ],
    }
