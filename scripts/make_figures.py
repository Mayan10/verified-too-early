"""Build the simulation figures from committed result tables."""

from __future__ import annotations

import asyncio
import json
from typing import cast

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator
from textual.widgets import TabbedContent

from verified_too_early.config import RESULTS_DIR, ROOT
from verified_too_early.dashboard import Dashboard
from verified_too_early.metrics import proportion

SIM = RESULTS_DIR / "sim"
OUT = ROOT / "docs" / "figures"
ALPHA = 0.05
COLORS = {
    "peeking": "#332288",
    "bonferroni": "#88CCEE",
    "pocock": "#44AA99",
    "obf": "#117733",
    "e_constant": "#999933",
    "e_agrapa": "#DDCC77",
    "e_prpl": "#CC6677",
    "e_mixture": "#AA4499",
    "e_beta": "#882255",
}
LABELS = {
    "peeking": "Naive peeking",
    "bonferroni": "Bonferroni",
    "pocock": "Pocock",
    "obf": "O'Brien-Fleming",
    "e_constant": "E-process: constant",
    "e_agrapa": "E-process: aGRAPA",
    "e_prpl": "E-process: plug-in",
    "e_mixture": "E-process: bet mixture",
    "e_beta": "E-process: Beta mixture",
}


def _style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8,
            "axes.labelsize": 8,
            "axes.titlesize": 9,
            "legend.fontsize": 7,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.bbox": "tight",
        }
    )


def _save(fig: Figure, name: str) -> None:
    fig.savefig(OUT / f"{name}.pdf")
    fig.savefig(OUT / f"{name}.png", dpi=240)
    plt.close(fig)


def _load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    return (
        pd.read_csv(SIM / "curves.csv"),
        pd.read_csv(SIM / "metrics.csv"),
        pd.read_csv(SIM / "survival.csv"),
        pd.read_csv(SIM / "trajectories.csv"),
    )


def _line_with_ci(ax: Axes, frame: pd.DataFrame, y: str, lo: str, hi: str) -> None:
    for method_value, rows in frame.groupby("method", sort=False):
        method = str(method_value)
        rows = rows.sort_values("step")
        color = COLORS.get(method, "#666666")
        ax.plot(rows.step, rows[y], label=LABELS.get(method, method), color=color, lw=1.35)
        ax.fill_between(rows.step, rows[lo], rows[hi], color=color, alpha=0.12, linewidth=0)


def type_i_error(curves: pd.DataFrame) -> None:
    frame = curves[(curves.setting == "no_effect") & (curves.alpha == ALPHA) & (curves.step <= 20)]
    fig, axes = plt.subplots(1, 2, figsize=(6.7, 2.55), sharey=True)
    for ax, family in zip(axes, ("binary", "bounded"), strict=True):
        sub = frame[frame.family == family]
        _line_with_ci(ax, sub, "p_verified_by", "lo", "hi")
        ax.axhline(ALPHA, color="#777777", ls="--", lw=0.8)
        ax.set(title=family.capitalize(), xlabel="Number of looks", xlim=(1, 20), ylim=(0, 0.26))
        ax.set_xticks([1, 5, 10, 15, 20])
        ax.grid(axis="y", color="#dddddd", lw=0.5)
    axes[0].set_ylabel("False verification probability")
    axes[1].legend(frameon=False, bbox_to_anchor=(1.02, 1), loc="upper left", ncol=1)
    fig.suptitle("Type I error under the no-effect null (95% Wilson intervals)")
    fig.tight_layout()
    _save(fig, "type_i_error")


