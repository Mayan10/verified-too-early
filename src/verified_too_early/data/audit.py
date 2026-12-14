"""Descriptive audit of the verdict data: fields, identifiers, counts, and overlap.

Every number in ``results/data_audit.json`` and ``docs/notes/data.md`` comes from here.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

import pandas as pd

from verified_too_early.config import make_rng
from verified_too_early.data import claim_filter
from verified_too_early.data.schema import QUALITIES, VERDICTS
from verified_too_early.data.validate import Check

DECISIVE = ("verified", "falsified")

#: RNG key for the hand-check sample of the claim filter (see config.make_rng).
FILTER_SAMPLE_KEY = 101
FILTER_SHUFFLE_KEY = 102


def _int(x: Any) -> int:
    return int(x)


def _distribution(counts: pd.Series, top_bin: int = 5) -> dict[str, int]:
    """Histogram of a count series with bins 1, 2, ..., top_bin - 1, and top_bin+."""
    out = {str(k): _int((counts == k).sum()) for k in range(1, top_bin)}
    out[f"{top_bin}+"] = _int((counts >= top_bin).sum())
    return out


def _summary(counts: pd.Series) -> dict[str, float | int]:
    return {
        "min": _int(counts.min()),
        "median": float(counts.median()),
        "mean": round(float(counts.mean()), 3),
        "max": _int(counts.max()),
    }


def field_report(raw: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Type and emptiness of every field at the logbook and claim level."""
    logbook: dict[str, dict[str, Any]] = {}
    claim: dict[str, dict[str, Any]] = {}

    def note(table: dict[str, dict[str, Any]], key: str, value: Any) -> None:
        entry = table.setdefault(key, {"types": {}, "n_present": 0, "n_null_or_empty": 0})
        entry["n_present"] += 1
        type_name = type(value).__name__
        entry["types"][type_name] = entry["types"].get(type_name, 0) + 1
        if value is None or value == "" or value == []:
            entry["n_null_or_empty"] += 1

    for record in raw.values():
        for key, value in record.items():
            note(logbook, key, value)
        for c in record.get("claims") or []:
            for key, value in c.items():
                note(claim, key, value)
    return {"logbook_level": logbook, "claim_level": claim}


def _claim_groups(claims: pd.DataFrame) -> pd.DataFrame:
    """One row per claim id with the set of verdicts and logbooks it received."""
    grouped = claims.groupby("claim_id", observed=True)
    out = pd.DataFrame(
        {
            "orid": grouped["orid"].first(),
            "n_logbooks": grouped["logbook_id"].nunique(),
            "n_owners": grouped["owner"].nunique(),
            "n_judged_at": grouped["judged_at"].nunique(),
            "verdicts": grouped["verdict"].apply(lambda v: frozenset(map(str, v))),
            "claim_text": grouped["claim_text"].first(),
        }
    )
    return out


def overlap_report(groups: pd.DataFrame) -> dict[str, Any]:
    """Counts of claims judged by several logbooks, and how their verdicts relate."""
    multi = groups[groups.n_logbooks >= 2]
    v = multi.verdicts

    def has(*labels: str) -> pd.Series:
        return v.map(lambda s: all(lbl in s for lbl in labels))

    toy_and_decisive = v.map(lambda s: "toy" in s and bool(s & set(DECISIVE)))
    toy_and_other = v.map(lambda s: "toy" in s and len(s) > 1)
    conflicted = has("verified", "falsified")
    unanimous = v.map(lambda s: len(s) == 1)
    return {
        "n_claims_with_ge2_logbooks": _int(len(multi)),
        "n_claims_with_ge2_owners": _int((groups.n_owners >= 2).sum()),
        "n_claims_with_toy_and_decisive": _int(toy_and_decisive.sum()),
        "n_claims_with_toy_and_verified": _int(has("toy", "verified").sum()),
        "n_claims_with_toy_and_falsified": _int(has("toy", "falsified").sum()),
        "n_claims_with_toy_and_any_other_label": _int(toy_and_other.sum()),
        "n_claims_verified_and_falsified": _int(conflicted.sum()),
        "n_papers_with_a_claim_verified_and_falsified": _int(multi[conflicted].orid.nunique()),
        "n_claims_unanimous": _int(unanimous.sum()),
        "n_claims_with_ge2_distinct_judged_at": _int((multi.n_judged_at >= 2).sum()),
        "logbooks_per_claim_among_multi": _summary(multi.n_logbooks) if len(multi) else {},
        "definitions": {
            "decisive": list(DECISIVE),
            "toy_and_decisive": "claim received toy from one logbook and verified or falsified "
            "from another",
            "unanimous": "all logbooks gave the claim the same label",
        },
    }


