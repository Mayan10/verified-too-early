"""Audit the frozen verdict data and write results/data_audit.json.

Usage: uv run python scripts/data_audit.py   (run `make data` first)
"""

from __future__ import annotations

import json
import sys

from verified_too_early import __version__
from verified_too_early.config import DATA_DIR, RESULTS_DIR, ROOT
from verified_too_early.data import load, sources
from verified_too_early.data.audit import build_audit, render_hand_check, render_markdown
from verified_too_early.data.validate import assert_valid, validate_raw

OUTPUT = RESULTS_DIR / "data_audit.json"
SUMMARY = ROOT / "docs" / "notes" / "data_audit_summary.md"
HAND_CHECK = DATA_DIR / "cache" / "filter_hand_check.md"
HAND_CHECK_KEY = DATA_DIR / "cache" / "filter_hand_check_key.json"


def main() -> int:
    raw = load.load_raw_verdicts()
    papers = load.load_paper_index()
    checks = validate_raw(raw, known_orids=set(papers.index))
    assert_valid(checks)
    claims, logbooks = load.build_tables(raw, load.load_claim_lists())
    audit = {
        "generated_by": "scripts/data_audit.py",
        "package_version": __version__,
        "sources": [
            {
                "repo_id": s.repo_id,
                "repo_type": s.repo_type,
                "revision": s.revision,
                "filename": s.filename,
                "sha256": s.sha256,
                "url": s.url,
            }
            for s in sources.ALL_SOURCES
        ],
        **build_audit(raw, claims, logbooks, papers, checks),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(audit, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    SUMMARY.write_text(render_markdown(audit), encoding="utf-8")
    HAND_CHECK.parent.mkdir(parents=True, exist_ok=True)
    hand_check, hand_check_key = render_hand_check(audit, claims)
    HAND_CHECK.write_text(hand_check, encoding="utf-8")
    HAND_CHECK_KEY.write_text(hand_check_key, encoding="utf-8")
    print(f"wrote {OUTPUT}")
    print(f"wrote {SUMMARY}")
    print(f"wrote {HAND_CHECK} (not committed)")
    print(f"wrote {HAND_CHECK_KEY} (private mapping, not committed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
