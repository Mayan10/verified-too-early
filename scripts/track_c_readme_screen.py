"""Exploratory triage of cached README text; never treats a keyword hit as eligible."""

from __future__ import annotations

import argparse
import hashlib
import re
import sys

import pandas as pd

from verified_too_early.config import DATA_DIR, REAL_RESULTS_DIR

MANIFEST = REAL_RESULTS_DIR / "track_c_logbook_manifest.csv"
CACHE = DATA_DIR / "cache" / "track_c_readmes" / "pinned-readmes"
OUT = REAL_RESULTS_DIR / "track_c_readme_screen.csv"
AXIS_TERMS = re.compile(
    r"\b(scale|scaling|model size|dataset size|training data|tokens|parameters|"
    r"batch size|compute|epochs?|steps|checkpoints?)\b",
    re.IGNORECASE,
)
ARTIFACT_LINKS = re.compile(
    r"\]\(([^)]+\.(?:csv|json|parquet|xlsx?|pdf|png|zip|txt|log|md)(?:#[^)]*)?)\)",
    re.IGNORECASE,
)
NUMBERS = re.compile(r"(?<![A-Za-z])\d+(?:[.,]\d+)?")


def screen(
    show_readmes: bool = False,
    show_excerpts: bool = False,
    repo_pattern: str = "",
) -> pd.DataFrame:
    manifest = pd.read_csv(MANIFEST)
    public = manifest[manifest.status == "available"]
    rows: list[dict[str, object]] = []
    for item in public.itertuples(index=False):
        key = hashlib.sha256(f"{item.logbook_id}@{item.revision}".encode()).hexdigest()
        path = CACHE / f"{key}.md"
        if not path.exists():
            raise FileNotFoundError(f"cached README missing for {item.logbook_id}")
        payload = path.read_bytes()
        if hashlib.sha256(payload).hexdigest() != item.readme_sha256:
            raise ValueError(f"cached README hash mismatch for {item.logbook_id}")
        text = payload.decode("utf-8", errors="replace")
        terms = sorted({match.group(0).lower() for match in AXIS_TERMS.finditer(text)})
        links = ARTIFACT_LINKS.findall(text)
        values = sorted(set(NUMBERS.findall(text)))
        numeric_table_rows = sum(
            "|" in line and len(NUMBERS.findall(line)) >= 2 for line in text.splitlines()
        )
        candidate = bool(terms and len(values) >= 3 and (links or numeric_table_rows >= 3))
        rows.append(
            {
                "logbook_id": item.logbook_id,
                "revision": item.revision,
                "readme_sha256": item.readme_sha256,
                "axis_terms": ",".join(terms),
                "n_distinct_numeric_tokens": len(values),
                "artifact_links": ",".join(links),
                "n_artifact_links": len(links),
                "numeric_table_rows": numeric_table_rows,
                "triage_candidate": candidate,
                "triage_reason": (
                    "README has scale language and either artifact links or numeric tables; "
                    "manual review required"
                    if candidate
                    else "README text triage did not flag a potential sweep; "
                    "not an eligibility decision"
                ),
            }
        )
    result = pd.DataFrame(rows).sort_values("logbook_id")
    REAL_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUT, index=False)
    print(
        f"triaged {len(result):,} public README files; "
        f"{int(result.triage_candidate.sum()):,} need manual artifact review"
    )
    if result.triage_candidate.any():
        print(
            result.loc[
                result.triage_candidate,
                ["logbook_id", "axis_terms", "n_artifact_links", "numeric_table_rows"],
            ].to_string(index=False, max_colwidth=60)
        )
        if show_readmes or show_excerpts:
            selected = result[result.triage_candidate]
            if repo_pattern:
                selected = selected[selected.logbook_id.str.contains(repo_pattern, regex=False)]
            for item in selected.itertuples(index=False):
                key = hashlib.sha256(f"{item.logbook_id}@{item.revision}".encode()).hexdigest()
                readme_text = (CACHE / f"{key}.md").read_bytes().decode("utf-8", errors="replace")
                if show_readmes:
                    excerpt = readme_text[:6000]
                else:
                    selected_lines = []
                    for line in readme_text.splitlines():
                        if (
                            line.lstrip().startswith("#")
                            or ("|" in line and len(NUMBERS.findall(line)) >= 2)
                            or (AXIS_TERMS.search(line) and len(line) < 180)
                        ):
                            selected_lines.append(line[:180])
                    excerpt = "\n".join(selected_lines[:25])
                print(f"\n--- README review {item.logbook_id} @ {item.revision} ---\n{excerpt}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--show-readmes", action="store_true")
    parser.add_argument("--show-excerpts", action="store_true")
    parser.add_argument("--repo-pattern", default="")
    args = parser.parse_args()
    screen(args.show_readmes, args.show_excerpts, args.repo_pattern)
    sys.exit(0)
