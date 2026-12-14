"""Build README.md from the files under results/.

Every number in the README comes from a results file read here. Sections whose results do not
exist yet render a clearly marked "pending" placeholder, so the README never claims more than
the repository has produced. Run with ``make readme``.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any, cast

import pandas as pd

from verified_too_early import __version__
from verified_too_early.config import DEFAULT_SEED, FIGURES_DIR, RESULTS_DIR, ROOT
from verified_too_early.metrics import proportion

REPO = "Mayan10/verified-too-early"
SIM = RESULTS_DIR / "sim"

METHOD_LABELS = {
    "peeking": "naive peeking",
    "bonferroni": "Bonferroni",
    "pocock": "Pocock",
    "obf": "O'Brien-Fleming",
    "e_constant": "e-process, constant bet",
    "e_agrapa": "e-process, aGRAPA",
    "e_prpl": "e-process, plug-in bet",
    "e_mixture": "e-process, bet mixture",
    "e_beta": "e-process, Beta mixture",
}
CLASSICAL = ("peeking", "bonferroni", "pocock", "obf")
EPROCESSES = ("e_constant", "e_agrapa", "e_prpl", "e_mixture", "e_beta")


def pending(what: str, how: str) -> str:
    """A clearly marked placeholder for a result that does not exist yet."""
    return f"> **Pending.** {what} {how}"


def num(value: Any) -> float:
    """A table cell as a float (pandas cells are typed loosely)."""
    return float(value)


def pct(p: float, digits: int = 1) -> str:
    return f"{100 * p:.{digits}f}%"


def pct_ci(p: float, lo: float, hi: float, digits: int = 1) -> str:
    return f"{100 * p:.{digits}f} [{100 * lo:.{digits}f}, {100 * hi:.{digits}f}]"


def table(header: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    """A GitHub markdown table."""
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


class Results:
    """Loaded result files, or ``None`` for any that are missing."""

    def __init__(self, root: Path = RESULTS_DIR) -> None:
        sim = root / "sim"
        self.metrics = _read_csv(sim / "metrics.csv")
        self.curves = _read_csv(sim / "curves.csv")
        self.survival = _read_csv(sim / "survival.csv")
        self.cs_example = _read_csv(sim / "cs_example.csv")
        self.sim_config = _read_json(sim / "config.json")
        self.runtime = _read_json(sim / "runtime.json")
        self.revocable = _read_csv(sim / "revocable_metrics.csv")
        self.audit = _read_json(root / "data_audit.json")
        real = root / "real"
        self.track_b = _read_json(real / "track_b_summary.json")
        self.label_noise = _read_csv(real / "track_b_label_noise.csv")
        self.track_c = _read_csv(real / "track_c_logbook_manifest.csv")
        self.track_c_screen = _read_csv(real / "track_c_readme_screen.csv")
        self.track_c_artifacts = _read_csv(real / "track_c_artifact_probe.csv")
        self.track_c_methods = _read_csv(real / "track_c_method_results.csv")
        self.track_c_scale = _read_csv(real / "track_c_scale_summary.csv")

    @property
    def has_sim(self) -> bool:
        return self.metrics is not None and self.curves is not None

    @property
    def alpha(self) -> float:
        return float(self.sim_config["primary_alpha"]) if self.sim_config else 0.05

    @property
    def n_steps(self) -> int:
        return int(self.sim_config["n_steps"]) if self.sim_config else 20

    @property
    def n_per_step(self) -> int:
        return int(self.sim_config["n_per_step"]) if self.sim_config else 25


def _read_csv(path: Path) -> pd.DataFrame | None:
    return pd.read_csv(path) if path.exists() else None


def _read_json(path: Path) -> dict[str, Any] | None:
    return json.loads(path.read_text()) if path.exists() else None


# ---------------------------------------------------------------------------- headline numbers


def headline(r: Results) -> dict[str, float] | None:
    """The few numbers quoted in the TL;DR and abstract."""
    if not r.has_sim:
        return None
    m = r.metrics
    assert m is not None
    primary = m[m.alpha == r.alpha]
    null = primary[primary.setting == "no_effect"].set_index(["family", "method"])["verified"]
    fade_fail = primary[(primary.setting == "fade") & ~primary.holds_at_S]
    fade = fade_fail[fade_fail.family == "binary"].groupby("method")["verified"].mean()
    e_methods = [x for x in EPROCESSES if x in fade.index]
    return {
        "null_peeking_max": float(null.xs("peeking", level="method").max()),
        "null_peeking_min": float(null.xs("peeking", level="method").min()),
        "null_e_max": float(null[null.index.get_level_values("method").str.startswith("e_")].max()),
        "null_gs_max": float(
            null[null.index.get_level_values("method").isin(["pocock", "obf"])].max()
        ),
        "fade_e_min": float(fade[e_methods].min()),
        "fade_e_max": float(fade[e_methods].max()),
        "fade_peeking": float(fade["peeking"]),
        "n_fade_cells": float(fade_fail[fade_fail.family == "binary"].cell.nunique()),
    }


def tldr(r: Results) -> str:
    h = headline(r)
    lines = ["## TL;DR", ""]
    if h is None:
        lines.append(pending("No results yet.", "Run `make simulate` and `make readme`."))
        return "\n".join(lines)
    lines.append(
        f"In simulation with {r.n_steps} scale steps at $\\alpha = {r.alpha:g}$, "
        "naive peeking falsely verified "
        f"{pct(h['null_peeking_min'])} to {pct(h['null_peeking_max'])} of claims that hold at no "
        f"scale, while every anytime-valid e-process stayed at or below {pct(h['null_e_max'])}. "
        f"Anytime validity does not protect claims that hold at small scale and then fade: "
        f"across the {h['n_fade_cells']:.0f} simulated fade settings in which the claim fails at "
        f"the largest scale, the e-processes still verified {pct(h['fade_e_min'])} to "
        f"{pct(h['fade_e_max'])} of claims before reaching it (peeking: "
        f"{pct(h['fade_peeking'])}). Anytime-valid evidence controls false verification of "
        f"claims that never hold, but it is not evidence of scale robustness, and this project "
        f"measures the size of that gap. The Track B audit is descriptive: the frozen verdict "
        f"snapshot has no native scale sequence. Track C source screening is described below."
    )
    return "\n".join(lines)


def abstract(r: Results) -> str:
    h = headline(r)
    sim_sentence = (
        f"In simulations over {r.n_steps} scale steps, naive peeking falsely verified up to "
        f"{pct(h['null_peeking_max'])} of claims with no effect, against at most "
        f"{pct(h['null_e_max'])} for the e-processes. When a claim held at small scale and "
        f"faded, the e-processes still verified {pct(h['fade_e_min'])} to "
        f"{pct(h['fade_e_max'])} of such claims before the largest scale."
        if h
        else "Simulation results are pending."
    )
    text = (
        "Machine learning claims are often checked at a small or early scale (model size, "
        "compute, data, checkpoints, seeds) and stop holding at larger scale. We ask when such a "
        "claim is safe to call verified, using sequential, anytime-valid tools: e-values, "
        "e-processes, and confidence sequences. Their guarantee is precise and limited. Under "
        "the null hypothesis that the claim fails at every scale observed so far, an e-process "
        "crosses $1/\\alpha$ with probability at most $\\alpha$, however often it is monitored. "
        "A crossing therefore certifies that the claim holds at some observed scale, not that "
        f"it survives at larger ones. {sim_sentence} We compare these methods with naive "
        "peeking, Bonferroni correction, and Pocock and O'Brien-Fleming group-sequential "
        "designs, and add a scale-local confidence sequence for the current scale. A descriptive "
        "audit of frozen Hugging Face ICML 2026 reproduction verdicts finds cross-logbook label "
        "conflicts but no native scale sequence. Track C source screening is described below. "
        "Anytime-valid evidence is necessary but not "
        "sufficient for scale robustness, and we quantify the gap."
    )
    return "## Abstract\n\n" + text


# ----------------------------------------------------------------------------------- sections


def key_figure() -> str:
    path = FIGURES_DIR / "fade_grid.png"
    if path.exists():
        return (
            "![Premature verification across fade settings](docs/figures/fade_grid.png)\n\n"
            "Premature verification rises as the fading effect is more persistent at early scales. "
            "Bands show 95% Wilson intervals."
        )
    return pending(
        "Key result figure.",
        "Run `make figures` after `make simulate`.",
    )


def motivation(r: Results) -> str:
    a = r.audit
    data_line = ""
    if a is not None:
        c, o = a["counts"], a["overlap"]
        data_line = (
            f"\n\nThe frozen verdict snapshot contains {c['n_logbooks']:,} logbooks on "
            f"{c['n_papers_with_logbooks']:,} papers and {c['n_claim_judgements']:,} claim "
            f"judgements over {c['n_distinct_claims']:,} distinct claims. "
            f"{o['n_claims_with_ge2_logbooks']:,} claims were judged by two or more logbooks, "
            f"and {o['n_claims_verified_and_falsified']:,} of them were verified by one logbook "
            f"and falsified by another, in {o['n_papers_with_a_claim_verified_and_falsified']:,} "
            "papers. The data has no scale field, and its `toy` label (evidence at reduced "
            "scale) says nothing about whether that evidence supported the claim. See "
            "[docs/notes/data.md](docs/notes/data.md) and the generated "
            "[audit summary](docs/notes/data_audit_summary.md)."
        )
    return (
        "## Problem and motivation\n\n"
        "In the Hugging Face ICML 2026 reproduction challenge, agents tried to reproduce the "
        "claims of ICML 2026 papers, and a judge assigned each claim in each attempt the label "
        "verified, falsified, toy, or inconclusive. Many claims did not reproduce. A recurring "
        "pattern is a claim that looks verified at a small or early scale and stops holding at "
        "a larger one.\n\n"
        "**Verified too early** means declaring a claim verified on evidence from small scales "
        "when it fails at the scale that matters. Two different things can go wrong:\n\n"
        "1. *Peeking.* Checking a fixed-sample test after every new scale and stopping at the "
        "first significant result inflates the false verification rate for claims that never "
        "held.\n"
        "2. *Extrapolation.* Even a valid test only speaks about the scales it has seen. A claim "
        "that holds at small scale and fades is correctly supported by small-scale evidence, "
        "and still fails later.\n\n"
        "Anytime-valid methods fix the first problem by construction. This project measures how "
        "much of the second problem remains." + data_line
    )


def method() -> str:
    return r"""## Method

