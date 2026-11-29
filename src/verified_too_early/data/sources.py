"""Pinned sources for the frozen ICML 2026 reproduction verdict data.

Every file is fetched at a fixed commit and checked against a SHA-256 digest, so the
analysis always runs on exactly the same bytes.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from verified_too_early.config import RAW_DATA_DIR


@dataclass(frozen=True)
class Source:
    """One file in a Hugging Face Hub repository at a pinned revision."""

    repo_id: str
    repo_type: str
    revision: str
    filename: str
    sha256: str
    local_subdir: str
    description: str

    @property
    def local_path(self) -> Path:
        """Where the file is stored under ``data/raw/``."""
        return RAW_DATA_DIR / self.local_subdir / self.filename

    @property
    def url(self) -> str:
        """Browser URL of the file at the pinned revision."""
        prefix = {"dataset": "datasets/", "space": "spaces/", "model": ""}[self.repo_type]
        return f"https://huggingface.co/{prefix}{self.repo_id}/blob/{self.revision}/{self.filename}"


#: Dataset commit titled "Final frozen verdicts snapshot at challenge close (2026-08-03)".
VERDICTS_REVISION = "f0c5a8b369d6d618ecc9fa060aa2e2f27f9e2602"

#: Last challenge Space commit before the freeze (2026-07-31). The claim lists and paper index
#: at this commit are byte-identical to the Space head as of 2026-11-30.
CHALLENGE_REVISION = "af8242936cba9a4dafc585ca79e818637ca47eb3"

VERDICTS = Source(
    repo_id="ICML-2026-agent-repro/verdicts",
    repo_type="dataset",
    revision=VERDICTS_REVISION,
    filename="verdicts_final.json",
    sha256="652f1c162462d7ad142ff32e2bd13d5853e21c639681ef416971776fdd33c526",
    local_subdir="verdicts",
    description="Per-logbook, per-claim verdicts from the logbook-judge Space, frozen at close.",
)

CLAIMS_LEGACY = Source(
    repo_id="ICML-2026-agent-repro/challenge",
    repo_type="space",
    revision=CHALLENGE_REVISION,
    filename="claims.json",
    sha256="6f0984c875e7bc9507a9d3cf738621d22db16bc4c244ed7ceab86d60ecd14e01",
    local_subdir="challenge",
    description="Per-paper claim lists (legacy); overridden by claims_anchored.json.",
)

CLAIMS_ANCHORED = Source(
    repo_id="ICML-2026-agent-repro/challenge",
    repo_type="space",
    revision=CHALLENGE_REVISION,
    filename="claims_anchored.json",
    sha256="7c0373fbbfb98b5acdc2c0ac122d9d81431bd6b42dda76fa36a91b49ec4b7825",
    local_subdir="challenge",
    description="Per-paper claim lists anchored to figures and tables; take precedence.",
)

PAPER_INDEX = Source(
    repo_id="ICML-2026-agent-repro/challenge",
    repo_type="space",
    revision=CHALLENGE_REVISION,
    filename="index.json",
    sha256="fdc3074ee5105da8b061146ecf78d927a4266a9841db16ba2b5c747b48727ee0",
    local_subdir="challenge",
    description="ICML 2026 paper metadata keyed by OpenReview id.",
)

ALL_SOURCES: tuple[Source, ...] = (VERDICTS, CLAIMS_LEGACY, CLAIMS_ANCHORED, PAPER_INDEX)
