"""Data-generating processes for the simulation settings."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray
from scipy import integrate, stats

FloatArray = NDArray[np.float64]
Family = Literal["binary", "bounded"]

M0 = 0.5
N_STEPS = 20
N_PER_STEP = 25
KAPPA = 4.0
DELTA = 0.1
MEAN_CLIP = (0.05, 0.95)

SETTING_CODES = {
    "no_effect": 0,
    "true": 1,
    "fade": 2,
    "late": 3,
    "noise_growth": 4,
    "misdeclared_range": 5,
}
FAMILY_CODES: dict[Family, int] = {"binary": 0, "bounded": 1}


@dataclass(frozen=True)
class Cell:
    """One simulation cell: a setting with fixed parameters."""

    setting: str
    index: int
    reps: int
    params: dict[str, Any] = field(default_factory=dict)
    families: tuple[Family, ...] = ("binary", "bounded")

    @property
    def steps(self) -> NDArray[np.int64]:
        return np.arange(1, N_STEPS + 1)

    def mean(self) -> FloatArray:
        """True mean ``mu(k)`` at each step (for misdeclared_range, of the raw data)."""
        k = self.steps.astype(np.float64)
        p = self.params
        if self.setting in ("no_effect", "misdeclared_range"):
            mu = np.full(k.shape, M0)
        elif self.setting == "true":
            mu = np.full(k.shape, M0 + p["delta"])
        elif self.setting == "fade":
            mu = M0 + p["delta"] - p["rate"] * np.maximum(0.0, k - p["onset"])
        elif self.setting == "late":
            mu = np.where(k < p["onset"], M0, M0 + p["delta"])
        elif self.setting == "noise_growth":
            mu = np.full(k.shape, M0 + p["delta"])
        else:
            raise ValueError(f"unknown setting {self.setting!r}")
        return np.asarray(np.clip(mu, *MEAN_CLIP), dtype=np.float64)

    def holds(self) -> NDArray[np.bool_]:
        """``h(k)``: whether the claim holds at each step."""
        return self.mean() > M0

    def kappa(self) -> FloatArray:
        """Beta concentration at each step (bounded family)."""
        k = self.steps.astype(np.float64)
        if self.setting == "noise_growth":
            return np.asarray(KAPPA * 2.0 ** (-(k - 1) / 4), dtype=np.float64)
        return np.full(k.shape, KAPPA)

    def label(self) -> str:
        if not self.params:
            return self.setting
        inner = ",".join(f"{k}={v}" for k, v in self.params.items())
        return f"{self.setting}({inner})"


def misdeclared_beta_mean(eps: float) -> float:
    """Mean of the Beta variable B such that ``-eps + (1 + eps) B`` has mean ``M0``."""
    return (M0 + eps) / (1 + eps)


def clipped_mean(eps: float) -> float:
    """Exact mean of ``clip(-eps + (1 + eps) B, 0, 1)`` in the misdeclared_range setting."""
    mb = misdeclared_beta_mean(eps)
    dist = stats.beta(KAPPA * mb, KAPPA * (1 - mb))
    cut = eps / (1 + eps)  # B below this maps below 0 and is clipped to 0
    tail = integrate.quad(lambda b: (eps - (1 + eps) * b) * dist.pdf(b), 0, cut)[0]
    return M0 + float(tail)


def generate(cell: Cell, family: Family, rng: np.random.Generator) -> FloatArray:
    """Observations of shape ``(reps, N_STEPS * N_PER_STEP)`` in ``[0, 1]``."""
    size = (cell.reps, N_STEPS * N_PER_STEP)
    mu = np.repeat(cell.mean(), N_PER_STEP)
    if family == "binary":
        return (rng.uniform(size=size) < mu).astype(np.float64)
    if cell.setting == "misdeclared_range":
        eps = float(cell.params["eps"])
        mb = misdeclared_beta_mean(eps)
        raw = -eps + (1 + eps) * rng.beta(KAPPA * mb, KAPPA * (1 - mb), size=size)
        return np.asarray(np.clip(raw, 0.0, 1.0), dtype=np.float64)
    kappa = np.repeat(cell.kappa(), N_PER_STEP)
    return np.asarray(rng.beta(kappa * mu, kappa * (1 - mu), size=size), dtype=np.float64)


def all_cells() -> list[Cell]:
    """Every cell in the design, in a fixed order."""
    cells = [Cell("no_effect", 0, 10_000)]
    cells += [Cell("true", i, 10_000, {"delta": d}) for i, d in enumerate([0.05, 0.1])]
    grid = [(r, o) for r in (0.005, 0.01, 0.02, 0.05, 0.1) for o in (1, 3, 5, 10)]
    cells += [
        Cell("fade", i, 2_000, {"delta": DELTA, "rate": r, "onset": o})
        for i, (r, o) in enumerate(grid)
    ]
    cells += [
        Cell("late", i, 2_000, {"delta": DELTA, "onset": o}) for i, o in enumerate([5, 10, 15])
    ]
    cells += [
        Cell("noise_growth", i, 10_000, {"delta": d}, ("bounded",))
        for i, d in enumerate([0.0, DELTA])
    ]
    cells += [
        Cell("misdeclared_range", i, 10_000, {"eps": e}, ("bounded",))
        for i, e in enumerate([0.0, 0.05, 0.1, 0.2])
    ]
    return cells
