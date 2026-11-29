"""Run the Track A simulations and write results/sim/.

Usage: uv run python scripts/simulate.py
"""

from __future__ import annotations

import json
import platform
import sys
import time

import pandas as pd

from verified_too_early import __version__
from verified_too_early.config import DEFAULT_SEED, SIM_RESULTS_DIR
from verified_too_early.sim.runner import design_config, run_all, survival_frame

FLOAT_FORMAT = "%.6g"


def main() -> int:
    start = time.perf_counter()
    out = run_all()
    SIM_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(out.curves).to_csv(
        SIM_RESULTS_DIR / "curves.csv", index=False, float_format=FLOAT_FORMAT
    )
    pd.DataFrame(out.metrics).to_csv(
        SIM_RESULTS_DIR / "metrics.csv", index=False, float_format=FLOAT_FORMAT
    )
    survival_frame(out).to_csv(
        SIM_RESULTS_DIR / "survival.csv", index=False, float_format=FLOAT_FORMAT
    )
    pd.concat(out.trajectories, ignore_index=True).to_csv(
        SIM_RESULTS_DIR / "trajectories.csv", index=False, float_format=FLOAT_FORMAT
    )
    if out.cs_example is not None:
        out.cs_example.to_csv(
            SIM_RESULTS_DIR / "cs_example.csv", index=False, float_format=FLOAT_FORMAT
        )
    config = {
        "generated_by": "scripts/simulate.py",
        "package_version": __version__,
        "base_seed": DEFAULT_SEED,
        **design_config(),
    }
    (SIM_RESULTS_DIR / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    runtime = {
        "seconds": round(time.perf_counter() - start, 1),
        "python": platform.python_version(),
        "machine": platform.machine(),
        "system": platform.system(),
        "note": "wall-clock time of the last run; the only file in results/sim that varies",
    }
    (SIM_RESULTS_DIR / "runtime.json").write_text(json.dumps(runtime, indent=2) + "\n")
    print(f"wrote {SIM_RESULTS_DIR} in {runtime['seconds']} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