def paper_conflict_report(claims: pd.DataFrame) -> dict[str, int]:
    """Papers where different logbooks gave opposite verdicts, at two levels of strictness."""
    per_paper = claims.groupby("orid", observed=True)
    loose = 0
    for _, frame in per_paper:
        verified_logbooks = set(frame.loc[frame.verdict == "verified", "logbook_id"])
        falsified_logbooks = set(frame.loc[frame.verdict == "falsified", "logbook_id"])
        if any(a != b for a in verified_logbooks for b in falsified_logbooks):
            loose += 1
    return {
        "n_papers_with_verified_and_falsified_from_different_logbooks_any_claims": loose,
    }


def _id_sample(ids: pd.Index, n: int, key: int) -> list[str]:
    """Seeded sample of claim ids for checking the filter by hand."""
    rng = make_rng(FILTER_SAMPLE_KEY, key)
    ordered = sorted(map(str, ids))
    picked = rng.choice(len(ordered), size=min(n, len(ordered)), replace=False)
    return [ordered[i] for i in sorted(picked)]


def filter_report(
    claims: pd.DataFrame, groups: pd.DataFrame, sample_size: int = 20
) -> dict[str, Any]:
    """Counts for the pre-registered quantitative, scale-dependent screen."""
    texts = groups.claim_text
    quant = texts.map(claim_filter.is_quantitative)
    scale = texts.map(claim_filter.is_scale_dependent)
    both = quant & scale
    pattern_counts = {
        name: _int(texts.map(lambda t, p=pattern: bool(p.search(t))).sum())
        for name, pattern in claim_filter.SCALE_REFERENCING.items()
    }
    selected_ids = set(groups.index[both])
    selected = claims[claims.claim_id.isin(selected_ids)]
    sel_groups = groups[both]
    sel_overlap = overlap_report(sel_groups)
    return {
        "unit": "distinct claim ids",
        "n_claims": _int(len(groups)),
        "n_quantitative": _int(quant.sum()),
        "n_scale_referencing": _int(scale.sum()),
        "n_quantitative_and_scale_dependent": _int(both.sum()),
        "scale_pattern_counts": pattern_counts,
        "n_papers_with_selected_claims": _int(sel_groups.orid.nunique()),
        "selected_judgements_by_verdict": {
            k: _int((selected.verdict == k).sum()) for k in VERDICTS
        },
        "selected_overlap": sel_overlap,
        "hand_check_sample": {
            "note": "claim ids drawn with a fixed seed for checking the filter's precision and "
            "recall by hand; make audit writes their texts (no outcomes) to "
            "data/cache/filter_hand_check.md, which is not committed",
            "selected": _id_sample(groups.index[both], sample_size, key=0),
            "not_selected": _id_sample(groups.index[~both], sample_size, key=1),
        },
    }


