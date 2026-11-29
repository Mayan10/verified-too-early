from typing import Any

import pytest

from fixtures_verdicts import raw_verdicts
from verified_too_early.data.validate import Check, assert_valid, validate_raw


def _by_name(raw: dict[str, Any], known: set[str] | None = None) -> dict[str, Check]:
    return {c.name: c for c in validate_raw(raw, known)}


def test_clean_fixture_passes_all_checks() -> None:
    checks = _by_name(raw_verdicts(), {"paperA", "paperB"})
    assert all(c.passed for c in checks.values()), {k: c.examples for k, c in checks.items()}
    assert_valid(list(checks.values()))


def test_unknown_verdict_is_fatal() -> None:
    raw = raw_verdicts()
    raw["team1/logB"]["claims"][0]["verdict"] = "partially"
    checks = _by_name(raw)
    assert checks["verdict_label"].n_failures == 1
    with pytest.raises(ValueError, match="verdict_label"):
        assert_valid(list(checks.values()))


def test_bad_timestamp_and_key_mismatch_are_reported() -> None:
    raw = raw_verdicts()
    raw["team1/logB"]["judged_at"] = "yesterday"
    raw["team1/logB"]["space_id"] = "someone/else"
    checks = _by_name(raw)
    assert checks["judged_at_utc"].n_failures == 1
    assert checks["key_matches_space_id"].n_failures == 1


def test_non_fatal_checks_do_not_raise() -> None:
    raw = raw_verdicts()
    raw["team1/logB"]["quality"] = ""
    raw["team1/logB"]["claims"].append(dict(raw["team1/logB"]["claims"][0]))
    checks = _by_name(raw, {"paperA"})
    assert checks["quality_label"].n_failures == 1
    assert checks["unique_claim_text"].n_failures == 1
    assert checks["known_paper"].n_failures == 1
    assert_valid(list(checks.values()))