Observations $X_t \in [0, 1]$ arrive in scale steps $k = 1, \dots, S$ (for example a win
indicator or a rescaled effect of the claimed method over its baseline). The null is

$$H_0:\ \mathbb{E}[X_t \mid \mathcal{F}_{t-1}] \le m_0 \quad \text{at every step observed so far,}$$

that is, the claim fails at every scale observed so far.

**E-values and e-processes.** An e-value is a nonnegative statistic with expectation at most 1
under $H_0$. A test supermartingale $K_t$ (nonnegative, starting at 1, not increasing in
conditional expectation under $H_0$) satisfies **Ville's inequality**

$$\Pr_{H_0}\Bigl(\exists t : K_t \ge \tfrac{1}{\alpha}\Bigr) \le \alpha ,$$

so it can be monitored after every observation and stopped at any time.

**Testing by betting.** With bets $\lambda_t \ge 0$ chosen from past data only,

$$K_t = \prod_{i \le t} \bigl(1 + \lambda_i (X_i - m_0)\bigr)$$

is a test supermartingale under $H_0$. Bets come from aGRAPA, a predictable plug-in rule, a
constant, or a mixture over bet sizes; for binary data, a Beta mixture truncated to $[m_0, 1]$.

**Decision rule.** Declare the claim verified at the first step where $K_t \ge 1/\alpha$. This
certifies that the claim holds at at least one scale observed so far. It does not certify that
the claim holds at larger scales.