def power(curves: pd.DataFrame) -> None:
    frame = curves[
        (curves.setting == "true") & (curves.alpha == ALPHA) & np.isclose(curves.param_delta, 0.1)
    ]
    fig, axes = plt.subplots(1, 2, figsize=(6.7, 2.55), sharey=True)
    for ax, family in zip(axes, ("binary", "bounded"), strict=True):
        sub = frame[frame.family == family]
        _line_with_ci(ax, sub, "p_verified_by", "lo", "hi")
        ax.set(title=family.capitalize(), xlabel="Scale step", xlim=(1, 20), ylim=(0, 1.02))
        ax.set_xticks([1, 5, 10, 15, 20])
        ax.grid(axis="y", color="#dddddd", lw=0.5)
    axes[0].set_ylabel("Probability verified by step k")
    axes[1].legend(frameon=False, bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.suptitle("Power for a constant effect (δ = 0.1; 95% Wilson intervals)")
    fig.tight_layout()
    _save(fig, "power_by_scale")


def fade_grid(metrics: pd.DataFrame) -> None:
    frame = metrics[
        (metrics.setting == "fade")
        & (metrics.alpha == ALPHA)
        & (metrics.family == "binary")
        & (metrics.method.isin(["peeking", "obf", "e_agrapa", "e_beta"]))
    ].copy()
    frame["onset"] = frame.param_onset.astype(int)
    rates = sorted(frame.param_rate.unique())
    methods = ["peeking", "obf", "e_agrapa", "e_beta"]
    onset_colors = {1: "#332288", 3: "#44AA99", 5: "#CC6677", 10: "#999933"}
    fig, axes = plt.subplots(2, 2, figsize=(6.7, 4.3), sharex=True, sharey=True)
    for ax, method in zip(axes.flat, methods, strict=True):
        ax.set_xscale("log")
        ax.set_xlim(min(rates) * 0.8, max(rates) * 1.25)
        sub = frame[frame.method == method]
        for onset in (1, 3, 5, 10):
            rows = sub[sub.onset == onset].sort_values("param_rate")
            color = onset_colors[onset]
            ax.plot(
                rows.param_rate,
                rows.pvr_S,
                color=color,
                marker="o",
                ms=3,
                label=f"onset {onset}",
                lw=1.2,
            )
            ax.fill_between(
                rows.param_rate,
                rows.pvr_S_lo,
                rows.pvr_S_hi,
                color=color,
                alpha=0.14,
                linewidth=0,
            )
        short_title = {
            "e_agrapa": "aGRAPA e-process",
            "e_beta": "Beta mixture e-process",
        }.get(method, LABELS[method])
        ax.set_title(short_title)
        ax.set_xticks(rates, [f"{rate:g}" for rate in rates])
        ax.grid(axis="y", color="#dddddd", lw=0.5)
    for ax in axes[-1, :]:
        ax.tick_params(axis="x", labelrotation=25)
        for label in ax.get_xticklabels():
            label.set_ha("right")
    fig.supxlabel("Fade rate", y=0.02)
    fig.supylabel("Premature verification rate", x=0.02)
    axes[0, 1].legend(frameon=False, ncol=2, loc="upper left", bbox_to_anchor=(1.01, 1.0))
    fig.suptitle(
        "Premature verification by fade rate and onset (log x-axis; binary; \u03b1 = 0.05)"
    )
    fig.tight_layout(rect=(0.08, 0.08, 0.85, 0.94))
    _save(fig, "fade_grid")


def survival(survival_data: pd.DataFrame) -> None:
    frame = survival_data[survival_data.family == "binary"]
    fig, axes = plt.subplots(1, 2, figsize=(6.7, 2.55), sharex=True)
    for ax, y, lo, hi, title in [
        (axes[0], "surv_exact", "surv_exact_lo", "surv_exact_hi", "At exact verification step"),
        (axes[1], "surv_cum", "surv_cum_lo", "surv_cum_hi", "Cumulative through step k"),
    ]:
        for method_value, rows in frame.groupby("method", sort=False):
            method = str(method_value)
            rows = rows.sort_values("step")
            color = COLORS.get(method, "#666666")
            ax.plot(rows.step, rows[y], color=color, label=LABELS.get(method, method), lw=1.3)
            ax.fill_between(rows.step, rows[lo], rows[hi], color=color, alpha=0.12, linewidth=0)
        ax.set(title=title, xlabel="Verification step", xlim=(1, 20), ylim=(0, 1.03))
        ax.set_xticks([1, 5, 10, 15, 20])
        ax.grid(axis="y", color="#dddddd", lw=0.5)
    axes[0].set_ylabel("Share still holding at largest scale")
    axes[1].legend(frameon=False, bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.suptitle("Survival of early verifications (95% Wilson intervals)")
    fig.tight_layout()
    _save(fig, "verification_survival")


def time_to_verify(metrics: pd.DataFrame) -> None:
    frame = metrics[
        (metrics.alpha == ALPHA)
        & (metrics.family == "binary")
        & (metrics.setting.isin(["true", "fade"]))
        & metrics.tau_median.notna()
        & ((metrics.setting != "true") | np.isclose(metrics.param_delta, 0.1))
        & metrics.method.isin(["peeking", "bonferroni", "obf", "e_agrapa", "e_mixture", "e_beta"])
    ]
    order = ["peeking", "bonferroni", "obf", "e_agrapa", "e_mixture", "e_beta"]
    fig, ax = plt.subplots(figsize=(6.7, 2.65))
    spacing = 0.14
    for j, method in enumerate(order):
        rows = frame[frame.method == method]
        for offset, setting in [(-spacing, "true"), (spacing, "fade")]:
            sub = rows[rows.setting == setting]
            if sub.empty:
                continue
            # One point per simulation cell; cell variability is shown rather than hidden.
            x = j + offset
            y = sub.tau_median.to_numpy()
            lo = sub.tau_q25.to_numpy()
            hi = sub.tau_q75.to_numpy()
            color = COLORS[method]
            ax.errorbar(
                np.full(y.shape, x),
                y,
                yerr=np.vstack([y - lo, hi - y]),
                fmt="o",
                ms=3.2,
                capsize=1.5,
                color=color,
                mfc=("white" if setting == "fade" else color),
                alpha=0.82,
            )
    labels = [LABELS[m].replace("E-process: ", "E: ") for m in order]
    ax.set_xticks(range(len(order)), labels, rotation=20, ha="right")
    ax.set_ylabel("Median verification step (IQR bars)")
    ax.set_ylim(0.5, 20.5)
    ax.set_yticks([1, 5, 10, 15, 20])
    ax.grid(axis="y", color="#dddddd", lw=0.5)
    ax.scatter([], [], marker="o", color="#444444", label="Constant positive effect")
    ax.scatter([], [], marker="o", facecolors="white", edgecolors="#444444", label="Fading effect")
    ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 1.2))
    fig.tight_layout()
    _save(fig, "time_to_verification")


