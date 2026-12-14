"""Verify and extract the source-eligible raw Track C sweep without testing it."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from urllib.request import Request, urlopen

import pandas as pd

from verified_too_early.config import DATA_DIR, REAL_RESULTS_DIR
from verified_too_early.data.load import load_raw_verdicts

LOGBOOK_ID = "DineshAI/SOlPHMdSY3"
ORID = "SOlPHMdSY3"
REVISION = "beea5e8b4af3e149d85796bd4922b6d03339a6ac"
ARTIFACT_PATH = "data/cumulative_run.json"
ARTIFACT_SHA256 = "40df913db734bc65b7b4da5913f929e1be9a49d71b30d91caac6fcb80a790a52"
ARTIFACT_URL = (
    f"https://huggingface.co/spaces/DineshAI/SOlPHMdSY3/resolve/{REVISION}/{ARTIFACT_PATH}"
)
CACHE = DATA_DIR / "cache" / "track_c_artifacts"
OBSERVATIONS = REAL_RESULTS_DIR / "track_c_scale_observations.csv"
REVIEW = REAL_RESULTS_DIR / "track_c_case_review.csv"
TRACK_B = REAL_RESULTS_DIR / "track_b_claims.csv"

MEASUREMENT_DEFINITION = (
    "theta_00 diagonal NTK block mean at each hidden width; compare absolute distance to the "
    "source first-order recursion and infinite-width predictions; transform proposal is "
    "closer-to-first-order indicator with exact ties scored 0.5"
)


def _artifact_bytes() -> bytes:
    """Load a cached immutable artifact or fetch it anonymously and verify its digest."""
    cache_key = hashlib.sha256(f"{LOGBOOK_ID}@{REVISION}@{ARTIFACT_PATH}".encode()).hexdigest()
    path = CACHE / f"{cache_key}.json"
    if not path.exists():
        request = Request(
            ARTIFACT_URL, headers={"User-Agent": "verified-too-early-public-screen/0.1"}
        )
        with urlopen(request, timeout=30) as response:
            payload = response.read()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    payload = path.read_bytes()
    actual_sha = hashlib.sha256(payload).hexdigest()
    if actual_sha != ARTIFACT_SHA256:
        raise ValueError(f"source artifact SHA-256 mismatch: {actual_sha}")
    return payload


def extract() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Extract the one currently source-validated repeated raw scale sweep."""
    csv.field_size_limit(10_000_000)
    source = json.loads(_artifact_bytes())
    claim = source["claim4"]["verifier"]
    if not claim["checks"]["paper_sample_count_each_width"]:
        raise ValueError("unexpected claim 4 source contract")
    if claim["network_initializations_per_width"] != 100_000:
        raise ValueError("unexpected claim 4 initialization count")
    widths = [int(row["width"]) for row in claim["rows"]]
    if widths != [32, 56, 100, 220]:
        raise ValueError(f"unexpected source widths: {widths}")

    claims = pd.read_csv(TRACK_B)
    matching = claims[
        (claims.orid == ORID)
        & claims.claim_text.str.startswith("Experiments on four-layer ReLU MLPs")
    ]
    if len(matching) != 1:
        raise ValueError(f"expected one frozen claim identifier, got {len(matching)}")
    claim_id = str(matching.iloc[0].claim_id)
    claim_text = str(matching.iloc[0].claim_text)
    case_key = f"{ORID}:{claim_id}:hidden_width_neurons:{MEASUREMENT_DEFINITION}"
    rank = hashlib.sha256(case_key.encode()).hexdigest()

    rows: list[dict[str, object]] = []
    for item in claim["rows"]:
        blocks = item["block_means_100_blocks_of_1000"]
        if len(blocks) != 100 or any(len(block) != 2 for block in blocks):
            raise ValueError(f"unexpected raw block shape at width {item['width']}")
        width = int(item["width"])
        for block_index, values in enumerate(blocks):
            rows.append(
                {
                    "case_key": case_key,
                    "selection_rank_sha256": rank,
                    "logbook_id": LOGBOOK_ID,
                    "logbook_url": f"https://huggingface.co/spaces/{LOGBOOK_ID}",
                    "logbook_revision": REVISION,
                    "claim_id": claim_id,
                    "claim_text": claim_text,
                    "artifact_path": ARTIFACT_PATH,
                    "artifact_url": ARTIFACT_URL,
                    "artifact_sha256": ARTIFACT_SHA256,
                    "axis_name": "hidden_width",
                    "axis_value": width,
                    "axis_units": "neurons",
                    "axis_range_min": min(widths),
                    "axis_range_max": max(widths),
                    "block_index": block_index,
                    "block_initializations": 1_000,
                    "width_seed": int(item["seed"]),
                    "metric_name": "diagonal NTK component theta_00",
                    "observed_value": float(values[0]),
                    "first_order_prediction": float(item["source_first_order_prediction"][0]),
                    "infinite_width_prediction": float(item["source_infinite_width_prediction"][0]),
                }
            )
    observations = pd.DataFrame(rows).sort_values(["axis_value", "block_index"])
    if len(observations) != 400:
        raise ValueError(f"expected 400 raw block means, got {len(observations)}")
    review_rows: list[dict[str, object]] = [
        {
            "case_key": case_key,
            "selection_rank_sha256": rank,
            "selection_rank": 1,
            "status": "source_eligible_transform_approved_posthoc",
            "logbook_id": LOGBOOK_ID,
            "logbook_url": f"https://huggingface.co/spaces/{LOGBOOK_ID}",
            "logbook_revision": REVISION,
            "claim_id": claim_id,
            "artifact_path": ARTIFACT_PATH,
            "artifact_url": ARTIFACT_URL,
            "artifact_sha256": ARTIFACT_SHA256,
            "axis_name": "hidden_width",
            "axis_units": "neurons",
            "axis_values": ",".join(map(str, widths)),
            "declared_range": f"{min(widths)}-{max(widths)} neurons",
            "raw_observations_per_scale": 100,
            "measurement_definition": MEASUREMENT_DEFINITION,
            "review_note": (
                "Four widths and 100 raw block means per width are present. The logbook says "
                "the actual activation is GeLU although the frozen claim text says ReLU. "
                "The transform was approved after the source summary had been read, so method "
                "results are exploratory/post hoc. See the generated analysis files."
            ),
        }
    ]
    # Apply the preregistered same-paper deduplication check over the entire frozen logbook list.
    for duplicate_id, entry in sorted(load_raw_verdicts().items()):
        if duplicate_id == LOGBOOK_ID or entry.get("orid") != ORID:
            continue
        if duplicate_id == "nmaher/repro-finite-width-neural-tangent-kernels-from-feynman-diagrams":
            review_rows.append(
                {
                    "case_key": "",
                    "selection_rank_sha256": "",
                    "selection_rank": "",
                    "status": "excluded_duplicate_without_source_artifact",
                    "logbook_id": duplicate_id,
                    "logbook_url": f"https://huggingface.co/spaces/{duplicate_id}",
                    "logbook_revision": str(entry.get("sha") or ""),
                    "claim_id": "",
                    "artifact_path": "",
                    "artifact_url": "",
                    "artifact_sha256": "",
                    "axis_name": "",
                    "axis_units": "",
                    "axis_values": "",
                    "declared_range": "",
                    "raw_observations_per_scale": "",
                    "measurement_definition": "",
                    "review_note": (
                        "Same frozen paper id as the source-eligible sweep, but its pinned README "
                        "has no scale values or source-linked measurement artifact. The smallest "
                        "Space id that meets the evidence criteria remains DineshAI/SOlPHMdSY3."
                    ),
                }
            )
        else:
            raise ValueError(f"unreviewed duplicate logbook for {ORID}: {duplicate_id}")
    review = pd.DataFrame(review_rows)
    return observations, review


def main() -> int:
    REAL_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    observations, review = extract()
    observations.to_csv(OBSERVATIONS, index=False, float_format="%.17g")
    review.to_csv(REVIEW, index=False)
    print(f"source-verified {len(observations):,} raw observations across 4 widths")
    print(f"wrote {OBSERVATIONS} and {REVIEW}; this extraction step ran no methods")
    print(f"deterministic rank: {review.iloc[0].selection_rank_sha256}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
