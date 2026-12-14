"""Offline Textual dashboard over saved result files."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import ClassVar, cast

import numpy as np
import pandas as pd
from textual import work
from textual.app import App, ComposeResult
from textual.binding import BindingType
from textual.containers import Horizontal
from textual.widgets import (
    Button,
    DataTable,
    Footer,
    Header,
    RichLog,
    Select,
    Static,
    TabbedContent,
    TabPane,
)

from verified_too_early.config import ROOT


class Dashboard(App[None]):
    """Browse the project's committed simulation and audit outputs without network access."""

    TITLE = "Verified Too Early"
    SUB_TITLE = "Results dashboard · offline"
    BINDINGS: ClassVar[list[BindingType]] = [("q", "quit", "Quit")]
    CSS = """
    Screen { layout: vertical; }
    TabbedContent { height: 1fr; }
    TabPane { padding: 1 2; }
    #overview, #replay-copy, #audit-copy, #track-c-copy { height: auto; padding: 1; }
    #filters { height: 3; }
    #filters Select { width: 1fr; margin-right: 1; }
    DataTable { height: 1fr; }
    #replay-controls, #run-controls { height: 3; }
    #run-controls Select { width: 30; }
    #run-log { height: 1fr; border: round $primary; }
    """

    STEPS = (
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
    )

    def __init__(self, results_root: Path | None = None) -> None:
        super().__init__()
        self.root = (results_root or ROOT / "results").resolve()
        self.sim = self.root / "sim"
        self.metrics = self._read_csv(self.sim / "metrics.csv")
        self.curves = self._read_csv(self.sim / "curves.csv")
        self.trajectories = self._read_csv(self.sim / "trajectories.csv")
        self.replay_step = 1
        self.replay = self._replay_path()

    @staticmethod
    def _read_csv(path: Path) -> pd.DataFrame:
        return pd.read_csv(path) if path.exists() else pd.DataFrame()

    def compose(self) -> ComposeResult:
        yield Header()
        with TabbedContent(initial="overview-tab"):
            with TabPane("Overview", id="overview-tab"):
                yield Static(self._overview(), id="overview")
            with TabPane("Simulation explorer", id="explorer-tab"):
                with Horizontal(id="filters"):
                    yield Select([], prompt="Setting", id="setting-select")
                    yield Select([], prompt="Method", id="method-select")
                    yield Select([], prompt="Family", id="family-select")
                    yield Select([], prompt="Alpha", id="alpha-select")
                yield DataTable(id="explorer-table", zebra_stripes=True)
            with TabPane("E-process replay", id="replay-tab"):
                yield Static(
                    "A saved fading-claim path. Advance by scale to follow the wealth.",
                    id="replay-copy",
                )
                with Horizontal(id="replay-controls"):
                    yield Button("Advance one scale", id="advance-replay", variant="primary")
                    yield Static("", id="replay-status")
                yield Static("", id="replay-frame")
            with TabPane("Verdict audit", id="audit-tab"):
                yield Static(self._audit_text(), id="audit-copy")
            with TabPane("Track C cases", id="track-c-tab"):
                yield Static(self._track_c_text(), id="track-c-copy")
                yield DataTable(id="track-c-table", zebra_stripes=True)
            with TabPane("Reproduce", id="reproduce-tab"):
                yield Static("Run one pipeline step. Output streams into the log below.")
                with Horizontal(id="run-controls"):
                    yield Select(
                        [(step, step) for step in self.STEPS], value="lint", id="step-select"
                    )
                    yield Button("Run selected step", id="run-step", variant="primary")
                yield RichLog(id="run-log", highlight=True, markup=False, wrap=True)
        yield Footer()

    def on_mount(self) -> None:
        self._setup_explorer()
        self._setup_track_c()
        self._show_replay()

    def _overview(self) -> str:
        config_path = self.sim / "config.json"
        if not config_path.exists() or self.metrics.empty:
            return "Saved simulation results are missing. Run `make simulate` to build them."
        config = json.loads(config_path.read_text())
        no_effect = self.metrics[
            (self.metrics.setting == "no_effect") & (self.metrics.alpha == config["primary_alpha"])
        ]
        peek = no_effect[no_effect.method == "peeking"].verified.max()
        eproc = no_effect[no_effect.method.str.startswith("e_")].verified.max()
        real_path = self.root / "real" / "track_b_summary.json"
        real_note = (
            "Track B audit is available." if real_path.exists() else "Track B audit is pending."
        )
        return (
            "# What the simulation shows\n\n"
            f"{config['n_steps']} scales · {config['n_per_step']} observations per scale · "
            f"alpha={config['primary_alpha']:.2f}\n\n"
            f"Worst no-effect verification rate: peeking {100 * peek:.1f}%; "
            f"e-processes at most {100 * eproc:.1f}%.\n\n"
            "An e-process crossing certifies support at at least one observed scale. It does not "
            "promise the claim holds at later scales.\n\n"
            f"{real_note}\n\n"
            "Use the tabs to inspect simulation cells, follow a saved wealth path, view Track B "
            "label co-occurrences, or run a pipeline step. "
            "This dashboard reads local result files only."
        )

    def _setup_explorer(self) -> None:
        table = self.query_one("#explorer-table", DataTable)
        table.add_columns(
            "Setting", "Method", "Family", "Alpha", "Verified", "Premature", "Median step"
        )
        if self.metrics.empty:
            return
        for column, ident in [
            ("setting", "#setting-select"),
            ("method", "#method-select"),
            ("family", "#family-select"),
            ("alpha", "#alpha-select"),
        ]:
            values = sorted(self.metrics[column].dropna().unique().tolist())
            opts = [(str(v), str(v)) for v in values]
            select = self.query_one(ident, Select)
            select.set_options(opts)
            if opts:
                select.value = opts[0][1]
        self._update_explorer()

    def _update_explorer(self) -> None:
        if self.metrics.empty:
            return
        selected = self.metrics.copy()
        filters = [
            ("setting", "#setting-select"),
            ("method", "#method-select"),
            ("family", "#family-select"),
            ("alpha", "#alpha-select"),
        ]
        for column, ident in filters:
            value = self.query_one(ident, Select).value
            if value is not Select.BLANK:
                selected = selected[selected[column].astype(str) == str(value)]
        table = self.query_one("#explorer-table", DataTable)
        table.clear()
        for row in selected.to_dict("records"):
            table.add_row(
                str(row["cell"]),
                str(row["method"]),
                str(row["family"]),
                f"{cast(float, row['alpha']):g}",
                f"{cast(float, row['verified']):.3f}",
                f"{cast(float, row['pvr_S']):.3f}",
                (
                    f"{cast(float, row['tau_median']):.1f}"
                    if pd.notna(cast(float, row["tau_median"]))
                    else "—"
                ),
            )

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id in {"setting-select", "method-select", "family-select", "alpha-select"}:
            self._update_explorer()

    def _replay_path(self) -> pd.DataFrame:
        if self.trajectories.empty:
            return pd.DataFrame()
        frame = self.trajectories[
            self.trajectories.cell.str.contains("rate=0.02,onset=5", regex=False)
            & (self.trajectories.method == "e_agrapa")
            & (self.trajectories.replicate == 0)
        ].sort_values("t")
        rows = []
        log_threshold = float(np.log(1 / 0.05))
        for step, chunk in frame.groupby("step", sort=True):
            crossed = chunk[chunk.log_wealth >= log_threshold]
            rows.append(
                {
                    "step": int(cast(float, step)),
                    "mu": float(chunk.mu.iloc[0]),
                    "log_wealth": float(chunk.log_wealth.iloc[-1]),
                    "crossed": not crossed.empty,
                    "crossing_observation": int(crossed.t.iloc[0]) if not crossed.empty else None,
                }
            )
        return pd.DataFrame(rows)

    def _show_replay(self) -> None:
        if self.replay.empty:
            self.query_one("#replay-status", Static).update(
                "No saved trajectory. Run `make simulate`."
            )
            return
        match = self.replay[self.replay.step == self.replay_step]
        if match.empty:
            self.replay_step = 1
            match = self.replay[self.replay.step == self.replay_step]
        row = match.iloc[0]
        mean = cast(float, row["mu"])
        wealth = float(np.exp(cast(float, row["log_wealth"])))
        status = []
        if bool(row["crossed"]):
            status.append(
                f"VERIFIED at observation {int(cast(float, row['crossing_observation']))}."
            )
        if mean <= 0.5:
            status.append("The simulated claim fails at this scale.")
        self.query_one("#replay-status", Static).update(
            f"Scale {int(cast(float, row['step']))} · true mean {mean:.3f} · "
            f"wealth {wealth:.3g} · "
            + (" ".join(status) if status else "No verification crossing yet.")
        )
        replay_table = self.replay.head(self.replay_step).copy()
        replay_table["wealth_at_end"] = np.exp(replay_table.pop("log_wealth"))
        replay_table = replay_table[["step", "mu", "wealth_at_end", "crossed"]]
        self.query_one("#replay-frame", Static).update(replay_table.to_string(index=False))

    def _audit_text(self) -> str:
        path = self.root / "real" / "track_b_summary.json"
        if not path.exists():
            return "Track B verdict-tier analysis is not available yet. Run `make track-b`."
        audit = json.loads(path.read_text())
        return (
            "# Descriptive verdict audit\n\n"
            f"Selected claims: {audit['n_quantitative_scale_dependent_claims']:,}\n\n"
            "Toy and non-toy co-occurrence: "
            f"{audit['n_selected_claims_with_toy_and_non_toy']:,}\n\n"
            "Verified and falsified co-occurrence: "
            f"{audit['n_selected_with_verified_and_falsified']:,}\n\n"
            f"Toy judgement before a later non-toy judgement: "
            f"{audit['n_selected_with_toy_judgement_before_later_non_toy_judgement']:,}.\n\n"
            "`toy` carries no direction. `judged_at` is when the final revision was judged, not "
            "experiment time; these are not sequential observations."
        )

    def _track_c_text(self) -> str:
        manifest_path = self.root / "real" / "track_c_logbook_manifest.csv"
        if not manifest_path.exists():
            return "Track C public-only logbook screen has not run yet. Use make track-c-scan."
        manifest = pd.read_csv(manifest_path)
        counts = manifest.status.value_counts().to_dict()
        screen_path = self.root / "real" / "track_c_readme_screen.csv"
        candidates = 0
        if screen_path.exists():
            candidates = int(pd.read_csv(screen_path).triage_candidate.sum())
        review_path = self.root / "real" / "track_c_case_review.csv"
        source_eligible = 0
        if review_path.exists():
            review = pd.read_csv(review_path)
            source_eligible = int(review.status.str.startswith("source_eligible").sum())
        method_path = self.root / "real" / "track_c_method_results.csv"
        method_summary = "No method comparison is available yet."
        if method_path.exists():
            methods = pd.read_csv(method_path)
            verified = int((methods.status == "verified").sum())
            revoked = int(methods.revoked_at_later_width_neurons.notna().sum())
            method_summary = (
                f"{verified} registered procedures crossed; {revoked} were later revoked "
                "in this one post hoc case."
            )
        unresolved = sum(
            int(counts.get(name, 0)) for name in ("not_attempted", "rate_limited", "retryable")
        )
        return (
            "# Track C public-only screen\n\n"
            f"Frozen logbooks: {len(manifest):,} · anonymously readable: "
            f"{int(counts.get('available', 0)):,} · inaccessible: "
            f"{int(counts.get('inaccessible', 0)):,} · missing/unavailable: "
            f"{int(counts.get('unavailable', 0)):,} · unresolved after rate limits: "
            f"{unresolved:,}.\n\n"
            f"README keyword triage flagged {candidates} potential artifact repositories. "
            f"Source review found {source_eligible} candidate with raw per-scale observations. "
            f"{method_summary} The keyword triage is heuristic and its recall is unknown."
        )

    def _setup_track_c(self) -> None:
        path = self.root / "real" / "track_c_readme_screen.csv"
        if not path.exists():
            return
        frame = pd.read_csv(path)
        table = self.query_one("#track-c-table", DataTable)
        for column in (
            "logbook_id",
            "revision",
            "axis_terms",
            "n_artifact_links",
            "triage_candidate",
            "triage_reason",
        ):
            if column in frame:
                table.add_column(column.replace("_", " ").title())
        for row in frame[frame.triage_candidate].itertuples(index=False, name=None):
            table.add_row(*(str(value) for value in row[: len(table.columns)]))

    @work(thread=True, exclusive=True)
    def _run_step(self, step: str) -> None:
        log = self.query_one("#run-log", RichLog)
        self.app.call_from_thread(log.write, f"$ make {step}")
        proc = subprocess.Popen(
            ["make", step], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            self.app.call_from_thread(log.write, line.rstrip())
        code = proc.wait()
        self.app.call_from_thread(log.write, f"Finished with exit code {code}.")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "advance-replay":
            self.replay_step += 1
            self._show_replay()
        elif event.button.id == "run-step":
            value = self.query_one("#step-select", Select).value
            if value is not Select.BLANK:
                self._run_step(str(value))