def wealth(trajectories: pd.DataFrame) -> None:
    frame = trajectories[
        (trajectories.replicate == 0)
        & (trajectories.method.isin(["e_agrapa", "e_constant", "e_mixture", "e_beta"]))
        & (trajectories.cell.str.contains("fade", regex=False))
    ]
    fig, ax = plt.subplots(figsize=(5.0, 2.9))
    for method_value, rows in frame.groupby("method", sort=False):
        method = str(method_value)
        rows = rows.sort_values("t")
        ax.plot(
            rows.t,
            np.exp(rows.log_wealth),
            label=LABELS[method],
            color=COLORS[method],
            lw=1.35,
        )
    ax.axhline(
        1 / ALPHA,
        color="#222222",
        ls="--",
        lw=1,
        label="1/\u03b1 threshold",
    )
    ax.set(
        xlabel="Observation",
        ylabel="E-process wealth (log scale)",
        title="One simulated fading-claim path",
    )
    ax.set_yscale("log")
    ax.grid(axis="y", color="#dddddd", lw=0.5)
    ax.legend(frameon=False, loc="best")
    _save(fig, "wealth_trajectory")


def confidence_sequence() -> None:
    frame = pd.read_csv(SIM / "cs_example.csv")
    fig, ax = plt.subplots(figsize=(5.2, 2.9))
    x = frame.step
    ax.plot(x, frame.mu, color="#222222", lw=1.5, label="True mean")
    ax.fill_between(
        x, frame.local_lower, frame.local_upper, color="#44AA99", alpha=0.2, label="Scale-local CS"
    )
    ax.plot(x, frame.pooled_lower, color="#332288", lw=1, ls="--", label="Pooled CS limits")
    ax.plot(x, frame.pooled_upper, color="#332288", lw=1, ls="--")
    ax.fill_between(
        x,
        frame.fixed_t_lower,
        frame.fixed_t_upper,
        color="#CC6677",
        alpha=0.13,
        label="Pooled fixed-sample interval",
    )
    ax.set(
        xlabel="Scale step",
        ylabel="Mean",
        ylim=(0.1, 0.85),
        title="Confidence intervals when the effect fades",
    )
    ax.set_xticks([1, 5, 10, 15, 20])
    ax.grid(axis="y", color="#dddddd", lw=0.5)
    ax.legend(frameon=False, ncol=2, loc="lower left")
    _save(fig, "confidence_sequence_fade")


