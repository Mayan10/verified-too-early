import pytest

from verified_too_early.data import claim_filter as cf


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Accuracy improves by 3 points", True),
        ("The method outperforms the baseline", True),
        ("Representations are disentangled", False),
    ],
)
def test_quantitative(text: str, expected: bool) -> None:
    assert cf.is_quantitative(text) is expected


@pytest.mark.parametrize(
    ("text", "pattern"),
    [
        ("Gains persist when scaling to bigger budgets", "explicit_scaling"),
        ("Larger models benefit more", "comparative_size"),
        ("The gap widens as the horizon grows", "growth"),
        ("Holds for the 7B model", "size_token"),
        ("Regret is O(sqrt(T))", "asymptotic"),
        ("The additive term is logarithmic in k", "asymptotic"),
    ],
)
def test_each_scale_pattern_fires(text: str, pattern: str) -> None:
    assert pattern in cf.scale_patterns(text)


def test_pattern_names_match_preregistered_rule() -> None:
    assert list(cf.SCALE_REFERENCING) == [
        "explicit_scaling",
        "comparative_size",
        "growth",
        "size_token",
        "asymptotic",
    ]


def test_combined_rule_requires_both_parts() -> None:
    assert cf.is_quantitative_scale_dependent("Error falls as a power law in data size")
    assert not cf.is_quantitative_scale_dependent("The method scales gracefully")
    assert not cf.is_quantitative_scale_dependent("Accuracy is 91% on CIFAR-10")


def test_scale_words_need_word_boundaries() -> None:
    assert not cf.is_scale_dependent("The escalation of conflicts")
