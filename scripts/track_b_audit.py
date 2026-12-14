"""Descriptive claim-level audit for verdict tiers; never interprets toy as support."""

from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from verified_too_early.config import REAL_RESULTS_DIR, make_rng
from verified_too_early.data import claim_filter
from verified_too_early.data.load import load_tables


def summarize() -> tuple[pd.DataFrame, dict[str, object]]:
    claims, _ = load_tables()
    claims = claims.copy()
    claims["quantitative_scale_dependent"] = claims.claim_text.map(
        claim_filter.is_quantitative_scale_dependent
    )
    rows = []
    for claim_id, group in claims.groupby("claim_id", sort=True, observed=True):
        labels = set(group.verdict.astype(str))
        toy = "toy" in labels
        non_toy = labels - {"toy"}
        dated = group[group.judged_at.notna()].sort_values("judged_at")
        ordered_tier_pair = False
        first_labels: set[str] = set()
        last_labels: set[str] = set()
        if not dated.empty:
            first_time, last_time = dated.judged_at.min(), dated.judged_at.max()
            first_labels = set(dated.loc[dated.judged_at == first_time, "verdict"].astype(str))
            last_labels = set(dated.loc[dated.judged_at == last_time, "verdict"].astype(str))
            if first_time < last_time and "toy" in first_labels:
                ordered_tier_pair = any(
                    str(verdict) != "toy"
                    for verdict in dated.loc[dated.judged_at > first_time, "verdict"]
                )
        rows.append(
            {
                "claim_id": claim_id,
                "orid": group.orid.iloc[0],
                "claim_text": group.claim_text.iloc[0],
                "n_logbooks": int(group.logbook_id.nunique()),
                "verdicts": ",".join(sorted(labels)),
                "toy": toy,
                "non_toy": bool(non_toy),
                "toy_and_non_toy": toy and bool(non_toy),
                "toy_and_verified": toy and "verified" in non_toy,
                "toy_and_falsified": toy and "falsified" in non_toy,
                "verified_and_falsified": "verified" in labels and "falsified" in labels,
                "quantitative_scale_dependent": bool(group.quantitative_scale_dependent.iloc[0]),
                "n_distinct_judged_at": int(group.judged_at.nunique()),
                "first_judged_at_verdicts": ",".join(sorted(first_labels)),
                "last_judged_at_verdicts": ",".join(sorted(last_labels)),
                "toy_precedes_non_toy_judgement": ordered_tier_pair,
                "earliest_judged_at": group.judged_at.min(),
                "latest_judged_at": group.judged_at.max(),
            }
        )
    summary = pd.DataFrame(rows)
    eligible = summary[summary.quantitative_scale_dependent]
    both_tiers = eligible[eligible.toy_and_non_toy]
    unanimous = eligible[eligible.verdicts.map(lambda labels: len(labels.split(",")) == 1)]
    counts: dict[str, object] = {
        "n_claims_in_snapshot": len(summary),
        "n_quantitative_scale_dependent_claims": len(eligible),
        "n_selected_claims_with_toy_and_non_toy": len(both_tiers),
        "n_selected_with_toy_and_verified": int(both_tiers.toy_and_verified.sum()),
        "n_selected_with_toy_and_falsified": int(both_tiers.toy_and_falsified.sum()),
        "n_selected_with_verified_and_falsified": int(eligible.verified_and_falsified.sum()),
        "n_selected_unanimous_across_logbooks": len(unanimous),
        "n_selected_conflicted_across_logbooks": len(eligible) - len(unanimous),
        "unanimous_selected_by_label": {
            label: int((unanimous.verdicts == label).sum())
            for label in ("verified", "falsified", "toy", "inconclusive")
        },
        "conflicted_selected_by_label_presence": {
            label: int(
                eligible.verdicts.map(
                    lambda labels, selected_label=label: selected_label in labels.split(",")
                ).sum()
            )
            for label in ("verified", "falsified", "toy", "inconclusive")
        },
        "n_selected_with_multiple_judged_at_values": int((eligible.n_distinct_judged_at > 1).sum()),
        "n_selected_with_tier_pair_and_multiple_judged_at_values": int(
            (both_tiers.n_distinct_judged_at > 1).sum()
        ),
        "n_selected_with_toy_judgement_before_later_non_toy_judgement": int(
            (eligible.toy_precedes_non_toy_judgement).sum()
        ),
        "interpretation": (
            "Co-occurrence of labels across logbooks only. Toy is directionless. judged_at is the "
            "time of final judging, not experiment time. Unanimity and conflict counts are "
            "descriptive. "
            "Raw verdict labels are not e-values, so e-BH is not applicable. No sequential test "
            "is justified."
        ),
        "source": "results/data_audit.json frozen verdict snapshot, claim identity per data loader",
    }
    return summary, counts


def label_noise_sensitivity(claims: pd.DataFrame) -> pd.DataFrame:
    """Monte Carlo symmetric flips of decisive judgements; this is not error correction."""
    selected = claims[claims.claim_text.map(claim_filter.is_quantitative_scale_dependent)].copy()
    grouped = [
        np.asarray(group.verdict.astype(str).to_list(), dtype=str)
        for _, group in selected.groupby("claim_id", sort=True)
    ]
    rates = (0.05, 0.10, 0.20)
    n_draws = 1_000
    rows = []
    for rate_index, rate in enumerate(rates):
        shares = np.empty(n_draws, dtype=float)
        for draw in range(n_draws):
            rng = make_rng(301, rate_index, draw)
            conflicts = 0
            for verdicts in grouped:
                perturbed = verdicts.copy()
                decisive = (perturbed == "verified") | (perturbed == "falsified")
                flip = decisive & (rng.random(perturbed.size) < rate)
                perturbed[flip] = np.where(perturbed[flip] == "verified", "falsified", "verified")
                conflicts += bool(
                    np.any(perturbed == "verified") and np.any(perturbed == "falsified")
                )
            shares[draw] = conflicts / len(grouped)
        rows.append(
            {
                "flip_probability": rate,
                "n_claims": len(grouped),
                "n_draws": n_draws,
                "mean_conflicted_share": float(shares.mean()),
                "perturbation_q025": float(np.quantile(shares, 0.025)),
                "perturbation_q975": float(np.quantile(shares, 0.975)),
                "seed_key": f"make_rng(301, {rate_index}, draw)",
                "interpretation": (
                    "symmetric independent label error sensitivity, not estimated accuracy"
                ),
            }
        )
    return pd.DataFrame(rows)


def main() -> int:
    REAL_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    claims, counts = summarize()
    claims.to_csv(REAL_RESULTS_DIR / "track_b_claims.csv", index=False)
    raw_claims, _ = load_tables()
    noise = label_noise_sensitivity(raw_claims)
    noise.to_csv(REAL_RESULTS_DIR / "track_b_label_noise.csv", index=False)
    (REAL_RESULTS_DIR / "track_b_summary.json").write_text(
        json.dumps(counts, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(counts, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
