"""Summarise the commit history of the verdicts dataset into results/verdict_history.json.

The judge rewrote verdicts.json each time it judged a new or updated logbook, so the history
may let verdicts be ordered in time beyond the single judged_at per logbook in the final
snapshot. This script records commit metadata only; it downloads no snapshots.

Usage: uv run python scripts/verdict_history.py   (needs network access)
"""

from __future__ import annotations

import json
import sys
from collections import Counter

from huggingface_hub import HfApi

from verified_too_early.config import RESULTS_DIR
from verified_too_early.data.sources import VERDICTS

OUTPUT = RESULTS_DIR / "verdict_history.json"


def main() -> int:
    commits = HfApi().list_repo_commits(
        VERDICTS.repo_id, repo_type=VERDICTS.repo_type, revision=VERDICTS.revision
    )
    commits = sorted(commits, key=lambda c: c.created_at)
    per_day = Counter(c.created_at.date().isoformat() for c in commits)
    titles = Counter(c.title for c in commits)
    summary = {
        "generated_by": "scripts/verdict_history.py",
        "repo_id": VERDICTS.repo_id,
        "up_to_revision": VERDICTS.revision,
        "n_commits": len(commits),
        "first_commit": {"id": commits[0].commit_id, "at": commits[0].created_at.isoformat()},
        "last_commit": {"id": commits[-1].commit_id, "at": commits[-1].created_at.isoformat()},
        "commits_per_day": dict(sorted(per_day.items())),
        "commit_titles": dict(titles.most_common()),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
