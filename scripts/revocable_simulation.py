"""Evaluate the approved revocable-verification extension on registered RNG streams."""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from verified_too_early import metrics
from verified_too_early.config import SIM_RESULTS_DIR
from verified_too_early.sim.methods import verification_steps
from verified_too_early.sim.runner import cell_rng
from verified_too_early.sim.settings import M0, N_PER_STEP, N_STEPS, all_cells, generate
from verified_too_early.stats import cs

ALPHA_V = 0.05
ALPHA_R = 0.05


def _first_rejection_by_scale(x: np.ndarray) -> np.ndarray:
    """First scale whose within-scale Hoeffding CS ever lies wholly below ``M0``."""
    n_reps = x.shape[0]
    first = np.full(n_reps, np.inf)
    alpha_step = ALPHA_R / N_STEPS
    for k in range(N_STEPS):
        chunk = x[:, k * N_PER_STEP : (k + 1) * N_PER_STEP]
        upper = cs.hoeffding_cs(chunk, alpha_step).intersected().upper
        rejects = (upper <= M0).any(axis=-1)
        first[(~np.isfinite(first)) & rejects] = k + 1
    return first


def run() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for cell in all_cells():
        for family in cell.families:
            x = generate(cell, family, cell_rng(cell, family))
            verification = verification_steps(x, family, ALPHA_V)
            raw_revoke = _first_rejection_by_scale(x)
            holds = cell.holds()
            n = x.shape[0]
            for verify_method, tau in verification.items():
                revoked_at = np.where(raw_revoke > tau, raw_revoke, np.inf)
                verified = np.isfinite(tau)
                revoked = verified & np.isfinite(revoked_at)
                holds_at_revocation = np.array(
                    [holds[int(k) - 1] if np.isfinite(k) else False for k in revoked_at]
                )
                false_revoked = revoked & holds_at_revocation
                p_verified = metrics.proportion(int(verified.sum()), n)
                p_revoked_verified = metrics.proportion(int(revoked.sum()), int(verified.sum()))
                p_false_revoke = metrics.proportion(int(false_revoked.sum()), n)
                p_fade_revoke = metrics.proportion(
                    int((revoked & ~holds[-1]).sum()), int((verified & ~holds[-1]).sum())
                )
                delay = revoked_at[revoked] - tau[revoked]
                rows.append(
                    {
                        "setting": cell.setting,
                        "cell": cell.label(),
                        **{f"param_{k}": v for k, v in cell.params.items()},
                        "family": family,
                        "verification_method": verify_method,
                        "alpha_V": ALPHA_V,
                        "alpha_R": ALPHA_R,
                        "alpha_R_per_scale": ALPHA_R / N_STEPS,
                        "n_steps": N_STEPS,
                        "n_reps": n,
                        "holds_at_S": bool(holds[-1]),
                        "verified": p_verified["p"],
                        "verified_lo": p_verified["lo"],
                        "verified_hi": p_verified["hi"],
                        "revoked_given_verified": p_revoked_verified["p"],
                        "revoked_given_verified_lo": p_revoked_verified["lo"],
                        "revoked_given_verified_hi": p_revoked_verified["hi"],
                        "false_revocation": p_false_revoke["p"],
                        "false_revocation_lo": p_false_revoke["lo"],
                        "false_revocation_hi": p_false_revoke["hi"],
                        "fade_revoked_given_verified": p_fade_revoke["p"],
                        "fade_revoked_given_verified_lo": p_fade_revoke["lo"],
                        "fade_revoked_given_verified_hi": p_fade_revoke["hi"],
                        "median_delay_scales": float(np.median(delay)) if delay.size else np.nan,
                        "median_revocation_scale": (
                            float(np.median(revoked_at[revoked])) if revoked.any() else np.nan
                        ),
                    }
                )
    return pd.DataFrame(rows)


def main() -> int:
    SIM_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = run()
    path = SIM_RESULTS_DIR / "revocable_metrics.csv"
    out.to_csv(path, index=False, float_format="%.6g")
    print(f"wrote {path} ({len(out)} cell/family rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
