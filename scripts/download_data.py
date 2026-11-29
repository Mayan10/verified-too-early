"""Fetch the pinned verdict data into data/raw/ and verify checksums.

Usage: uv run python scripts/download_data.py [--force]
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path

from huggingface_hub import hf_hub_download

from verified_too_early.data.sources import ALL_SOURCES, Source


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(source: Source, force: bool) -> None:
    target = source.local_path
    if target.exists() and not force and sha256_of(target) == source.sha256:
        print(f"ok (cached)  {target}")
        return
    cached = hf_hub_download(
        repo_id=source.repo_id,
        filename=source.filename,
        repo_type=source.repo_type,
        revision=source.revision,
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(cached, target)
    actual = sha256_of(target)
    if actual != source.sha256:
        target.unlink()
        raise RuntimeError(
            f"checksum mismatch for {source.repo_id}/{source.filename}: "
            f"expected {source.sha256}, got {actual}"
        )
    print(f"ok (fetched) {target}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="re-download even if cached")
    args = parser.parse_args()
    for source in ALL_SOURCES:
        fetch(source, args.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
