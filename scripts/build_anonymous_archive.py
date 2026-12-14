"""Build a source-only archive and reject obvious author-identifying strings."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import zipfile
from pathlib import Path

from verified_too_early.config import ROOT

OUT = ROOT / "paper" / "anonymous_code.zip"
INCLUDE = ("src", "scripts", "tests", "docs/notes", "results/sim", "results/real")
EXCLUDE_PARTS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}


def identity_strings() -> list[tuple[str, str]]:
    strings = [("workspace path", str(ROOT)), ("home path", str(Path.home()))]
    for key in ("user.name", "user.email"):
        result = subprocess.run(
            ["git", "config", "--get", key], cwd=ROOT, capture_output=True, text=True, check=False
        )
        value = result.stdout.strip()
        if result.returncode == 0 and value:
            strings.append((key, value))
    return [(label, value.lower()) for label, value in strings if len(value) >= 4]


def files() -> list[Path]:
    selected: list[Path] = []
    for root_name in INCLUDE:
        root = ROOT / root_name
        for path in sorted(root.rglob("*")):
            if not path.is_file() or any(part in EXCLUDE_PARTS for part in path.parts):
                continue
            if path.suffix in {".pyc", ".png", ".pdf", ".svg"}:
                continue
            selected.append(path)
    for name in ("pyproject.toml", "uv.lock", "Makefile"):
        selected.append(ROOT / name)
    return selected


def anonymize(payload: bytes, needles: list[tuple[str, str]]) -> bytes:
    for label, needle in needles:
        replacement = {
            "user.name": b"Anonymous",
            "user.email": b"anonymous@example.invalid",
        }.get(label, b"[local-path-removed]")
        payload = re.sub(re.escape(needle.encode()), replacement, payload, flags=re.IGNORECASE)
    return payload


def build(check_only: bool = False) -> tuple[int, list[str]]:
    entries = files()
    violations: list[str] = []
    needles = identity_strings()
    if check_only:
        for path in entries:
            if not path.exists():
                continue
            content = anonymize(path.read_bytes(), needles).lower()
            violations.extend(
                f"{label} in {path.relative_to(ROOT)}"
                for label, needle in needles
                if needle.encode() in content
            )
        return len(entries), violations
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in entries:
            if path.exists():
                archive.writestr(
                    path.relative_to(ROOT).as_posix(),
                    anonymize(path.read_bytes(), needles),
                )
    with zipfile.ZipFile(OUT) as archive:
        for name in archive.namelist():
            content = archive.read(name).lower()
            violations.extend(
                f"{label} in {name}" for label, needle in needles if needle.encode() in content
            )
    if violations:
        OUT.unlink(missing_ok=True)
    return len(entries), violations


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="check source strings without writing")
    args = parser.parse_args()
    count, violations = build(args.check)
    if violations:
        print(f"anonymous archive check failed for identifying fields: {', '.join(violations)}")
        return 1
    if not args.check:
        print(f"wrote {OUT.relative_to(ROOT)} with {count} files")
    else:
        print(f"anonymity check passed for {count} source files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
