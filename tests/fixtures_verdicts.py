"""Small synthetic verdict records for tests. Not real data."""

from __future__ import annotations

from typing import Any

CLAIM_LISTS: dict[str, list[str]] = {
    "paperA": ["Claim one holds at 7B scale", "Claim two is qualitative"],
    "paperB": ["Only claim"],
}


def raw_verdicts() -> dict[str, dict[str, Any]]:
    """Two logbooks on paperA (different owners) and one on paperB."""
    return {
        "team1/logA": {
            "space_id": "team1/logA",
            "orid": "paperA",
            "paper_title": "Paper A",
            "sha": "aaa",
            "judged_at": "2026-07-10T00:00:00+00:00",
            "model": "judge-x",
            "quality": "high",
            "overall": "fine",
            "claims": [
                {"claim": "Claim one holds at 7B scale", "verdict": "toy", "evidence": "e1"},
                {"claim": "Claim two is qualitative", "verdict": "verified", "evidence": "e2"},
            ],
        },
        "team2/logA": {
            "space_id": "team2/logA",
            "orid": "paperA",
            "paper_title": "Paper A",
            "sha": "bbb",
            "judged_at": "2026-07-20T00:00:00+00:00",
            "model": "judge-x",
            "quality": "low",
            "overall": "weak",
            "claims": [
                {
                    "claim": "Claim one  holds at 7B scale ",
                    "verdict": "falsified",
                    "evidence": "e3",
                },
                {"claim": "An outdated claim text", "verdict": "inconclusive", "evidence": "e4"},
            ],
        },
        "team1/logB": {
            "space_id": "team1/logB",
            "orid": "paperB",
            "paper_title": "Paper B",
            "sha": "ccc",
            "judged_at": "2026-07-15T00:00:00+00:00",
            "model": "judge-x",
            "quality": "medium",
            "overall": "ok",
            "claims": [{"claim": "Only claim", "verdict": "verified", "evidence": "e5"}],
        },
    }
