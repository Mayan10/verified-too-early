from typing import Any

import pandas as pd

from fixtures_verdicts import CLAIM_LISTS, raw_verdicts
from verified_too_early.data import load
from verified_too_early.data.audit import build_audit
from verified_too_early.data.validate import validate_raw


def _audit() -> dict[str, Any]:
    raw = raw_verdicts()
    claims, logbooks = load.build_tables(raw, CLAIM_LISTS)
    index = pd.DataFrame({"orid": ["paperA", "paperB"]}).set_index("orid", drop=False)
    return build_audit(raw, claims, logbooks, index, validate_raw(raw, set(index.index)))


def test_counts_on_fixture() -> None:
    a = _audit()
    c = a["counts"]
    assert c["n_logbooks"] == 3
    assert c["n_papers_with_logbooks"] == 2
    assert c["n_claim_judgements"] == 5
    assert c["n_distinct_claims"] == 4  # claim one is shared by two logbooks
    assert c["judgements_by_verdict"] == {
        "verified": 2,
        "falsified": 1,
        "toy": 1,
        "inconclusive": 1,
    }


def test_overlap_on_fixture() -> None:
    o = _audit()["overlap"]
    assert o["n_claims_with_ge2_logbooks"] == 1
    assert o["n_claims_with_ge2_owners"] == 1
    assert o["n_claims_with_toy_and_decisive"] == 1
    assert o["n_claims_with_toy_and_falsified"] == 1
    assert o["n_claims_with_toy_and_verified"] == 0
    assert o["n_claims_verified_and_falsified"] == 0
    assert o["n_claims_unanimous"] == 0


def test_paper_conflict_any_claims() -> None:
    # paperA: team1 verified claim two, team2 falsified claim one
    assert _audit()["paper_conflicts"] == {
        "n_papers_with_verified_and_falsified_from_different_logbooks_any_claims": 1
    }


def test_filter_report_on_fixture() -> None:
    f = _audit()["preregistered_filter"]
    assert f["n_claims"] == 4
    # "Claim one holds at 7B scale" is the only quantitative, scale-referencing text
    assert f["n_quantitative_and_scale_dependent"] == 1
    assert len(f["hand_check_sample"]["selected"]) == 1


def test_filter_sample_is_deterministic() -> None:
    assert _audit()["preregistered_filter"] == _audit()["preregistered_filter"]


def test_render_markdown_contains_key_counts() -> None:
    from verified_too_early.data.audit import render_markdown

    md = render_markdown(_audit())
    assert md.startswith("# Data audit summary")
    assert "| Logbooks | 3 |" in md
    assert "| Distinct claims | 4 |" in md
