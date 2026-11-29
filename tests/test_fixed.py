import numpy as np
import pytest
from scipy import stats

from verified_too_early.stats import fixed


def test_binomial_pvalue_matches_scipy_binomtest() -> None:
    for k, n, p0 in [(7, 10, 0.5), (0, 5, 0.3), (12, 12, 0.9)]:
        ref = stats.binomtest(k, n, p0, alternative="greater").pvalue
        assert fixed.binomial_pvalue(k, n, p0) == pytest.approx(ref)


def test_t_pvalue_matches_scipy_ttest() -> None:
    x = np.random.default_rng(0).uniform(size=30)
    ref = stats.ttest_1samp(x, 0.45, alternative="greater").pvalue
    got = fixed.t_pvalue(x.mean(), x.std(ddof=1), x.size, 0.45)
    assert got == pytest.approx(ref)


def test_t_pvalue_degenerate_cases() -> None:
    assert fixed.t_pvalue(0.9, 0.0, 1, 0.5) == 1.0
    assert fixed.t_pvalue(0.9, 0.0, 5, 0.5) == 0.0
    assert fixed.t_pvalue(0.5, 0.0, 5, 0.5) == 1.0


def test_wilson_known_value() -> None:
    lo, hi = fixed.wilson_interval(0, 10)
    assert lo == 0.0
    z2 = stats.norm.isf(0.025) ** 2
    assert hi == pytest.approx(z2 / (10 + z2))


def test_wilson_is_vectorised_and_ordered() -> None:
    ci = fixed.wilson_interval(np.array([1, 5, 9]), np.array([10, 10, 10]))
    assert ci.shape == (3, 2)
    assert np.all(ci[:, 0] <= np.array([0.1, 0.5, 0.9]))
    assert np.all(ci[:, 1] >= np.array([0.1, 0.5, 0.9]))


def test_t_interval_contains_mean() -> None:
    x = np.linspace(0, 1, 11)
    lo, hi = fixed.t_interval(x)
    assert lo < 0.5 < hi
