"""Command-line entry points for the dashboard, guided demo, and replication check."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import cast

import numpy as np
import pandas as pd

from verified_too_early.config import ROOT

FULL_STEPS = (
    "setup",
    "lint",
    "test",
    "data",
    "audit",
    "simulate",
    "revocable",
    "track-b",
    "experiments",
    "figures",
    "readme",
    "paper",
    "archive",
    "talk",
)
QUICK_STEPS = ("lint", "test", "figures", "readme")


def demo(root: Path = ROOT) -> int:
    """Walk through a saved e-process path that verifies before the simulated fade."""
    path = root / "results" / "sim" / "trajectories.csv"
    if not path.exists():
        print("Saved trajectories are missing. Run `make simulate` first.", file=sys.stderr)
        return 2
    data = pd.read_csv(path)
    data = data[
        (data.method == "e_agrapa") & data.cell.str.contains("rate=0.02,onset=5", regex=False)
    ]
    threshold = np.log(1 / 0.05)
    choices: list[tuple[int, pd.DataFrame]] = []
    for _, trajectory in data.groupby("replicate", sort=True):
        crossed = trajectory[trajectory.log_wealth >= threshold]
        if not crossed.empty:
            choices.append((int(crossed.t.iloc[0]), trajectory))
    if not choices:
        print("No saved path crosses the registered threshold; the demo cannot show a crossing.")
        return 1
    _, trajectory = min(choices, key=lambda x: x[0])
    crossed_at = False
    print("Verified Too Early — 2 minute guided simulation demo")
    print("Claim: a simulated effect fades by scale; threshold: wealth >= 20 (alpha=0.05).")
    print("The saved trajectory illustrates the rule; it is one simulated path, not a frequency.")
    print("scale  true_mean  wealth_at_end  event")
    for step, chunk in trajectory.groupby("step", sort=True):
        mean = float(chunk.mu.iloc[0])
        wealth = float(np.exp(chunk.log_wealth.iloc[-1]))
        event = ""
        crossed = chunk[chunk.log_wealth >= threshold]
        if not crossed_at and not crossed.empty:
            crossed_at = True
            event = f"VERIFIED at observation {int(crossed.t.iloc[0])}"
        if mean <= 0.5:
            if event:
                event += "; "
            event += "claim fails at this scale"
        print(f"{int(cast(float, step)):>5}  {mean:>9.3f}  {wealth:>13.2f}  {event}")
    print("A crossing does not guarantee the effect persists at larger scales.")
    print("Open `vte dashboard` to inspect the path and other saved results.")
    return 0


def _hash_files(directory: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not directory.exists():
        return out
    for path in sorted(directory.rglob("*")):
        if not path.is_file() or path.name == "runtime.json":
            continue
        out[str(path.relative_to(directory))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def replicate(root: Path = ROOT, quick: bool = False) -> int:
    """Run the pipeline in an isolated copy and compare regenerated result files."""
    steps = QUICK_STEPS if quick else FULL_STEPS
    baseline = _hash_files(root / "results")
    with tempfile.TemporaryDirectory(prefix="vte-replicate-") as temp:
        checkout = Path(temp) / "repo"
        shutil.copytree(
            root,
            checkout,
            ignore=shutil.ignore_patterns(
                ".git",
                ".venv",
                ".mypy_cache",
                ".ruff_cache",
                "__pycache__",
                "raw",
                "cache",
            ),
        )
        for step in steps:
            print(f"\n$ make {step}", flush=True)
            result = subprocess.run(["make", step], cwd=checkout, check=False)
            if result.returncode:
                print(f"Replication stopped at `make {step}` (exit {result.returncode}).")
                return result.returncode
        generated = _hash_files(checkout / "results")
    missing = sorted(set(baseline) - set(generated))
    added = sorted(set(generated) - set(baseline))
    changed = sorted(k for k in set(baseline) & set(generated) if baseline[k] != generated[k])
    print("\nResult comparison (runtime.json is machine-dependent and excluded):")
    print(f"{len(changed)} changed, {len(added)} added, {len(missing)} missing")
    for label, paths in (("changed", changed), ("added", added), ("missing", missing)):
        for path in paths:
            print(f"  {label}: results/{path}")
    return 1 if missing or added or changed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vte", description="Verified Too Early results tools")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("dashboard", help="open the offline Textual results dashboard")
    sub.add_parser("demo", help="show a guided saved-path demo (no simulation run)")
    replicate_parser = sub.add_parser("replicate", help="rebuild outputs in an isolated copy")
    replicate_parser.add_argument(
        "--quick", action="store_true", help="skip data and simulation runs"
    )
    args = parser.parse_args(argv)
    if args.command == "dashboard":
        from verified_too_early.dashboard import Dashboard

        Dashboard().run()
        return 0
    if args.command == "demo":
        return demo()
    return replicate(quick=args.quick)


if __name__ == "__main__":
    raise SystemExit(main())
