"""Validation checks on the raw verdict records.

Checks run on the raw JSON (not the flattened tables) so that problems hidden by type
coercion, such as an unknown verdict label, are still visible.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from verified_too_early.data.schema import QUALITIES, RAW_CLAIM_KEYS, RAW_LOGBOOK_KEYS, VERDICTS

_MAX_EXAMPLES = 5


@dataclass
class Check:
    """Outcome of one validation check."""

    name: str
    description: str
    fatal: bool
    n_failures: int = 0
    examples: list[str] = field(default_factory=list)

    def fail(self, example: str) -> None:
        self.n_failures += 1
        if len(self.examples) < _MAX_EXAMPLES:
            self.examples.append(example)

    @property
    def passed(self) -> bool:
        return self.n_failures == 0


def _parses_as_utc(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is not None
    except ValueError:
        return False


def validate_raw(
    raw: Mapping[str, Mapping[str, Any]],
    known_orids: Collection[str] | None = None,
) -> list[Check]:
    """Run every check and return the results. Fatal failures mean the data is unusable."""
    checks = {
        "logbook_keys": Check("logbook_keys", "every logbook record has all required keys", True),
        "key_matches_space_id": Check(
            "key_matches_space_id", "the mapping key equals the record's space_id", True
        ),
        "claim_keys": Check("claim_keys", "every claim judgement has all required keys", True),
        "verdict_label": Check("verdict_label", f"verdict is one of {list(VERDICTS)}", True),
        "judged_at_utc": Check(
            "judged_at_utc", "judged_at is an ISO 8601 timestamp with a timezone", True
        ),
        "quality_label": Check("quality_label", f"quality is one of {list(QUALITIES)}", False),
        "nonempty_claims": Check("nonempty_claims", "the logbook has at least one claim", False),
        "nonempty_claim_text": Check("nonempty_claim_text", "claim text is not empty", False),
        "unique_claim_text": Check(
            "unique_claim_text", "no claim text repeats within one logbook", False
        ),
        "known_paper": Check("known_paper", "the paper id appears in the paper index", False),
    }
    for key, record in raw.items():
        missing = RAW_LOGBOOK_KEYS - set(record)
        if missing:
            checks["logbook_keys"].fail(f"{key}: missing {sorted(missing)}")
        if record.get("space_id") != key:
            checks["key_matches_space_id"].fail(f"{key}: space_id={record.get('space_id')!r}")
        if not _parses_as_utc(record.get("judged_at")):
            checks["judged_at_utc"].fail(f"{key}: {record.get('judged_at')!r}")
        if record.get("quality") not in QUALITIES:
            checks["quality_label"].fail(f"{key}: {record.get('quality')!r}")
        if known_orids is not None and str(record.get("orid")) not in known_orids:
            checks["known_paper"].fail(f"{key}: orid={record.get('orid')!r}")
        claims = record.get("claims") or []
        if not claims:
            checks["nonempty_claims"].fail(key)
        seen: set[str] = set()
        for i, claim in enumerate(claims):
            where = f"{key}#{i}"
            missing = RAW_CLAIM_KEYS - set(claim)
            if missing:
                checks["claim_keys"].fail(f"{where}: missing {sorted(missing)}")
            if claim.get("verdict") not in VERDICTS:
                checks["verdict_label"].fail(f"{where}: {claim.get('verdict')!r}")
            text = str(claim.get("claim", "")).strip()
            if not text:
                checks["nonempty_claim_text"].fail(where)
            elif text in seen:
                checks["unique_claim_text"].fail(where)
            seen.add(text)
    return list(checks.values())


def assert_valid(checks: list[Check]) -> None:
    """Raise ``ValueError`` if any fatal check failed."""
    failed = [c for c in checks if c.fatal and not c.passed]
    if failed:
        detail = "; ".join(f"{c.name} ({c.n_failures}): {c.examples}" for c in failed)
        raise ValueError(f"verdict data failed fatal checks: {detail}")
