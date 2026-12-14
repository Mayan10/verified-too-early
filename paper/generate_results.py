"""Generate paper macros directly from saved simulation and Track B outputs."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "results" / "sim"
REAL = ROOT / "results" / "real"
OUT = ROOT / "paper" / "generated_results.tex"
TABLES = ROOT / "paper" / "generated_tables.tex"


def _metric(
    frame: pd.DataFrame,
    *,
    setting: str,
    family: str,
    method: str,
    key: str,
) -> float:
    row = frame[
        (frame.setting == setting)
        & (frame.family == family)
        & (frame.method == method)
        & (frame.alpha == 0.05)
    ]
    if len(row) != 1:
        raise ValueError(f"expected one row for {setting}/{family}/{method}, got {len(row)}")
    return float(row.iloc[0][key])


def _percent(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}%}".replace("%", r"\%")


def _wilson(successes: int, total: int) -> tuple[float, float]:
    if total == 0:
        return float("nan"), float("nan")
    z = 1.959963984540054
    p = successes / total
    scale = 1 + z * z / total
    center = (p + z * z / (2 * total)) / scale
    half = z * ((p * (1 - p) / total + z * z / (4 * total * total)) ** 0.5) / scale
    return max(0.0, center - half), min(1.0, center + half)


def _rate_cell(successes: int, total: int) -> str:
    low, high = _wilson(successes, total)
    return f"{_percent(successes / total)} ({_percent(low, 2)}, {_percent(high, 2)})"


def _weighted_count(frame: pd.DataFrame, rate: str) -> tuple[int, int]:
    total = int(frame.n_reps.sum())
    successes = round(float((frame[rate] * frame.n_reps).sum()))
    return successes, total


def _write_tables(metrics: pd.DataFrame, revocable: pd.DataFrame, noise: pd.DataFrame) -> None:
    primary = metrics[(metrics.alpha == 0.05) & (metrics.family == "binary")]
    selected_methods = [
        ("peeking", "Naive peeking"),
        ("obf", "O'Brien--Fleming"),
        ("e_agrapa", "aGRAPA e-process"),
        ("e_beta", "Beta-mixture e-process"),
    ]
    primary_lines = [
        r"\begin{tabular}{lccc}",
        r"\toprule",
        r"Method & No-effect false verification & Constant-effect power & "
        r"Fade premature verification \\",
        r"\midrule",
    ]
    for method, label in selected_methods:
        groups = {
            name: primary[(primary.method == method) & (primary.setting == setting)]
            for name, setting in (
                ("null", "no_effect"),
                ("true", "true"),
                ("fade", "fade"),
            )
        }
        groups["true"] = groups["true"][groups["true"].param_delta == 0.1]
        groups["fade"] = groups["fade"][~groups["fade"].holds_at_S]
        cells: list[str] = []
        for group in groups.values():
            successes, total = _weighted_count(group, "verified")
            cells.append(_rate_cell(successes, total))
        primary_lines.append(f"{label} & {' & '.join(cells)} \\\\")
    primary_lines.extend([r"\bottomrule", r"\end{tabular}"])

    extension = revocable[
        (revocable.alpha_V == 0.05)
        & (revocable.alpha_R == 0.05)
        & (revocable.setting.isin(["true", "fade"]))
    ]
    extension_pairs = [
        ("peeking", "binary", "Naive peeking"),
        ("obf", "binary", "O'Brien--Fleming"),
        ("e_agrapa", "binary", "aGRAPA e-process"),
        ("e_agrapa", "bounded", "aGRAPA e-process"),
        ("e_beta", "binary", "Beta-mixture e-process"),
    ]
    extension_lines = [
        r"\begin{tabular}{llcc}",
        r"\toprule",
        r"Verification method & Family & Fading claims revoked & False revocation \\",
        r"\midrule",
    ]
    for method, family, label in extension_pairs:
        fade_rows = extension[
            (extension.verification_method == method)
            & (extension.family == family)
            & (extension.setting == "fade")
        ]
        true_rows = extension[
            (extension.verification_method == method)
            & (extension.family == family)
            & (extension.setting == "true")
        ]
        verified = round(float((fade_rows.verified * fade_rows.n_reps).sum()))
        revoked = round(
            float(
                (
                    fade_rows.fade_revoked_given_verified * fade_rows.verified * fade_rows.n_reps
                ).sum()
            )
        )
        false_revoked, n_true = _weighted_count(true_rows, "false_revocation")
        extension_lines.append(
            f"{label} & {family} & {_rate_cell(revoked, verified)} & "
            f"{_rate_cell(false_revoked, n_true)} \\\\"
        )
    extension_lines.extend([r"\bottomrule", r"\end{tabular}"])

    noise_lines = [
        r"\begin{tabular}{ccc}",
        r"\toprule",
        r"Flip rate & Mean conflict & Perturbation quantiles \\",
        r"\midrule",
    ]
    for row in noise.itertuples(index=False):
        low, high = _percent(row.perturbation_q025), _percent(row.perturbation_q975)
        noise_lines.append(
            f"{_percent(row.flip_probability)} & {_percent(row.mean_conflicted_share)} & "
            f"[{low}, {high}] \\\\"
        )
    noise_lines.extend([r"\bottomrule", r"\end{tabular}"])
    track_c_path = REAL / "track_c_method_results.csv"
    track_c_lines = [
        r"\begin{tabular}{p{0.38\linewidth}cc}",
        r"\toprule",
        r"Method & Crossing & Revoked later \\",
        r"\midrule",
    ]
    if track_c_path.exists():
        track_c = pd.read_csv(track_c_path)
        method_labels = {
            "peeking": "Naive peeking",
            "bonferroni": "Bonferroni",
            "pocock": "Pocock",
            "obf": "O'Brien--Fleming",
            "e_constant": "Constant-bet e-process",
            "e_agrapa": "aGRAPA e-process",
            "e_prpl": "Plug-in e-process",
            "e_mixture": "Bet-mixture e-process",
            "e_beta": "Beta-mixture e-process",
        }
        for row in track_c.itertuples(index=False):
            crossing = (
                f"{int(row.crossing_width_neurons)}"
                if pd.notna(row.crossing_width_neurons)
                else "--"
            )
            revoked = (
                f"{int(row.revoked_at_later_width_neurons)}"
                if pd.notna(row.revoked_at_later_width_neurons)
                else "No"
            )
            track_c_lines.append(
                " & ".join((method_labels[str(row.method)], crossing, revoked)) + chr(92) * 2
            )
    track_c_lines.extend([r"\bottomrule", r"\end{tabular}"])
    TABLES.write_text(
        "% Generated from results/ by paper/generate_results.py.\n"
        + r"\newcommand{\PrimaryResultsTable}{"
        + "\n"
        + "\n".join(primary_lines)
        + "\n}\n"
        + r"\newcommand{\RevocationResultsTable}{"
        + "\n"
        + "\n".join(extension_lines)
        + "\n}\n"
        + r"\newcommand{\LabelNoiseTable}{"
        + "\n"
        + "\n".join(noise_lines)
        + "\n}\n"
        + r"\newcommand{\TrackCMethodResultsTable}{"
        + "\n"
        + "\n".join(track_c_lines)
        + "\n}\n",
        encoding="utf-8",
    )


def generate() -> str:
    metrics = pd.read_csv(SIM / "metrics.csv")
    b = json.loads((REAL / "track_b_summary.json").read_text(encoding="utf-8"))
    noise = pd.read_csv(REAL / "track_b_label_noise.csv")
    revocable = pd.read_csv(SIM / "revocable_metrics.csv")
    track_c = pd.read_csv(REAL / "track_c_logbook_manifest.csv")
    track_c_screen_path = REAL / "track_c_readme_screen.csv"
    track_c_screen = pd.read_csv(track_c_screen_path) if track_c_screen_path.exists() else None
    track_c_review_path = REAL / "track_c_case_review.csv"
    track_c_review = pd.read_csv(track_c_review_path) if track_c_review_path.exists() else None
    track_c_methods_path = REAL / "track_c_method_results.csv"
    track_c_methods = pd.read_csv(track_c_methods_path) if track_c_methods_path.exists() else None
    no_effect = _metric(
        metrics, setting="no_effect", family="binary", method="e_agrapa", key="verified"
    )
    peeking = _metric(
        metrics, setting="no_effect", family="binary", method="peeking", key="verified"
    )
    fade_rows = metrics[
        (metrics.setting == "fade")
        & (metrics.family == "binary")
        & (metrics.method == "e_agrapa")
        & (metrics.alpha == 0.05)
        & ~metrics.holds_at_S
    ]
    if fade_rows.empty:
        raise ValueError("no registered binary fade cells with a failing final mean")
    fade = float(fade_rows.verified.mean())
    last_noise = noise.loc[noise.flip_probability == 0.20].iloc[0]
    status = track_c.status.value_counts().to_dict()
    unresolved = sum(
        int(status.get(name, 0)) for name in ("not_attempted", "rate_limited", "retryable")
    )
    triage_candidate_count = (
        int(track_c_screen.triage_candidate.sum()) if track_c_screen is not None else 0
    )
    source_eligible_count = (
        int(track_c_review.status.str.startswith("source_eligible").sum())
        if track_c_review is not None
        else 0
    )
    track_c_verified_count = (
        int((track_c_methods.status == "verified").sum()) if track_c_methods is not None else 0
    )
    track_c_revoked_count = (
        int(track_c_methods.revoked_at_later_width_neurons.notna().sum())
        if track_c_methods is not None
        else 0
    )
    lines = [
        "% Generated by paper/generate_results.py; do not edit by hand.",
        rf"\newcommand{{\SimEFalse}}{{{_percent(no_effect)}}}",
        rf"\newcommand{{\SimPeekingFalse}}{{{_percent(peeking)}}}",
        rf"\newcommand{{\SimFadePVR}}{{{_percent(fade)}}}",
        rf"\newcommand{{\TrackBClaims}}{{{int(b['n_claims_in_snapshot']):,}}}",
        rf"\newcommand{{\TrackBSelected}}{{{int(b['n_quantitative_scale_dependent_claims']):,}}}",
        rf"\newcommand{{\TrackBConflicts}}{{{int(b['n_selected_with_verified_and_falsified']):,}}}",
        rf"\newcommand{{\TrackBUnanimous}}{{{int(b['n_selected_unanimous_across_logbooks']):,}}}",
        rf"\newcommand{{\TrackBConflicted}}{{{int(b['n_selected_conflicted_across_logbooks']):,}}}",
        rf"\newcommand{{\TrackBUnanimousVerified}}{{{int(b['unanimous_selected_by_label']['verified']):,}}}",
        rf"\newcommand{{\TrackBUnanimousFalsified}}{{{int(b['unanimous_selected_by_label']['falsified']):,}}}",
        rf"\newcommand{{\TrackBUnanimousToy}}{{{int(b['unanimous_selected_by_label']['toy']):,}}}",
        rf"\newcommand{{\TrackBUnanimousInconclusive}}{{{int(b['unanimous_selected_by_label']['inconclusive']):,}}}",
        rf"\newcommand{{\TrackBNoiseMean}}{{{_percent(last_noise.mean_conflicted_share)}}}",
        rf"\newcommand{{\TrackBNoiseLow}}{{{_percent(last_noise.perturbation_q025)}}}",
        rf"\newcommand{{\TrackBNoiseHigh}}{{{_percent(last_noise.perturbation_q975)}}}",
        rf"\newcommand{{\TrackCAccessible}}{{{int(status.get('available', 0)):,}}}",
        rf"\newcommand{{\TrackCInaccessible}}{{{int(status.get('inaccessible', 0)):,}}}",
        rf"\newcommand{{\TrackCMissing}}{{{int(status.get('unavailable', 0)):,}}}",
        rf"\newcommand{{\TrackCUnresolved}}{{{unresolved:,}}}",
        rf"\newcommand{{\TrackCTriageCandidates}}{{{triage_candidate_count:,}}}",
        rf"\newcommand{{\TrackCSourceEligible}}{{{source_eligible_count:,}}}",
        rf"\newcommand{{\TrackCVerifiedMethods}}{{{track_c_verified_count:,}}}",
        rf"\newcommand{{\TrackCRevokedMethods}}{{{track_c_revoked_count:,}}}",
        "",
    ]
    text = "\n".join(lines)
    OUT.write_text(text, encoding="utf-8")
    _write_tables(metrics, revocable, noise)
    return text


if __name__ == "__main__":
    print(f"generated {OUT.relative_to(ROOT)}")
    generate()
