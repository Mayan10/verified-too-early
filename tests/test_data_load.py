import json
from pathlib import Path

import pandas as pd

from fixtures_verdicts import CLAIM_LISTS, raw_verdicts
from verified_too_early.data import load
from verified_too_early.data.schema import CLAIM_COLUMNS, LOGBOOK_COLUMNS


def test_tables_have_schema_columns_and_row_counts() -> None:
    claims, logbooks = load.build_tables(raw_verdicts(), CLAIM_LISTS)
    assert list(claims.columns) == list(CLAIM_COLUMNS)
    assert list(logbooks.columns) == list(LOGBOOK_COLUMNS)
    assert len(claims) == 5
    assert len(logbooks) == 3
    assert logbooks.set_index("logbook_id").loc["team1/logA", "n_claims"] == 2


def test_claim_id_is_shared_across_logbooks_despite_whitespace() -> None:
    claims, _ = load.build_tables(raw_verdicts(), CLAIM_LISTS)
    first = claims[(claims.orid == "paperA") & (claims.claim_index == 0)]
    assert first.claim_id.nunique() == 1
    assert set(first.owner) == {"team1", "team2"}


def test_claim_id_depends_on_paper() -> None:
    assert load.make_claim_id("p1", "same text") != load.make_claim_id("p2", "same text")


def test_in_final_claim_list_requires_exact_text_at_same_index() -> None:
    claims, _ = load.build_tables(raw_verdicts(), CLAIM_LISTS)
    flags = claims.set_index(["logbook_id", "claim_index"])["in_final_claim_list"]
    assert flags[("team1/logA", 0)]
    assert not flags[("team2/logA", 0)]  # whitespace differs from the list entry
    assert not flags[("team2/logA", 1)]


def test_types() -> None:
    claims, _ = load.build_tables(raw_verdicts(), CLAIM_LISTS)
    assert isinstance(claims["verdict"].dtype, pd.CategoricalDtype)
    assert str(claims["judged_at"].dt.tz) == "UTC"


def test_anchored_claim_lists_take_precedence(tmp_path: Path) -> None:
    legacy = tmp_path / "claims.json"
    anchored = tmp_path / "claims_anchored.json"
    legacy.write_text(json.dumps({"p": [{"text": "old"}], "q": [{"text": "keep"}]}))
    anchored.write_text(json.dumps({"p": [{"text": "new"}]}))
    lists = load.load_claim_lists(legacy, anchored)
    assert lists == {"p": ["new"], "q": ["keep"]}