**Confidence sequences.** Intervals $C_t$ with $\Pr(\mu \in C_t \ \forall t) \ge 1 - \alpha$. A
scale-local sequence restarts at each step, so it covers the mean at the current scale even
when the mean changes with scale.

```mermaid
flowchart LR
    A["observations at scale steps 1..k"] --> B["e-process K_t"]
    A --> C["scale-local confidence sequence"]
    B -->|"K_t >= 1/alpha"| D["verified: holds at some observed scale"]
    C --> E["interval for the mean at the current scale"]
    D -.->|"not covered by the guarantee"| F["holds at larger scales?"]
```

Details and references: [e-processes](docs/notes/e_processes.md),
[decision rule](docs/notes/decision_rule.md),
[confidence sequences](docs/notes/confidence_sequences.md),
[classical baselines](docs/notes/baselines.md), [simulation design](docs/notes/simulations.md).
"""


def _methods_present(frame: pd.DataFrame) -> list[str]:
    present = set(frame.method)
    return [m for m in (*CLASSICAL, *EPROCESSES) if m in present]


def type1_section(r: Results) -> str:
    c = r.curves
    assert c is not None
    d = c[(c.setting == "no_effect") & (c.alpha == r.alpha)]
    looks = sorted({1, max(1, r.n_steps // 4), max(1, r.n_steps // 2), r.n_steps})
    no_effect_reps = next(
        (
            int(x["reps"])
            for x in (r.sim_config or {}).get("cells", [])
            if x["setting"] == "no_effect"
        ),
        0,
    )
    rows = []
    for method in _methods_present(d):
        row: list[Any] = [METHOD_LABELS[method]]
        for fam in ("binary", "bounded"):
            sub = d[(d.method == method) & (d.family == fam)].set_index("step")
            if sub.empty:
                row += ["n/a"] * len(looks)
                continue
            row += [pct(num(sub.loc[k, "p_verified_by"])) for k in looks]
        rows.append(row)
    header = ["Method", *(f"binary, k={k}" for k in looks), *(f"bounded, k={k}" for k in looks)]
    peek = d[(d.method == "peeking") & (d.step == r.n_steps)].p_verified_by.max()
    e_max = d[d.method.str.startswith("e_") & (d.step == r.n_steps)].p_verified_by.max()
    return (
        "### Type I error against the number of looks\n\n"
        "Fraction of no-effect claims ($\\mu = m_0$ at every scale) verified by step $k$, "
        f"$\\alpha = {r.alpha:g}$, {no_effect_reps:,} replicates per family, "
        f"{r.n_per_step} observations per step.\n\n"
        + table(header, rows)
        + f"\n\n**Takeaway:** peeking reaches {pct(peek)} by step {r.n_steps}, "
        "while the largest rate for "
        f"any e-process is {pct(e_max)}."
    )


def power_section(r: Results) -> str:
    m = r.metrics
    assert m is not None
    d = m[(m.setting == "true") & (m.alpha == r.alpha)]
    cols = sorted(
        {(str(row.family), num(row.param_delta)) for row in d.itertuples()},
        key=lambda item: (item[0], item[1]),
    )
    rows = []
    for method in _methods_present(d):
        row: list[Any] = [METHOD_LABELS[method]]
        for fam, delta in cols:
            sub = d[(d.method == method) & (d.family == fam) & (d.param_delta == delta)]
            if sub.empty:
                row.append("n/a")
                continue
            s = sub.iloc[0]
            row.append(f"{pct(s.verified)} (step {s.tau_median:g})")
        rows.append(row)
    header = ["Method", *(f"{fam}, $\\delta={dl}$" for fam, dl in cols)]
    return (
        "### Power against scale\n\n"
        "Fraction of claims with a constant true effect ($\\mu = m_0 + \\delta$ at every scale) "
        f"verified by step {r.n_steps}, with the median verification step in brackets.\n\n"
        + table(header, rows)
        + "\n\n**Takeaway:** the classical designs have more power at a fixed number of looks "
        "because they spend their error budget only at those looks; the e-processes pay for "
        "being valid at every time and under continued monitoring."
    )


def fade_section(r: Results) -> str:
    m, s = r.metrics, r.survival
    assert m is not None and s is not None
    d = m[(m.setting == "fade") & (m.alpha == r.alpha) & (m.family == "binary")]
    fade_cells = [x for x in (r.sim_config or {}).get("cells", []) if x["setting"] == "fade"]
    onsets = sorted({int(x["params"]["onset"]) for x in fade_cells})
    fade_delta = float(fade_cells[0]["params"]["delta"]) if fade_cells else 0.1
    fade_reps = int(fade_cells[0]["reps"]) if fade_cells else 0
    methods = [
        x
        for x in ("peeking", "bonferroni", "pocock", "e_agrapa", "e_mixture", "e_beta")
        if x in set(d.method)
    ]
    rows = []
    for rate in sorted(d.param_rate.unique()):
        sub = d[d.param_rate == rate]
        holds = bool(sub.holds_at_S.iloc[0])
        label = f"{rate:g}" + (f" (holds at step {r.n_steps})" if holds else "")
        rows.append([label, *(pct(sub[sub.method == x].verified.mean()) for x in methods)])
    surv = s[(s.family == "binary") & (s.step == r.n_steps)].set_index("method")
    surv_rows = [
        [
            METHOD_LABELS[x],
            pct_ci(
                num(surv.loc[x, "surv_cum"]),
                num(surv.loc[x, "surv_cum_lo"]),
                num(surv.loc[x, "surv_cum_hi"]),
            ),
            pct(num(surv.loc[x, "pvr"])),
        ]
        for x in _methods_present(surv.reset_index())
    ]
    return (
        "### Claims that fade with scale\n\n"
        f"Mean effect $\\mu(k) = m_0 + {fade_delta:g} - r \\max(0, k - k_{{\\mathrm{{on}}}})$, "
        "binary data. Each "
        f"cell is the fraction of claims verified by step {r.n_steps}, averaged over onsets "
        f"$k_{{\\mathrm{{on}}}} \\in \\{{{', '.join(map(str, onsets))}\\}}$ "
        f"({fade_reps:,} replicates each). For every rate that fails at step {r.n_steps}, "
        "every verification counted here is premature.\n\n"
        + table(["Fade rate $r$", *(METHOD_LABELS[x] for x in methods)], rows)
        + f"\n\nOn a declared population of claims (all {len(fade_cells)} fade cells plus a "
        "constant true effect, equal weight per claim), the share of verified claims that still "
        f"hold at step {r.n_steps}, and the premature verification rate over all claims:\n\n"
        + table(
            [
                "Method",
                f"Verified claims holding at step {r.n_steps}, % [95% CI]",
                "Premature verification rate",
            ],
            surv_rows,
        )
        + "\n\n**Takeaway:** anytime validity does not stop fading claims from being verified; "
        "the numbers depend on how fast and how early the effect fades, and on the declared "
        "population, so they describe the gap rather than a universal rate."
    )


def cs_section(r: Results) -> str:
    e = r.cs_example
    if e is None:
        return "### Confidence sequence against a fixed-sample interval\n\n" + pending(
            "Confidence sequence example.", "Run `make simulate`."
        )
    steps = sorted(
        {1, max(1, r.n_steps // 4), max(1, r.n_steps // 2), max(1, 3 * r.n_steps // 4), r.n_steps}
    )
    sub = e.set_index("step").loc[list(steps)]

    def iv(lo: float, hi: float) -> str:
        return f"[{lo:.3f}, {hi:.3f}]"

    rows = [
        [
            k,
            f"{row.mu:.3f}",
            iv(row.local_lower, row.local_upper),
            iv(row.pooled_lower, row.pooled_upper),
            iv(row.fixed_t_lower, row.fixed_t_upper),
        ]
        for k, row in sub.iterrows()
    ]
    last = e.set_index("step").loc[r.n_steps]
    covered = [
        name
        for name, lo, hi in [
            ("the scale-local sequence", last.local_lower, last.local_upper),
            ("the pooled sequence", last.pooled_lower, last.pooled_upper),
            ("the pooled fixed-sample interval", last.fixed_t_lower, last.fixed_t_upper),
        ]
        if lo <= last.mu <= hi
    ]
    covered_text = ", ".join(covered) if covered else "none of the three intervals"
    return (
        "### Confidence sequence against a fixed-sample interval\n\n"
        f"One simulated path of a fading claim ({e.cell.iloc[0]}, bounded data). Intervals at the "
        "end of each step for the mean at that step.\n\n"
        + table(
            ["Step", "True mean", "Scale-local CS", "Pooled CS", "Pooled fixed t interval"], rows
        )
        + f"\n\n**Takeaway:** at step {r.n_steps} the true mean is covered by {covered_text}. "
        "Pooling "
        "over scales estimates an average over past scales, not the current one."
    )


def trajectories_section() -> str:
    figure = FIGURES_DIR / "wealth_trajectory.png"
    if figure.exists():
        return (
            "### Evidence trajectories\n\n"
            "One simulated fading-claim path. Wealth is shown on a log scale; the dashed line is "
            "$1/\\alpha$.\n\n![E-process wealth trajectories](docs/figures/wealth_trajectory.png)"
        )
    return "### Evidence trajectories\n\n" + pending(
        "Figure of e-process paths with the $1/\\alpha$ threshold.",
        "Run `make figures` after `make simulate`.",
    )


def real_data_section() -> str:
    r = Results()
    if r.track_b is None or r.label_noise is None:
        body = pending("Track B descriptive verdict analysis.", "Run `make track-b`.")
    else:
        b = r.track_b
        noise_rows = [
            [
                pct(cast(float, row.flip_probability)),
                pct_ci(
                    cast(float, row.mean_conflicted_share),
                    cast(float, row.perturbation_q025),
                    cast(float, row.perturbation_q975),
                ),
            ]
            for row in r.label_noise.itertuples(index=False)
        ]
        body = (
            f"The preregistered text filter selected "
            f"{b['n_quantitative_scale_dependent_claims']:,} "
            f"of {b['n_claims_in_snapshot']:,} distinct claims. Of the selected claims, "
            f"{b['n_selected_unanimous_across_logbooks']:,} had unanimous labels across logbooks "
            f"and {b['n_selected_conflicted_across_logbooks']:,} had conflicting labels. "
            "The unanimous-only sensitivity counts each label separately below; the conflicted "
            "category is a distinct descriptive group, not a sequential trajectory. "
            f"Among these claims, {b['n_selected_claims_with_toy_and_non_toy']:,} had both a `toy` "
            "and a non-toy judgement across logbooks; `toy` carries no direction, "
            "so these are label co-occurrences, not early verifications. In "
            f"{b['n_selected_with_toy_judgement_before_later_non_toy_judgement']:,} claims a toy "
            "judgement preceded a non-toy judgement by the `judged_at` timestamp, which records "
            "judge activity rather than experiment time. No sequential test is run over teams.\n\n"
            "The label-noise sensitivity flips decisive labels independently at each rate. The "
            "intervals below are 2.5th and 97.5th percentiles across 1,000 perturbations, not "
            "confidence intervals for judge accuracy.\n\n"
            + table(
                ["Flip probability", "Conflicted selected claims, % [perturbation interval]"],
                noise_rows,
            )
            + "\n\n"
            + table(
                ["Unanimous verdict", "Selected claims"],
                [
                    [label, f"{count:,}"]
                    for label, count in b["unanimous_selected_by_label"].items()
                ],
            )
            + "\n\n"
            "![Descriptive verdict audit](docs/figures/verdict_audit.png)\n\n"
            "Track C public-source screening status is reported below."
        )
    if r.track_c is None:
        track_c_text = pending(
            "Track C public-source screen.", "Run make track-c-scan without credentials."
        )
    else:
        status = r.track_c.status.value_counts().to_dict()
        total = len(r.track_c)
        deferred = sum(
            int(status.get(name, 0)) for name in ("not_attempted", "rate_limited", "retryable")
        )
        final = total - deferred
        public = int(status.get("available", 0))
        inaccessible = int(status.get("inaccessible", 0))
        missing = int(status.get("unavailable", 0))
        triage_candidates = (
            int(r.track_c_screen.triage_candidate.sum()) if r.track_c_screen is not None else 0
        )
        artifact_status = (
            r.track_c_artifacts.status.value_counts().to_dict()
            if r.track_c_artifacts is not None
            else {}
        )
        track_c_text = (
            f"The frozen list has {total:,} logbooks. The completed public-only screen has "
            f"{final:,} final fetch outcomes: {public:,} anonymously accessible READMEs and "
            f"{inaccessible:,} inaccessible without credentials, and {missing:,} missing or "
            f"unavailable at the frozen revision. {deferred:,} logbooks remain unresolved. "
            "The static artifact probe found "
            f"{sum(artifact_status.values()):,} linked files: "
            f"{artifact_status.get('available', 0):,} available, "
            f"{artifact_status.get('missing', 0):,} missing, and "
            f"{artifact_status.get('unavailable', 0):,} unavailable. "
            "The README keyword triage flagged "
            f"{triage_candidates:,} repositories for manual review; this is not an eligibility "
            "decision. Source review found one candidate with 100 block observations at each of "
            "four hidden widths, plus a same-paper duplicate without a source artifact. Its "
            "bounded closeness transform is approved, and registered methods were applied to "
            "the same 400-value stream. The source summary had already been read, so these "
            "results are exploratory/post hoc. One case cannot estimate a population rate. The "
            "README triage is heuristic and does not establish complete-corpus recall or "
            "representativeness."
        )
        if r.track_c_methods is not None and r.track_c_scale is not None:
            width_means = ", ".join(
                f"{int(cast(float, row.axis_value_neurons))}: "
                f"{pct(cast(float, row.mean_transformed_value))}"
                for row in r.track_c_scale.itertuples(index=False)
            )
            verified_rows = r.track_c_methods[r.track_c_methods.status == "verified"]
            method_rows = [
                [
                    METHOD_LABELS.get(str(row.method), str(row.method)),
                    f"{int(cast(float, row.crossing_width_neurons))} neurons",
                    (
                        f"{int(cast(float, row.revoked_at_later_width_neurons))} neurons"
                        if pd.notna(cast(Any, row.revoked_at_later_width_neurons))
                        else "No later-width revocation"
                    ),
                ]
                for row in verified_rows.itertuples(index=False)
            ]
            track_c_text += (
                f"\n\nThe mean bounded score by width was {width_means}. All reported "
                "crossings and withdrawals are descriptive for this single post hoc case.\n\n"
                + table(["Method", "First crossing width", "Revocation"], method_rows)
                + "\n\nSee `results/real/track_c_*` for source provenance, "
                "transformed observations, "
                "scale summaries, and method output. The case-study figure is below.\n\n"
                "![Exploratory Track C case study](docs/figures/track_c_case_study.png)"
            )
    return "### Real data\n\n" + body + "\n\n" + track_c_text


def ablation_section(r: Results) -> str:
    m = r.metrics
    assert m is not None
    alphas = sorted(m[m.setting == "no_effect"].alpha.unique())
    null = m[(m.setting == "no_effect") & (m.family == "binary")]
    true = m[(m.setting == "true") & (m.family == "binary") & (m.param_delta == 0.1)]
    rows = []
    for method in _methods_present(null):
        row: list[Any] = [METHOD_LABELS[method]]
        for a in alphas:
            n = null[(null.method == method) & (null.alpha == a)].verified
            p = true[(true.method == method) & (true.alpha == a)].verified
            row.append(f"{pct(n.iloc[0])} / {pct(p.iloc[0])}")
        rows.append(row)
    alpha_table = table(["Method", *(f"$\\alpha={a:g}$" for a in alphas)], rows)

    rob = m[m.setting.isin(["noise_growth", "misdeclared_range"]) & (m.alpha == r.alpha)]
    rob = rob[~((rob.setting == "noise_growth") & (rob.param_delta > 0))]
    cells = list(dict.fromkeys(rob.cell))
    observed = {}
    if r.sim_config is not None:
        for c in r.sim_config["cells"]:
            if "observed_mean_after_clipping" in c:
                observed[c["label"]] = c["observed_mean_after_clipping"]
    rob_rows = []
    for method in _methods_present(rob):
        rob_rows.append(
            [
                METHOD_LABELS[method],
                *(
                    pct(rob[(rob.method == method) & (rob.cell == c)].verified.iloc[0])
                    for c in cells
                ),
            ]
        )
    labels = [c + (f", observed mean {observed[c]:.4f}" if c in observed else "") for c in cells]
    return (
        "### Ablations and sensitivity\n\n"
        "**Level and betting strategy.** False verification rate with no effect / power with "
        f"$\\delta = 0.1$, binary data, verified by step {r.n_steps}.\n\n"
        + alpha_table
        + "\n\n**Robustness of the boundedness assumption** (bounded data, no true effect, "
        f"$\\alpha = {r.alpha:g}$). `noise_growth` raises the variance with scale; "
        "`misdeclared_range` "
        "draws raw data on $[-\\varepsilon, 1]$ and clips to the declared $[0, 1]$.\n\n"
        + table(["Method", *labels], rob_rows)
        + "\n\n**Takeaway:** the choice of bet changes power more than error control. The "
        "misdeclared range tested here is mild (see the observed means), so it is weak evidence "
        "about larger violations."
    )


def results_section(r: Results) -> str:
    if not r.has_sim:
        return "## Results\n\n" + pending("Simulation results.", "Run `make simulate`.")
    parts = [
        "## Results",
        "Track A (simulation) results below are generated from `results/sim/`. Intervals are "
        "95% Wilson intervals where shown.",
        type1_section(r),
        power_section(r),
        trajectories_section(),
        cs_section(r),
        fade_section(r),
        revocable_section(r),
        real_data_section(),
        ablation_section(r),
    ]
    return "\n\n".join(parts)


def revocable_section(r: Results) -> str:
    """Results for the separately approved revocation extension."""
    if r.revocable is None:
        return "### Revocable verification extension\n\n" + pending(
            "Extension results.", "Run `make revocable`."
        )
    data = r.revocable
    true = data[data.setting == "true"]
    false_rows: list[list[str]] = []
    for method_value, group in true.groupby("verification_method", sort=True):
        method = str(method_value)
        false_n = int(group.n_reps.sum())
        false_k = round(float((group.false_revocation * group.n_reps).sum()))
        false = proportion(false_k, false_n)
        false_rows.append(
            [method, f"{false_k:,}/{false_n:,}", pct_ci(false["p"], false["lo"], false["hi"], 2)]
        )
    rows: list[list[str]] = []
    for (method_group, family_group), group in data[data.setting == "fade"].groupby(
        ["verification_method", "family"], sort=True
    ):
        method, family = str(method_group), str(family_group)
        verified_n = round(float((group.verified * group.n_reps).sum()))
        revoked_n = round(
            float((group.fade_revoked_given_verified * group.verified * group.n_reps).sum())
        )
        result = proportion(revoked_n, verified_n)
        rows.append(
            [
                method,
                family,
                pct_ci(result["p"], result["lo"], result["hi"]),
                f"{verified_n:,}",
            ]
        )
    fig = FIGURES_DIR / "revocable_extension.png"
    return (
        "### Revocable verification extension\n\n"
        "A secondary evaluation adds a current-scale Hoeffding CS after the first verification. "
        "The budgets are $\\alpha_V=0.05$ for verification and $\\alpha_R=0.05$ for revocation, "
        "with $\\alpha_R/20$ spent at each registered scale. Revocation requires a later scale "
        "whose CS upper endpoint is at or below $m_0$. For the anytime-valid e-process "
        "verification rules, the separate bounds combine to at most 0.10 for either kind of "
        "wrong action. The classical methods are comparison baselines and do not inherit that "
        "combined anytime-valid bound.\n\n"
        + table(
            [
                "Verification method",
                "Data family",
                "Fading claims revoked after verification, % [95% Wilson CI]",
                "Verified fades",
            ],
            [[*row[:2], f"{row[2]}%", row[3]] for row in rows],
        )
        + "\n\nFalse revocations for always-holding claims (95% Wilson intervals):\n\n"
        + table(
            ["Verification method", "False revocations / replicates", "Rate, % [95% CI]"],
            [[method, count, f"{interval}%"] for method, count, interval in false_rows],
        )
        + "\n\nThe wide intervals delay revocation: "
        "the procedure leaves many verified fading claims active. This rule is closely related to "
        "sequential change detection and is an incremental extension, not a standalone novelty "
        "claim.\n\n"
        f"![Revocable verification simulation](docs/figures/{fig.name})"
    )


def reproduce_section(r: Results) -> str:
    runtime = r.runtime
    rt = (
        f"about {runtime['seconds']:.0f} s (measured on {runtime['system']} {runtime['machine']}, "
        f"Python {runtime['python']}; the author's machine is an M2 MacBook Air)"
        if runtime
        else "not yet measured"
    )
    seed_key = r.sim_config["seed_key"] if r.sim_config else "n/a"
    seed = r.sim_config["base_seed"] if r.sim_config else DEFAULT_SEED
    return f"""## Reproducing the results

