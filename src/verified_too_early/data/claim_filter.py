"""Pre-registered, text-only screen for quantitative, scale-dependent claims.

The rule is defined in docs/DECISIONS.md ("Pre-registered claim filter", 2026-11-30) and was
fixed before any claim-level outcome was tabulated against it. It looks only at the claim text.
Changing a pattern here changes a pre-registered rule and must be logged in DECISIONS.md.
"""

from __future__ import annotations

import re
from typing import Final

_FLAGS = re.IGNORECASE

QUANT_WORDS: Final[tuple[str, ...]] = (
    "outperform",
    "improv",
    "better",
    "worse",
    "higher",
    "lower",
    "faster",
    "slower",
    "reduc",
    "increas",
    "decreas",
    "exceed",
    "surpass",
    "accuracy",
    "error",
    "loss",
    "speedup",
    "gain",
    "rate",
    "bound",
    "complexity",
    "regret",
)

QUANTITATIVE: Final[tuple[re.Pattern[str], ...]] = (
    re.compile(r"\d"),
    re.compile("|".join(QUANT_WORDS), _FLAGS),
)

_SCALE_OBJECTS = (
    r"models?|networks?|datasets?|data|batch(?:es)?|budgets?|context|parameters|compute|layers"
)

SCALE_REFERENCING: Final[dict[str, re.Pattern[str]]] = {
    "explicit_scaling": re.compile(r"\bscal(?:e|es|ed|ing)\b", _FLAGS),
    "comparative_size": re.compile(
        rf"\b(?:larger|smaller|bigger|deeper|wider|more)\s+(?:{_SCALE_OBJECTS})\b", _FLAGS
    ),
    "growth": re.compile(
        r"\bas\s+\S+(?:\s+\S+)?\s+(?:grows|increases|decreases)\b"
        r"|\bwith\s+(?:increasing|growing)\b|\bgrows\b|\bgrowth\b",
        _FLAGS,
    ),
    "size_token": re.compile(
        r"\b\d+(?:\.\d+)?\s?[BMKT]\b|\b(?:billion|million|parameters|tokens|flops)\b", _FLAGS
    ),
    "asymptotic": re.compile(
        r"\basymptotic|\bpower[- ]law\b|\bpolylog|\bsublinear|\bsuperlinear"
        r"|\b(?:linear|quadratic|exponential)\s+in\b|\blogarithmic"
        r"|\blog\(|\bO\(|Õ\(|Θ\(",
        _FLAGS,
    ),
}


def is_quantitative(text: str) -> bool:
    """True if the claim text contains a digit or a quantitative comparison word."""
    return any(p.search(text) for p in QUANTITATIVE)


def scale_patterns(text: str) -> list[str]:
    """Names of the scale-referencing patterns that match the claim text."""
    return [name for name, p in SCALE_REFERENCING.items() if p.search(text)]


def is_scale_dependent(text: str) -> bool:
    """True if the claim text references a scale axis or scaling behaviour."""
    return bool(scale_patterns(text))


def is_quantitative_scale_dependent(text: str) -> bool:
    """The pre-registered selection: quantitative and scale-referencing."""
    return is_quantitative(text) and is_scale_dependent(text)
