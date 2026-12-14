"""Regenerate README.md from the files under results/.

Usage: uv run python scripts/make_readme.py
"""

from __future__ import annotations

import sys

from verified_too_early.readme import README_PATH, render


def main() -> int:
    README_PATH.write_text(render(), encoding="utf-8")
    print(f"wrote {README_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