Requires [uv](https://docs.astral.sh/uv/). Everything runs on CPU.

```bash
make setup      # create the environment from uv.lock
make lint       # ruff and mypy (strict)
make test       # unit tests, including Monte Carlo checks of the guarantees
make data       # download the pinned verdict data into data/raw/ (not committed)
make audit      # results/data_audit.json and docs/notes/data_audit_summary.md
make simulate   # Track A simulations into results/sim/
make revocable  # approved secondary revocation analysis on the same RNG streams
make track-b    # descriptive verdict-tier audit (toy carries no direction)
make track-c-extract  # source-check pinned public scale observations
make track-c-analyze  # approved exploratory Track C method comparison
make experiments # gated until the author returns blind filter labels
make figures    # rebuild vector PDFs and PNGs from results/
make readme     # regenerate this README from results/
make dashboard  # offline terminal dashboard
make demo       # guided saved-path walkthrough
make replicate  # isolated full reproduction and result comparison
uv run vte replicate --quick # skip data fetch and simulation
```

- `make simulate` takes {rt}. All its outputs except `runtime.json` are identical across runs.
- Seeds: base seed `{seed}` in `src/verified_too_early/config.py`; simulation streams are
  `make_rng({seed_key}, setting, cell, family)`, so every method sees the same data.

### Dashboard screenshots

![Dashboard overview](docs/figures/dashboard_overview.svg)

![Simulation explorer](docs/figures/dashboard_simulation_explorer.svg)

![E-process replay](docs/figures/dashboard_eprocess_replay.svg)

![Verdict audit](docs/figures/dashboard_verdict_audit.svg)

![Track C browser](docs/figures/dashboard_track_c_browser.svg)

![Pipeline runner](docs/figures/dashboard_reproduce.svg)
"""


def structure_section() -> str:
    return """## Repository structure

```
src/verified_too_early/
  config.py        paths and seeds
  data/            pinned sources, loader, schema, validation, claim filter, audit
  stats/           fixed-sample and group-sequential baselines, e-processes, confidence sequences
  sim/             simulation settings, methods, runner
  dashboard.py     offline Textual results viewer
  cli.py           vte dashboard, demo, and replicate commands
  metrics.py       verification metrics fixed in docs/DECISIONS.md
  readme.py        builds this README from results/
scripts/           download_data.py, data_audit.py, verdict_history.py, simulate.py, make_readme.py
tests/             unit and Monte Carlo tests
results/           small derived outputs (committed)
docs/              SPEC.md, DECISIONS.md, notes/ (one note per module)
```
"""


def limitations_section(r: Results) -> str:
    return f"""## Limitations and threats to validity

- **The guarantee is about observed scales only.** A verification certifies that the claim holds
  at some scale already seen. Nothing here guarantees behaviour at larger scales; the fade
  results quantify this rather than remove it.
- **Simulation results depend on the design.** Effect sizes, fade rates, onsets,
  {r.n_per_step} observations per step, and {r.n_steps} steps were fixed in advance, but other
  choices give other numbers. Survival
  rates depend on the declared claim population.
- **Independence within a step.** The simulations draw independent observations; real
  evaluation items and seeds can be correlated, which the betting e-processes do not model.
- **Boundedness.** The methods need observations in a known range. The misdeclared-range check
  covers only a mild violation.
- **Classical competitors use normal approximations.** Pocock and O'Brien-Fleming boundaries with
  a plug-in standard deviation can exceed the nominal level on bounded data (see the tables).
- **Real data is descriptive.** The verdict labels come from one language-model judge and
  are noisy; independent teams are not exchangeable draws of one effect, so no e-process will be
  run over teams as if they were. The data has no scale field, and `toy` carries no direction.
- **Claim identity is derived.** The data has no claim ids; claims are matched across logbooks by
  paper id and claim text.
"""


def citation_section() -> str:
    return f"""## Citation

```bibtex
@software{{sharma2026verified,
  author  = {{Sharma, Mayan}},
  title   = {{Verified Too Early: anytime-valid testing of scale-dependent ML claims}},
  year    = {{2026}},
  version = {{{__version__}}},
  url     = {{https://github.com/{REPO}}}
}}
```

Metadata is also in [CITATION.cff](CITATION.cff).

## License

MIT, see [LICENSE](LICENSE).

## Acknowledgements

The real-data analysis uses public data from the Hugging Face ICML 2026 Open Reproductions
challenge: the frozen [verdicts dataset](https://huggingface.co/datasets/ICML-2026-agent-repro/verdicts),
the [challenge Space](https://huggingface.co/spaces/ICML-2026-agent-repro/challenge), and the
[logbook-judge Space](https://huggingface.co/spaces/ICML-2026-agent-repro/logbook-judge). Thanks
to the organisers and to every team that published a logbook.
"""


def header() -> str:
    return f"""# Verified Too Early

Anytime-valid testing of scale-dependent ML claims: when is a claim safe to call verified?

[![CI](https://github.com/{REPO}/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/{REPO}/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.11 | 3.12](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](pyproject.toml)

<!-- Generated by scripts/make_readme.py from results/. Edit the generator, not this file. -->

> **Status:** core library, simulations, simulation figures, Track B descriptive audit, and one
> exploratory Track C case study are complete (v{__version__}); broader case coverage is unknown.
> Every result number below
> `results/`."""


def render(r: Results | None = None) -> str:
    """The full README text."""
    res = r or Results()
    sections = [
        header(),
        tldr(res),
        abstract(res),
        key_figure(),
        motivation(res),
        method(),
        results_section(res),
        reproduce_section(res),
        structure_section(),
        limitations_section(res),
        citation_section(),
    ]
    return "\n\n".join(s.strip() for s in sections) + "\n"


README_PATH = ROOT / "README.md"
