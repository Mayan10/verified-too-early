"""Column schema for the verdict tables.

Two tables are built from the raw verdict file:

* the **claims table**, one row per (logbook, claim) judgement, and
* the **logbooks table**, one row per judged logbook.
"""

from __future__ import annotations

from typing import Final

#: Labels assigned by the logbook judge. ``toy`` means evidence at reduced scale or scope and
#: carries no direction (it does not say whether the toy result supported the claim).
VERDICTS: Final[tuple[str, ...]] = ("verified", "falsified", "toy", "inconclusive")

#: The judge's rating of the rigour of the whole reproduction attempt.
QUALITIES: Final[tuple[str, ...]] = ("high", "medium", "low")

#: Keys every raw logbook record must have.
RAW_LOGBOOK_KEYS: Final[frozenset[str]] = frozenset(
    {"space_id", "orid", "paper_title", "sha", "judged_at", "model", "claims", "overall", "quality"}
)

#: Keys every raw claim judgement must have.
RAW_CLAIM_KEYS: Final[frozenset[str]] = frozenset({"claim", "verdict", "evidence"})

#: Columns of the claims table and what they mean.
CLAIM_COLUMNS: Final[dict[str, str]] = {
    "logbook_id": "Hugging Face Space id of the logbook, '<owner>/<name>'",
    "owner": "namespace that owns the logbook Space (a proxy for the team)",
    "orid": "OpenReview id of the paper",
    "paper_title": "paper title as recorded by the judge",
    "logbook_sha": "Space commit of the logbook revision that was judged",
    "judged_at": "UTC time the judged revision was judged",
    "judge_model": "language model used as judge",
    "quality": "judge's rating of the attempt: high, medium, or low",
    "claim_index": "0-based position of the claim in the paper's claim list",
    "claim_text": "claim text as given to the judge",
    "claim_id": "stable id '<orid>:<12 hex chars of SHA-256 of whitespace-normalised text>'",
    "in_final_claim_list": "claim text equals the frozen claim list entry at the same index",
    "verdict": "verified, falsified, toy, or inconclusive",
    "evidence": "judge's one or two sentence justification",
}

#: Columns of the logbooks table.
LOGBOOK_COLUMNS: Final[tuple[str, ...]] = (
    "logbook_id",
    "owner",
    "orid",
    "paper_title",
    "logbook_sha",
    "judged_at",
    "judge_model",
    "quality",
    "n_claims",
    "overall",
)