def robustness(metrics: pd.DataFrame) -> None:
    frame = metrics[
        (metrics.alpha == ALPHA)
        & (metrics.family == "bounded")
        & metrics.setting.isin(["noise_growth", "misdeclared_range"])
        & (metrics.param_delta.fillna(0) == 0)
        & metrics.method.isin(
            ["peeking", "bonferroni", "obf", "e_constant", "e_agrapa", "e_prpl", "e_mixture"]
        )
    ]
    fig, axes = plt.subplots(1, 2, figsize=(6.7, 2.65), sharey=True)
    noise = frame[frame.setting == "noise_growth"].set_index("method")
    methods = [method for method in COLORS if method in noise.index]
    for i, method in enumerate(methods):
        row = noise.loc[method]
        axes[0].errorbar(
            i,
            row.verified,
            yerr=[[row.verified - row.verified_lo], [row.verified_hi - row.verified]],
            fmt="o",
            ms=3.5,
            capsize=2,
            color=COLORS[method],
        )
    labels = [LABELS[method].replace("E-process: ", "E: ") for method in methods]
    axes[0].set_xticks(range(len(methods)), labels, rotation=55, ha="right")
    axes[0].set(title="Growing noise", xlabel="Method")
    axes[0].grid(axis="y", color="#dddddd", lw=0.5)

    range_data = frame[frame.setting == "misdeclared_range"]
    for method_value, rows in range_data.groupby("method", sort=False):
        method = str(method_value)
        rows = rows.sort_values("param_eps")
        xs = rows.param_eps
        axes[1].plot(
            xs,
            rows.verified,
            marker="o",
            ms=3,
            color=COLORS[method],
            label=LABELS[method],
            lw=1.2,
        )
        axes[1].fill_between(
            xs,
            rows.verified_lo,
            rows.verified_hi,
            color=COLORS[method],
            alpha=0.12,
            linewidth=0,
        )
    axes[1].set(title="Misdeclared range", xlabel="Range misspecification ε")
    axes[1].grid(axis="y", color="#dddddd", lw=0.5)
    for ax in axes:
        ax.set_ylim(0, 0.35)
    axes[0].set_ylabel("False verification probability")
    axes[1].legend(frameon=False, bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.suptitle("Robustness under boundedness stress tests (95% Wilson intervals)")
    fig.tight_layout()
    _save(fig, "robustness")


def revocable() -> None:
    """Plot the separate revocation extension; estimates are descriptive simulation results."""
    path = SIM / "revocable_metrics.csv"
    if not path.exists():
        return
    data = pd.read_csv(path)
    primary = {"binary": "e_beta", "bounded": "e_agrapa"}
    data = data[data.apply(lambda row: row.verification_method == primary[row.family], axis=1)]
    always = data[data.setting == "true"].copy()
    fade = data[data.setting == "fade"].copy()
    fig, axes = plt.subplots(1, 2, figsize=(6.7, 2.7))
    colors = {"binary": "#332288", "bounded": "#117733"}
    always_summary = []
    for family, group in always.groupby("family", sort=True):
        n = int(group.n_reps.sum())
        k = round(float((group.false_revocation * group.n_reps).sum()))
        always_summary.append({"family": family, **proportion(k, n)})
    for i, row in enumerate(always_summary):
        color = colors[str(row["family"])]
        p = cast(float, row["p"])
        lo = cast(float, row["lo"])
        hi = cast(float, row["hi"])
        axes[0].errorbar(
            i,
            p,
            yerr=[[p - lo], [hi - p]],
            fmt="o",
            ms=3.5,
            capsize=2,
            color=color,
        )
    axes[0].axhline(0.05, color="#777777", ls="--", lw=0.8, label=r"$\alpha_R=0.05$")
    axes[0].set_xticks(
        range(len(always_summary)),
        [str(row["family"]) for row in always_summary],
    )
    axes[0].set(title="False revocation", ylabel="Probability", ylim=(0, 0.06))
    axes[0].grid(axis="y", color="#dddddd", lw=0.5)
    axes[0].legend(frameon=False)
    for family_value, group in fade.groupby("family"):
        family = str(family_value)
        points = []
        for rate, rate_group in group.groupby("param_rate"):
            verified_n = round(float((rate_group.verified * rate_group.n_reps).sum()))
            revoked_n = round(
                float(
                    (
                        rate_group.fade_revoked_given_verified
                        * rate_group.verified
                        * rate_group.n_reps
                    ).sum()
                )
            )
            points.append({"rate": rate, **proportion(revoked_n, verified_n)})
        summary = pd.DataFrame(points).sort_values("rate")
        axes[1].plot(
            summary.rate,
            summary.p,
            marker="o",
            ms=3.5,
            color=colors[family],
            label=family.capitalize(),
        )
        axes[1].fill_between(
            summary.rate,
            summary.lo,
            summary.hi,
            color=colors[family],
            alpha=0.12,
            linewidth=0,
        )
    axes[1].set(
        title="Fading claims", xlabel="Fade rate", ylabel="Revoked after verification", ylim=(0, 1)
    )
    axes[1].grid(axis="y", color="#dddddd", lw=0.5)
    axes[1].legend(frameon=False)
    fig.suptitle(r"Revocable extension ($\alpha_V=\alpha_R=0.05$; Hoeffding CS)")
    fig.tight_layout()
    _save(fig, "revocable_extension")


def verdict_audit() -> None:
    """Display label totals and selected-claim disagreement without implying scale order."""
    audit_path = RESULTS_DIR / "data_audit.json"
    summary_path = RESULTS_DIR / "real" / "track_b_summary.json"
    noise_path = RESULTS_DIR / "real" / "track_b_label_noise.csv"
    if not all(path.exists() for path in (audit_path, summary_path, noise_path)):
        return
    audit = json.loads(audit_path.read_text())
    track_b = json.loads(summary_path.read_text())
    noise = pd.read_csv(noise_path)
    verdicts = audit["counts"]["judgements_by_verdict"]
    names = ["verified", "falsified", "toy", "inconclusive"]
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.7))
    colors = ["#117733", "#CC6677", "#88CCEE", "#999999"]
    axes[0].bar(names, [verdicts[n] for n in names], color=colors)
    axes[0].set(title="Judgement labels", ylabel="Claim judgements")
    axes[0].tick_params(axis="x", rotation=35)
    axes[0].grid(axis="y", color="#dddddd", lw=0.5)

    labels = ["toy +\nnon-toy", "verified +\nfalsified"]
    counts = [
        track_b["n_selected_claims_with_toy_and_non_toy"],
        track_b["n_selected_with_verified_and_falsified"],
    ]
    axes[1].bar(labels, counts, color=["#88CCEE", "#CC6677"])
    axes[1].set(title="Selected claim co-occurrence", ylabel="Claims")
    axes[1].grid(axis="y", color="#dddddd", lw=0.5)

    axes[2].errorbar(
        noise.flip_probability,
        noise.mean_conflicted_share,
        yerr=[
            noise.mean_conflicted_share - noise.perturbation_q025,
            noise.perturbation_q975 - noise.mean_conflicted_share,
        ],
        fmt="o-",
        color="#332288",
        ms=3.5,
        capsize=2,
    )
    axes[2].set(
        title="Symmetric flip sensitivity",
        xlabel="Flip probability",
        ylabel="Conflicted selected claims",
        ylim=(0, 0.22),
    )
    axes[2].grid(axis="y", color="#dddddd", lw=0.5)
    fig.suptitle("Descriptive verdict audit; toy carries no direction")
    fig.tight_layout()
    _save(fig, "verdict_audit")


