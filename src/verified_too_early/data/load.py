"""Load the raw verdict files into tidy pandas tables."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pandas as pd

from verified_too_early.data import sources
from verified_too_early.data.schema import CLAIM_COLUMNS, LOGBOOK_COLUMNS, QUALITIES, VERDICTS

ClaimLists = dict[str, list[str]]

_WHITESPACE = re.compile(r"\s+")


def normalise_claim_text(text: str) -> str:
    """Collapse runs of whitespace and strip, so trivial edits do not change the id."""
    return _WHITESPACE.sub(" ", text).strip()


def make_claim_id(orid: str, text: str) -> str:
    """Stable claim id from the paper id and the normalised claim text.

    The source data has no claim ids. The judge scores every logbook of a paper against the
    same per-paper claim list, so (paper, claim text) identifies a claim across logbooks.
    """
    digest = hashlib.sha256(normalise_claim_text(text).encode("utf-8")).hexdigest()
    return f"{orid}:{digest[:12]}"


def read_json(path: Path) -> Any:
    """Read a JSON file as UTF-8."""
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def load_raw_verdicts(path: Path | None = None) -> dict[str, dict[str, Any]]:
    """Return the raw verdict mapping ``space_id -> logbook record``."""
    data = read_json(path or sources.VERDICTS.local_path)
    if not isinstance(data, dict):
        raise ValueError("verdict file must contain a JSON object keyed by Space id")
    return data


def load_claim_lists(
    legacy_path: Path | None = None, anchored_path: Path | None = None
) -> ClaimLists:
    """Return the active per-paper claim texts, with anchored lists taking precedence.

    This mirrors how the logbook-judge Space builds the list it judges against.
    """
    legacy = read_json(legacy_path or sources.CLAIMS_LEGACY.local_path)
    anchored = read_json(anchored_path or sources.CLAIMS_ANCHORED.local_path)
    merged: dict[str, list[dict[str, Any]]] = {**legacy, **anchored}
    return {orid: [str(c.get("text", "")) for c in claims] for orid, claims in merged.items()}


def load_paper_index(path: Path | None = None) -> pd.DataFrame:
    """Return paper metadata, one row per paper, indexed by OpenReview id."""
    data = read_json(path or sources.PAPER_INDEX.local_path)
    papers = data["papers"] if isinstance(data, dict) else data
    frame = pd.DataFrame(papers)
    frame["orid"] = frame["orid"].astype(str)
    return frame.set_index("orid", drop=False)


def build_tables(
    raw: Mapping[str, Mapping[str, Any]], claim_lists: ClaimLists
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Flatten raw verdicts into the (claims, logbooks) tables described in ``schema``."""
    claim_rows: list[dict[str, Any]] = []
    logbook_rows: list[dict[str, Any]] = []
    for key, record in raw.items():
        logbook_id = str(record.get("space_id", key))
        orid = str(record.get("orid", ""))
        claims = record.get("claims") or []
        active = claim_lists.get(orid, [])
        base = {
            "logbook_id": logbook_id,
            "owner": logbook_id.split("/", 1)[0],
            "orid": orid,
            "paper_title": record.get("paper_title", ""),
            "logbook_sha": record.get("sha", ""),
            "judged_at": record.get("judged_at"),
            "judge_model": record.get("model", ""),
            "quality": record.get("quality", ""),
        }
        logbook_rows.append({**base, "n_claims": len(claims), "overall": record.get("overall", "")})
        for i, claim in enumerate(claims):
            text = str(claim.get("claim", ""))
            claim_rows.append(
                {
                    **base,
                    "claim_index": i,
                    "claim_text": text,
                    "claim_id": make_claim_id(orid, text),
                    "in_final_claim_list": i < len(active) and active[i] == text,
                    "verdict": claim.get("verdict", ""),
                    "evidence": claim.get("evidence", ""),
                }
            )
    claims_df = pd.DataFrame(claim_rows, columns=list(CLAIM_COLUMNS))
    logbooks_df = pd.DataFrame(logbook_rows, columns=list(LOGBOOK_COLUMNS))
    for frame in (claims_df, logbooks_df):
        frame["judged_at"] = pd.to_datetime(frame["judged_at"], utc=True, errors="coerce")
        frame["quality"] = pd.Categorical(frame["quality"], categories=list(QUALITIES))
    claims_df["verdict"] = pd.Categorical(claims_df["verdict"], categories=list(VERDICTS))
    claims_df["claim_index"] = claims_df["claim_index"].astype("int64")
    claims_df["in_final_claim_list"] = claims_df["in_final_claim_list"].astype(bool)
    return claims_df, logbooks_df


def load_tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load the claims and logbooks tables from the files in ``data/raw/``."""
    return build_tables(load_raw_verdicts(), load_claim_lists())
