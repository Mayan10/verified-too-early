"""Create a provenance-preserving schema inventory of cached static artifacts."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, cast

import pandas as pd

from verified_too_early.config import DATA_DIR, REAL_RESULTS_DIR

PROBE = REAL_RESULTS_DIR / "track_c_artifact_probe.csv"
CACHE = DATA_DIR / "cache" / "track_c_artifacts"
OUT = REAL_RESULTS_DIR / "track_c_artifact_inventory.csv"
AXIS_TERMS = re.compile(
    r"\b(scale|scaling|context|tokens?|epochs?|steps?|layers?|ranks?|budget|"
    r"samples?|checkpoints?|model size|dataset size|compute)\b",
    re.IGNORECASE,
)
NUMBERS = re.compile(r"(?<![A-Za-z])\d+(?:[.,]\d+)?")


def _numeric_paths(value: Any, prefix: str = "") -> list[str]:
    paths: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            paths.extend(_numeric_paths(child, f"{prefix}.{key}" if prefix else str(key)))
    elif isinstance(value, list):
        for index, child in enumerate(value[:5000]):
            paths.extend(_numeric_paths(child, f"{prefix}[{index}]"))
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        paths.append(prefix)
    return paths


def _numeric_summary(value: Any, prefix: str = "") -> list[str]:
    summaries: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            summaries.extend(_numeric_summary(child, f"{prefix}.{key}" if prefix else str(key)))
    elif isinstance(value, list):
        numeric = [
            float(child)
            for child in value
            if isinstance(child, (int, float)) and not isinstance(child, bool)
        ]
        if len(numeric) == len(value) and numeric:
            summaries.append(
                f"{prefix}:n={len(numeric)},nunique={len(set(numeric))},"
                f"min={min(numeric):g},max={max(numeric):g}"
            )
        elif value and all(isinstance(child, dict) for child in value):
            keys = sorted({str(key) for child in value for key in child})
            for key in keys:
                children = [child[key] for child in value if key in child]
                summaries.extend(_numeric_summary(children, f"{prefix}.{key}" if prefix else key))
        else:
            for child in value[:3]:
                summaries.extend(_numeric_summary(child, f"{prefix}[]"))
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        summaries.append(f"{prefix}={value}")
    return summaries


def inventory() -> pd.DataFrame:
    probe = pd.read_csv(PROBE)
    rows: list[dict[str, object]] = []
    for item in probe[probe.status == "available"].itertuples(index=False):
        artifact_path = cast(str, item.artifact_path)
        cache_key = hashlib.sha256(
            f"{item.logbook_id}@{item.revision}@{artifact_path}".encode()
        ).hexdigest()
        path = CACHE / f"{cache_key}{Path(artifact_path).suffix.lower()}"
        payload = path.read_bytes()
        actual_hash = hashlib.sha256(payload).hexdigest()
        if actual_hash != item.sha256:
            raise ValueError(f"artifact hash mismatch for {item.logbook_id}/{item.artifact_path}")
        row: dict[str, object] = {
            "logbook_id": item.logbook_id,
            "revision": item.revision,
            "artifact_path": item.artifact_path,
            "sha256": actual_hash,
            "n_bytes": len(payload),
            "format": path.suffix.lower(),
            "n_rows": "",
            "columns": "",
            "numeric_field_summary": "",
            "json_numeric_summary": "",
            "json_numeric_paths": "",
            "markdown_numeric_table_rows": "",
            "markdown_axis_table_rows": "",
            "markdown_excerpts": "",
        }
        if path.suffix.lower() == ".csv":
            frame = pd.read_csv(path)
            row["n_rows"] = len(frame)
            row["columns"] = ",".join(map(str, frame.columns))
            summaries = []
            for column in frame.select_dtypes(include="number").columns:
                values = frame[column].dropna()
                if len(values):
                    summaries.append(
                        f"{column}:nunique={values.nunique()},min={values.min():g},max={values.max():g}"
                    )
            row["numeric_field_summary"] = ";".join(summaries)
        elif path.suffix.lower() == ".json":
            value = json.loads(payload)
            row["json_numeric_paths"] = ",".join(sorted(set(_numeric_paths(value))))
            row["json_numeric_summary"] = ";".join(_numeric_summary(value))
            if isinstance(value, dict):
                row["columns"] = ",".join(map(str, value.keys()))
            elif isinstance(value, list):
                row["n_rows"] = len(value)
        elif path.suffix.lower() == ".md":
            lines = payload.decode("utf-8", errors="replace").splitlines()
            table_rows = [
                line.strip() for line in lines if "|" in line and len(NUMBERS.findall(line)) >= 2
            ]
            axis_rows = [line for line in table_rows if AXIS_TERMS.search(line)]
            row["n_rows"] = len(lines)
            row["markdown_numeric_table_rows"] = len(table_rows)
            row["markdown_axis_table_rows"] = len(axis_rows)
            row["markdown_excerpts"] = " || ".join(line[:240] for line in axis_rows[:5])
        rows.append(row)
    frame = pd.DataFrame(rows).sort_values(["logbook_id", "artifact_path"])
    frame.to_csv(OUT, index=False)
    print(f"inventoried {len(frame):,} static source artifacts; wrote {OUT}")
    print(f"Formats: {frame.format.value_counts().to_dict()}")
    markdown = frame[frame.format == ".md"]
    markdown.to_csv(REAL_RESULTS_DIR / "track_c_markdown_review.csv", index=False)
    markdown_candidates = markdown[markdown.markdown_axis_table_rows.fillna(0).astype(int) >= 3]
    print(
        f"Markdown artifacts: {len(markdown):,}; "
        f"{len(markdown_candidates):,} "
        "have three or more numeric rows with explicit scale-language matches"
    )
    if not markdown_candidates.empty:
        print(
            markdown_candidates[["logbook_id", "artifact_path", "markdown_excerpts"]].to_string(
                index=False, max_colwidth=240
            )
        )
    tabular = frame[frame.format.isin([".csv", ".json"])]
    if not tabular.empty:
        print(
            tabular[["logbook_id", "artifact_path", "format", "n_rows", "columns"]].to_string(
                index=False, max_colwidth=100
            )
        )
    return frame


if __name__ == "__main__":
    inventory()
    sys.exit(0)