def track_c_case_study() -> None:
    """Plot the one source-checked case without implying population-level uncertainty."""
    real_dir = RESULTS_DIR / "real"
    scale_path = real_dir / "track_c_scale_summary.csv"
    method_path = real_dir / "track_c_method_results.csv"
    if not scale_path.exists() or not method_path.exists():
        return
    scale = pd.read_csv(scale_path)
    methods = pd.read_csv(method_path)
    fig, axes = plt.subplots(1, 2, figsize=(6.7, 2.8), gridspec_kw={"width_ratios": [1, 1.45]})

    axes[0].set_xscale("log")
    axes[0].errorbar(
        scale.axis_value_neurons,
        scale.mean_transformed_value,
        yerr=[
            scale.mean_transformed_value - scale.hoeffding_cs_lower_at_100,
            scale.hoeffding_cs_upper_at_100 - scale.mean_transformed_value,
        ],
        fmt="o-",
        color="#332288",
        ms=3.5,
        capsize=2,
    )
    axes[0].axhline(0.5, color="#777777", ls="--", lw=0.8)
    axes[0].set(
        xlabel="Hidden width (neurons; log scale)",
        ylabel="Mean closeness score",
        ylim=(0, 1),
        title="Observed block scores",
    )
    axes[0].grid(axis="y", color="#dddddd", lw=0.5)

    method_order = [
        "peeking",
        "bonferroni",
        "pocock",
        "obf",
        "e_constant",
        "e_agrapa",
        "e_prpl",
        "e_mixture",
        "e_beta",
    ]
    visible = methods[methods.status != "not_applicable"].set_index("method").reindex(method_order)
    y = np.arange(len(method_order))
    for yi, method in zip(y, method_order, strict=True):
        row = visible.loc[method]
        if pd.isna(row.crossing_width_neurons):
            axes[1].text(0.02, yi, "no crossing", va="center", fontsize=6)
            continue
        width = float(row.crossing_width_neurons)
        axes[1].scatter(width, yi, color=COLORS[method], marker="o", s=24, zorder=3)
        if pd.notna(row.revoked_at_later_width_neurons):
            axes[1].scatter(
                float(row.revoked_at_later_width_neurons),
                yi,
                color="#CC6677",
                marker="x",
                s=28,
                zorder=4,
            )
    axes[1].set_xscale("log")
    width_ticks = scale.axis_value_neurons.to_numpy(dtype=float)
    width_labels = [str(int(x)) for x in width_ticks]
    for ax in axes:
        ax.xaxis.set_major_locator(FixedLocator([float(x) for x in width_ticks]))
        ax.xaxis.set_major_formatter(FixedFormatter(width_labels))
        ax.xaxis.set_minor_locator(NullLocator())
    axes[1].set_yticks(y, [LABELS[m].replace("E-process: ", "E: ") for m in method_order])
    axes[1].set_xlim(27, 260)
    axes[1].set_xlabel("Width where first verified (neurons)")
    axes[1].set_title("First crossing by method")
    axes[1].grid(axis="x", color="#dddddd", lw=0.5)
    fig.suptitle("Exploratory Track C case: one sweep, four widths")
    fig.text(
        0.5,
        0.005,
        "Intervals: per-width Hoeffding CS at alpha=0.0025; one case, not a population estimate.",
        ha="center",
        fontsize=6.5,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 0.94))
    _save(fig, "track_c_case_study")