def build_audit(
    raw: Mapping[str, Mapping[str, Any]],
    claims: pd.DataFrame,
    logbooks: pd.DataFrame,
    papers: pd.DataFrame,
    checks: list[Check],
) -> dict[str, Any]:
    """Assemble the full audit as a JSON-serialisable dict."""
    groups = _claim_groups(claims)
    logbooks_per_paper = logbooks.groupby("orid").logbook_id.nunique()
    claims_per_paper = claims.groupby("orid").claim_id.nunique()
    owners = logbooks.owner.value_counts()
    owner_paper = logbooks.groupby(["owner", "orid"]).size()
    return {
        "validation": [
            {
                "name": c.name,
                "description": c.description,
                "fatal": c.fatal,
                "passed": c.passed,
                "n_failures": c.n_failures,
                "examples": c.examples,
            }
            for c in checks
        ],
        "fields": field_report(raw),
        "identifiers_and_timestamps": {
            "n_distinct_logbook_ids": _int(logbooks.logbook_id.nunique()),
            "n_distinct_owners": _int(owners.size),
            "top_owners_by_logbooks": {str(k): _int(n) for k, n in owners.head(10).items()},
            "n_owner_paper_pairs_with_ge2_logbooks": _int((owner_paper >= 2).sum()),
            "n_distinct_logbook_shas": _int(logbooks.logbook_sha.nunique()),
            "judge_models": {
                str(k): _int(n) for k, n in logbooks.judge_model.value_counts().items()
            },
            "judged_at_min": str(logbooks.judged_at.min()),
            "judged_at_max": str(logbooks.judged_at.max()),
            "n_judged_at_missing": _int(logbooks.judged_at.isna().sum()),
            "timestamp_granularity": "one judged_at per logbook (time its judged revision was "
            "judged); no per-claim timestamps",
        },
        "scale_and_tier": {
            "explicit_scale_fields": [],
            "tier_like_fields": {
                "verdict": "toy marks evidence on a reduced-scale or proxy setup; it carries no "
                "direction",
                "quality": "judge's rating of the whole attempt's rigour",
            },
            "per_claim_ordered_scale_axis_exists": False,
        },
        "counts": {
            "n_logbooks": _int(len(logbooks)),
            "n_papers_with_logbooks": _int(logbooks.orid.nunique()),
            "n_papers_in_index": _int(len(papers)),
            "n_claim_judgements": _int(len(claims)),
            "n_distinct_claims": _int(len(groups)),
            "n_judgements_in_final_claim_list": _int(claims.in_final_claim_list.sum()),
            "judgements_by_verdict": {k: _int((claims.verdict == k).sum()) for k in VERDICTS},
            "logbooks_by_quality": {k: _int((logbooks.quality == k).sum()) for k in QUALITIES},
            "logbooks_per_paper": {
                "distribution": _distribution(logbooks_per_paper),
                **_summary(logbooks_per_paper),
            },
            "distinct_claims_per_paper": _summary(claims_per_paper),
            "logbooks_per_claim": {
                "distribution": _distribution(groups.n_logbooks),
                **_summary(groups.n_logbooks),
            },
        },
        "overlap": overlap_report(groups),
        "paper_conflicts": paper_conflict_report(claims),
        "preregistered_filter": filter_report(claims, groups),
    }


