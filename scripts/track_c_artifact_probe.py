"""Fetch static, README-linked evidence files from keyword-triage candidates."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

import pandas as pd

from verified_too_early.config import DATA_DIR, REAL_RESULTS_DIR

MANIFEST = REAL_RESULTS_DIR / "track_c_logbook_manifest.csv"
SCREEN = REAL_RESULTS_DIR / "track_c_readme_screen.csv"
CACHE = DATA_DIR / "cache" / "track_c_artifacts"
OUT = REAL_RESULTS_DIR / "track_c_artifact_probe.csv"
STATIC_SUFFIXES = {
    ".csv",
    ".json",
    ".parquet",
    ".xlsx",
    ".xls",
    ".pdf",
    ".png",
    ".txt",
    ".log",
    ".md",
}


def probe() -> pd.DataFrame:
    manifest_frame = pd.read_csv(MANIFEST)
    revisions = {
        str(row.logbook_id): str(row.revision) for row in manifest_frame.itertuples(index=False)
    }
    screen = pd.read_csv(SCREEN)
    candidates = screen[screen.triage_candidate]
    rows: list[dict[str, object]] = []
    paused = False
    for item in candidates.itertuples(index=False):
        repo_id = str(item.logbook_id)
        revision = revisions[repo_id]
        for relative in str(item.artifact_links).split(","):
            suffix = Path(relative.split("#", 1)[0]).suffix.lower()
            if not relative or suffix not in STATIC_SUFFIXES:
                continue
            key = hashlib.sha256(f"{repo_id}@{revision}@{relative}".encode()).hexdigest()
            cached = CACHE / f"{key}{Path(relative).suffix.lower()}"
            row: dict[str, object] = {
                "logbook_id": repo_id,
                "revision": revision,
                "artifact_path": relative,
                "status": "unavailable",
                "sha256": "",
                "n_bytes": 0,
                "reason": "",
            }
            if cached.exists():
                payload = cached.read_bytes()
                row.update(status="available", reason="read from static artifact cache")
            elif paused:
                row.update(status="not_attempted", reason="probe paused after HTTP 429")
                rows.append(row)
                continue
            else:
                url = (
                    "https://huggingface.co/spaces/"
                    f"{quote(repo_id, safe='/')}/resolve/"
                    f"{quote(revision, safe='')}/{quote(relative, safe='/')}"
                )
                try:
                    request = Request(
                        url, headers={"User-Agent": "verified-too-early-public-screen/0.1"}
                    )
                    with urlopen(request, timeout=20) as response:
                        payload = response.read()
                    cached.parent.mkdir(parents=True, exist_ok=True)
                    cached.write_bytes(payload)
                    row.update(status="available", reason="fetched anonymously as static data")
                except HTTPError as exc:
                    row["reason"] = f"Hub returned HTTP {exc.code}"
                    if exc.code in (401, 403):
                        row["status"] = "inaccessible"
                    elif exc.code == 404:
                        row["status"] = "missing"
                    elif exc.code == 429:
                        row["status"] = "rate_limited"
                        paused = True
                except URLError as exc:
                    row["reason"] = f"network error: {type(exc.reason).__name__}"
                except TimeoutError:
                    row["reason"] = "network timeout"
            if row["status"] == "available":
                row.update(sha256=hashlib.sha256(payload).hexdigest(), n_bytes=len(payload))
            rows.append(row)
    result = pd.DataFrame(rows)
    result.to_csv(OUT, index=False)
    print(
        f"probed {len(result):,} static artifact links; "
        f"status counts: {result.status.value_counts().to_dict()}"
    )
    return result


if __name__ == "__main__":
    probe()
    sys.exit(0)