async def _capture_dashboard_screens() -> None:
    app = Dashboard(RESULTS_DIR)
    async with app.run_test(size=(120, 40)) as pilot:
        for pane, name in (
            ("overview-tab", "overview"),
            ("explorer-tab", "simulation_explorer"),
            ("replay-tab", "eprocess_replay"),
            ("audit-tab", "verdict_audit"),
            ("track-c-tab", "track_c_browser"),
            ("reproduce-tab", "reproduce"),
        ):
            app.query_one(TabbedContent).active = pane
            await pilot.pause()
            app.save_screenshot(filename=f"dashboard_{name}.svg", path=str(OUT))


def dashboard_screenshots() -> None:
    """Save representative headless dashboard screens for the README."""
    asyncio.run(_capture_dashboard_screens())


def main() -> int:
    _style()
    OUT.mkdir(parents=True, exist_ok=True)
    curves, metrics, survival_data, trajectories = _load()
    type_i_error(curves)
    power(curves)
    fade_grid(metrics)
    survival(survival_data)
    time_to_verify(metrics)
    wealth(trajectories)
    confidence_sequence()
    robustness(metrics)
    revocable()
    verdict_audit()
    track_c_case_study()
    dashboard_screenshots()
    real_dir = RESULTS_DIR / "real"
    if not real_dir.exists():
        print("Real-data verdict and Track C figures skipped: results/real/ is not available yet.")
    print(f"wrote simulation figures to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