def render_markdown(audit: Mapping[str, Any]) -> str:
    """Human-readable summary of an audit dict, used for docs/notes/data_audit_summary.md."""
    c, o, f = audit["counts"], audit["overlap"], audit["preregistered_filter"]
    ids = audit["identifiers_and_timestamps"]
    sel = f["selected_overlap"]
    total = c["n_claim_judgements"]

    def row(label: str, value: Any) -> str:
        return f"| {label} | {value} |"

    lines = [
        "# Data audit summary",
        "",
        "Generated by `scripts/data_audit.py` (`make audit`) from `results/data_audit.json`.",
        "Do not edit by hand.",
        "",
        "## Sources",
        "",
        "| File | Revision | SHA-256 |",
        "|------|----------|---------|",
        *(
            f"| [{s['repo_id']}/{s['filename']}]({s['url']}) | `{s['revision'][:7]}` "
            f"| `{s['sha256'][:12]}...` |"
            for s in audit.get("sources", [])
        ),
        "",
        "## Validation",
        "",
        "| Check | Fatal | Passed | Failures |",
        "|-------|-------|--------|----------|",
        *(
            f"| {v['description']} | {'yes' if v['fatal'] else 'no'} "
            f"| {'yes' if v['passed'] else 'no'} | {v['n_failures']} |"
            for v in audit["validation"]
        ),
        "",
        "## Counts",
        "",
        "| Quantity | Value |",
        "|----------|-------|",
        row("Logbooks", c["n_logbooks"]),
        row("Papers with at least one logbook", c["n_papers_with_logbooks"]),
        row("Papers in the challenge index", c["n_papers_in_index"]),
        row("Claim judgements (logbook, claim)", total),
        row("Distinct claims", c["n_distinct_claims"]),
        row(
            "Judgements whose text matches the frozen claim list",
            c["n_judgements_in_final_claim_list"],
        ),
        row("Distinct logbook owners (team proxy)", ids["n_distinct_owners"]),
        row(
            "Owner and paper pairs with two or more logbooks",
            ids["n_owner_paper_pairs_with_ge2_logbooks"],
        ),
        row("Judge models", ", ".join(f"`{k}` ({v})" for k, v in ids["judge_models"].items())),
        row("Earliest judged_at", ids["judged_at_min"]),
        row("Latest judged_at", ids["judged_at_max"]),
        "",
        "### Judgements by verdict",
        "",
        "| Verdict | Judgements | Share |",
        "|---------|------------|-------|",
        *(f"| {k} | {n} | {n / total:.1%} |" for k, n in c["judgements_by_verdict"].items()),
        "",
        "### Logbooks per paper and per claim",
        "",
        "| Logbooks | Papers | Claims |",
        "|----------|--------|--------|",
        *(
            f"| {k} | {c['logbooks_per_paper']['distribution'][k]} "
            f"| {c['logbooks_per_claim']['distribution'][k]} |"
            for k in c["logbooks_per_paper"]["distribution"]
        ),
        "",
        "## Claims judged by several logbooks",
        "",
        "| Quantity | All claims | Pre-registered subset |",
        "|----------|------------|-----------------------|",
        *(
            f"| {label} | {o[key]} | {sel[key]} |"
            for label, key in [
                ("Two or more logbooks", "n_claims_with_ge2_logbooks"),
                ("Two or more owners", "n_claims_with_ge2_owners"),
                ("toy and (verified or falsified)", "n_claims_with_toy_and_decisive"),
                ("toy and verified", "n_claims_with_toy_and_verified"),
                ("toy and falsified", "n_claims_with_toy_and_falsified"),
                ("verified and falsified", "n_claims_verified_and_falsified"),
                (
                    "Papers with a claim verified and falsified",
                    "n_papers_with_a_claim_verified_and_falsified",
                ),
                ("Unanimous (one label from all logbooks)", "n_claims_unanimous"),
            ]
        ),
        "",
        "Papers where one logbook verified some claim and a different logbook falsified some "
        "(possibly different) claim: "
        f"{audit['paper_conflicts']['n_papers_with_verified_and_falsified_from_different_logbooks_any_claims']}.",
        "",
        "## Pre-registered filter",
        "",
        "| Quantity | Distinct claims |",
        "|----------|-----------------|",
        row("All", f["n_claims"]),
        row("Quantitative", f["n_quantitative"]),
        row("Scale-referencing", f["n_scale_referencing"]),
        row("Quantitative and scale-dependent (selected)", f["n_quantitative_and_scale_dependent"]),
        row("Papers with a selected claim", f["n_papers_with_selected_claims"]),
        *(row(f"Pattern `{k}` matches", v) for k, v in f["scale_pattern_counts"].items()),
        "",
        "Precision and recall of the filter have not been measured. The ids of a seeded sample "
        "of selected and rejected claims are in `results/data_audit.json` under "
        "`preregistered_filter.hand_check_sample`; `make audit` writes their texts to "
        "`data/cache/filter_hand_check.md` (not committed).",
        "",
    ]
    return "\n".join(lines)


def render_hand_check(audit: Mapping[str, Any], claims: pd.DataFrame) -> tuple[str, str]:
    """Return a shuffled, blinded labeling sheet and its private source key."""
    text_by_id = claims.drop_duplicates("claim_id").set_index("claim_id")["claim_text"]
    sample = audit["preregistered_filter"]["hand_check_sample"]
    selected = set(sample["selected"])
    ids = [
        (cid, cid in selected) for group in ("selected", "not_selected") for cid in sample[group]
    ]
    rng = make_rng(FILTER_SHUFFLE_KEY)
    order = rng.permutation(len(ids))
    shuffled = [ids[int(i)] for i in order]
    lines = [
        "# Filter hand-check sample",
        "",
        "For each claim, mark **yes** only if it makes a quantitative claim whose truth could "
        "change with scale, as defined by the pre-registered filter in `docs/DECISIONS.md`. "
        "Otherwise mark **no**. Use only the text below; do not look up verdicts or evidence.",
        "",
        "| Item | Claim | Your label (yes/no) |",
        "|---|---|---|",
    ]
    key: dict[str, dict[str, str | bool]] = {}
    for index, (cid, was_selected) in enumerate(shuffled, start=1):
        item_id = f"item-{index:03d}"
        lines.append(f"| {item_id} | {text_by_id[cid]} |  |")
        key[item_id] = {"claim_id": cid, "selected": was_selected}
    return "\n".join(lines) + "\n", json.dumps(key, indent=2) + "\n"
