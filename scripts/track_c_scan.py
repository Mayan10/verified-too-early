"""Enumerate pinned public logbook READMEs as inert text, with resumable checkpoints."""

from __future__ import annotations

import argparse
import hashlib
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

import pandas as pd

from verified_too_early.config import DATA_DIR, REAL_RESULTS_DIR
from verified_too_early.data.load import load_raw_verdicts

CACHE = DATA_DIR / "cache" / "track_c_readmes" / "pinned-readmes"
OUT = REAL_RESULTS_DIR / "track_c_logbook_manifest.csv"


def _logbooks(limit: int | None = None) -> list[dict[str, str]]:
    raw = load_raw_verdicts()
    rows = [
        {"logbook_id": str(space_id), "revision": str(record.get("sha") or "")}
        for space_id, record in sorted(raw.items())
    ]
    return rows[:limit] if limit is not None else rows


def _fetch(row: dict[str, str]) -> dict[str, Any]:
    """Fetch a single immutable README without a token or executing repository code."""
    repo_id, revision = row["logbook_id"], row["revision"]
    result: dict[str, Any] = {
        **row,
        "status": "unavailable",
        "readme_sha256": "",
        "n_bytes": 0,
        "reason": "",
    }
    if not revision:
        result["reason"] = "frozen verdict has no logbook revision"
        return result

    cache_key = hashlib.sha256(f"{repo_id}@{revision}".encode()).hexdigest()
    cache_path = CACHE / f"{cache_key}.md"
    hf_snapshot = (
        CACHE.parent
        / f"spaces--{repo_id.replace('/', '--')}"
        / "snapshots"
        / revision
        / "README.md"
    )
    if not cache_path.exists() and hf_snapshot.is_file():
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_bytes(hf_snapshot.read_bytes())
    if cache_path.exists():
        payload = cache_path.read_bytes()
        result.update(status="available", reason="pinned README read from local cache")
    else:
        url = (
            "https://huggingface.co/spaces/"
            f"{quote(repo_id, safe='/')}/resolve/{quote(revision, safe='')}/README.md"
        )
        try:
            request = Request(url, headers={"User-Agent": "verified-too-early-public-screen/0.1"})
            with urlopen(request, timeout=10) as response:
                payload = response.read()
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_bytes(payload)
            result.update(status="available", reason="pinned README fetched without credentials")
        except HTTPError as exc:
            if exc.code in (401, 403):
                result.update(status="inaccessible", reason=f"HTTP {exc.code} without credentials")
            elif exc.code == 404:
                result["reason"] = "README.md absent or frozen revision unavailable (HTTP 404)"
            elif exc.code == 429:
                result.update(status="rate_limited", reason="Hub returned HTTP 429")
            else:
                result["reason"] = f"Hub returned HTTP {exc.code}"
            return result
        except URLError as exc:
            result.update(
                status="retryable",
                reason=f"transient network error: {type(exc.reason).__name__}",
            )
            return result
        except TimeoutError:
            result.update(status="retryable", reason="transient network timeout")
            return result
        except OSError as exc:
            result.update(status="retryable", reason=f"transient I/O error: {type(exc).__name__}")
            return result

    result.update(
        readme_sha256=hashlib.sha256(payload).hexdigest(),
        n_bytes=len(payload),
    )
    return result


def scan(
    limit: int | None = None, workers: int = 1, retry_rate_limited: bool = False
) -> pd.DataFrame:
    if workers != 1:
        raise ValueError("anonymous public scan is throttled to one request at a time")
    rows = _logbooks(limit)
    old: dict[str, dict[str, Any]] = {}
    if limit is None and OUT.exists():
        for item in pd.read_csv(OUT).to_dict(orient="records"):
            old[str(item["logbook_id"])] = {str(key): value for key, value in item.items()}
    results: dict[str, dict[str, Any]] = {}
    pending: list[dict[str, str]] = []
    retry = {"not_attempted", "retryable"} | ({"rate_limited"} if retry_rate_limited else set())
    confirmed_inaccessible = {row["logbook_id"] for row in rows[:3]} if limit is None else set()
    for row in rows:
        if row["logbook_id"] in confirmed_inaccessible:
            results[row["logbook_id"]] = {
                **row,
                "status": "inaccessible",
                "readme_sha256": "",
                "n_bytes": 0,
                "reason": "previous anonymous Hub API probe returned HTTP 401",
            }
            continue
        cached = old.get(row["logbook_id"])
        if (
            cached
            and cached.get("revision") == row["revision"]
            and cached.get("status") == "rate_limited"
            and not retry_rate_limited
        ):
            results[row["logbook_id"]] = {**row, **cached}
        elif (
            cached
            and cached.get("revision") == row["revision"]
            and cached.get("status") not in retry
        ):
            results[row["logbook_id"]] = {**row, **cached}
        else:
            pending.append(row)
    print(f"screening {len(pending):,} unscanned or retryable logbooks", flush=True)
    for index, row in enumerate(pending, start=1):
        result = _fetch(row)
        results[result["logbook_id"]] = result
        if result["status"] == "rate_limited":
            for remaining in pending[index:]:
                results[remaining["logbook_id"]] = {
                    **remaining,
                    "status": "not_attempted",
                    "readme_sha256": "",
                    "n_bytes": 0,
                    "reason": "scan paused after HTTP 429; retry later",
                }
            break
        if index % 250 == 0:
            print(f"screened {index:,}/{len(pending):,} pending logbooks", flush=True)
    return pd.DataFrame(results.values()).sort_values("logbook_id")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="technical smoke check only; never a case sample")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument(
        "--retry-rate-limited",
        action="store_true",
        help="retry the previously rate-limited logbook before continuing",
    )
    parser.add_argument(
        "--write", action="store_true", help="write a resumable manifest checkpoint"
    )
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.limit is not None and args.write:
        parser.error("--write cannot be combined with --limit")
    manifest = scan(args.limit, args.workers, args.retry_rate_limited)
    counts = manifest.status.value_counts().to_dict()
    print(f"screened {len(manifest):,} frozen logbooks; status counts: {counts}")
    if args.limit is not None:
        print(manifest[["logbook_id", "reason"]].to_string(index=False))
    if args.write:
        REAL_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        manifest.to_csv(OUT, index=False)
        print(f"wrote checkpoint {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
