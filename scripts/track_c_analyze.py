"""Apply the approved bounded transform and registered methods to the Track C case."""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from verified_too_early.config import REAL_RESULTS_DIR
from verified_too_early.sim.methods import log_wealth
from verified_too_early.sim.settings import M0
from verified_too_early.stats import sequential as seq
from verified_too_early.stats.cs import hoeffding_cs
from verified_too_early.stats.decision import first_index_at_or_above

ALPHA = 0.05
ALPHA_R = 0.05
N_SCALE_BUDGETS = 20
OBSERVATIONS = REAL_RESULTS_DIR / "track_c_scale_observations.csv"
TRANSFORMED = REAL_RESULTS_DIR / "track_c_transformed_observations.csv"
SCALE_SUMMARY = REAL_RESULTS_DIR / "track_c_scale_summary.csv"
METHOD_RESULTS = REAL_RESULTS_DIR / "track_c_method_results.csv"
METHODS = (
    "peeking",
    "bonferroni",
    "pocock",
    "obf",
    "e_constant",
    "e_agrapa",
    "e_prpl",
    "e_mixture",
    "e_beta",
)


def transform(frame: pd.DataFrame) -> pd.DataFrame:
    """Map source-verified block means to the author-approved bounded score."""
    out = frame.sort_values(["axis_value", "block_index"]).copy()
    first_distance = np.abs(out.observed_value - out.first_order_prediction)
    infinite_distance = np.abs(out.observed_value - out.infinite_width_prediction)
    out["transformed_value"] = np.select(
        [first_distance < infinite_distance, first_distance > infinite_distance],
        [1.0, 0.0],
        default=0.5,
    )
    out["transform"] = "closer_to_first_order:1;closer_to_infinite_width:0;exact_tie:0.5"
    out["null_mean"] = M0
    return out


def analyze(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run all applicable procedures at four width looks on one ordered score stream."""
    values = frame.transformed_value.to_numpy(dtype=np.float64)
    widths = sorted(frame.axis_value.unique().astype(int).tolist())
    per_width = [int((frame.axis_value == width).sum()) for width in widths]
    if len(widths) != 4 or per_width != [100, 100, 100, 100] or values.size != 400:
        raise ValueError("expected 100 block observations at each of four widths")
    looks = np.cumsum(per_width)
    width_at_look = dict(zip(range(1, len(widths) + 1), widths, strict=True))
    binary_stream = bool(np.isin(values, [0.0, 1.0]).all())

    p_times = seq.peeking_times(values, looks, M0, ALPHA, test="t")
    b_times = seq.bonferroni_times(values, looks, M0, ALPHA, test="t")
    boundaries = {
        kind: seq.group_sequential_boundaries(
            len(widths), ALPHA, kind, info=looks.astype(np.float64)
        )
        for kind in ("pocock", "obf")
    }
    gs_times = {
        kind: seq.group_sequential_times(values, looks, M0, boundary)
        for kind, boundary in boundaries.items()
    }
    results: list[dict[str, object]] = []

    def append_result(
        method: str,
        crossing_observation: int | None,
        crossing_look: int | None,
        final_log_wealth: float | None,
        width_log_wealth: list[float | None],
        note: str,
    ) -> None:
        crossing_width = width_at_look[crossing_look] if crossing_look is not None else None
        revoked_width: int | None = None
        if crossing_width is not None:
            for width in widths:
                if width <= crossing_width:
                    continue
                chunk = frame.loc[frame.axis_value == width, "transformed_value"].to_numpy(
                    dtype=np.float64
                )
                cs = hoeffding_cs(chunk, alpha=ALPHA_R / N_SCALE_BUDGETS).intersected()
                if cs.upper[-1] <= M0:
                    revoked_width = width
                    break
        row: dict[str, object] = {
            "method": method,
            "alpha": ALPHA,
            "alpha_R": ALPHA_R,
            "alpha_R_per_registered_scale": ALPHA_R / N_SCALE_BUDGETS,
            "decision_schedule": (
                "continuous block monitoring" if method.startswith("e_") else "four width endpoints"
            ),
            "status": "verified" if crossing_width is not None else "not_verified",
            "crossing_observation": crossing_observation,
            "crossing_width_neurons": crossing_width,
            "revoked_at_later_width_neurons": revoked_width,
            "final_log_wealth": final_log_wealth,
            "note": note,
        }
        for width, wealth_value in zip(widths, width_log_wealth, strict=True):
            row[f"log_wealth_at_width_{width}"] = wealth_value
        results.append(row)

    classical = {
        "peeking": float(p_times),
        "bonferroni": float(b_times),
        "pocock": float(gs_times["pocock"]),
        "obf": float(gs_times["obf"]),
    }
    for method, crossing_look in classical.items():
        look = int(crossing_look) if np.isfinite(crossing_look) else None
        append_result(
            method,
            int(looks[look - 1]) if look is not None else None,
            look,
            None,
            [None] * len(widths),
            "One-sided t procedure on bounded block scores; classical comparator, "
            "not an e-process guarantee.",
        )

    for method in METHODS[4:]:
        if method == "e_beta" and not binary_stream:
            append_result(
                method,
                None,
                None,
                None,
                [None] * len(widths),
                "Not applicable: exact-tie scores make the stream nonbinary.",
            )
            results[-1]["status"] = "not_applicable"
            continue
        wealth = log_wealth(values, method, ALPHA)
        crossing = float(first_index_at_or_above(wealth, ALPHA))
        obs = int(crossing) if np.isfinite(crossing) else None
        look = int(np.searchsorted(looks, obs, side="left") + 1) if obs is not None else None
        width_wealth = [float(wealth[int(end) - 1]) for end in looks]
        append_result(
            method,
            obs,
            look,
            float(wealth[-1]),
            [float(value) for value in width_wealth],
            "Valid for the bounded conditional-mean null under the registered assumptions."
            if method != "e_beta"
            else "Beta-mixture e-process for binary transformed scores.",
        )

    scale_rows: list[dict[str, object]] = []
    for width in widths:
        chunk = frame.loc[frame.axis_value == width, "transformed_value"].to_numpy(dtype=np.float64)
        cs = hoeffding_cs(chunk, alpha=ALPHA_R / N_SCALE_BUDGETS).intersected()
        scale_rows.append(
            {
                "axis_value_neurons": width,
                "n_block_observations": chunk.size,
                "mean_transformed_value": float(chunk.mean()),
                "sample_sd": float(chunk.std(ddof=1)),
                "hoeffding_cs_alpha": ALPHA_R / N_SCALE_BUDGETS,
                "hoeffding_cs_lower_at_100": float(cs.lower[-1]),
                "hoeffding_cs_upper_at_100": float(cs.upper[-1]),
            }
        )
    return pd.DataFrame(results), pd.DataFrame(scale_rows)


def main() -> int:
    raw = pd.read_csv(OBSERVATIONS)
    transformed = transform(raw)
    methods, summary = analyze(transformed)
    TRANSFORMED.parent.mkdir(parents=True, exist_ok=True)
    transformed.to_csv(TRANSFORMED, index=False, float_format="%.17g")
    summary.to_csv(SCALE_SUMMARY, index=False, float_format="%.17g")
    methods.to_csv(METHOD_RESULTS, index=False, float_format="%.17g")
    print(f"transformed {len(transformed)} source-verified block observations")
    print(f"wrote {SCALE_SUMMARY} and {METHOD_RESULTS}")
    print("exploratory/post hoc only; one case, no population estimate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
