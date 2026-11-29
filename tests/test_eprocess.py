"""Tests for e-processes, including Monte Carlo checks of their guarantees under the null."""

import numpy as np
import pytest
from scipy import integrate

from verified_too_early.config import make_rng
from verified_too_early.stats import eprocess as ep
from verified_too_early.stats.decision import first_index_at_or_above, verification_times

ALPHA = 0.05
REPS = 4000
T = 400
STRATEGIES = ["constant", "agrapa", "prpl"]


def _bernoulli(p: float, key: int, reps: int = REPS, t: int = T) -> np.ndarray:
    return (make_rng(2, key).uniform(size=(reps, t)) < p).astype(float)


def _beta(mean: float, key: int, conc: float = 4.0) -> np.ndarray:
    return make_rng(3, key).beta(mean * conc, (1 - mean) * conc, size=(REPS, T))


def _all_log_wealth(x: np.ndarray, m0: float, binary: bool) -> dict[str, np.ndarray]:
    out = {s: ep.betting_log_wealth(x, m0, s, alpha=ALPHA) for s in STRATEGIES}  # type: ignore[arg-type]
    out["mixture"] = ep.mixture_log_wealth(x, m0)
    if binary:
        out["beta_mixture"] = ep.beta_mixture_log_wealth(x, m0)
    return out


def test_bets_are_predictable() -> None:
    x = make_rng(4).uniform(size=50)
    y = x.copy()
    y[30:] = 1 - y[30:]
    for s in STRATEGIES:
        a = ep.bets(x, 0.5, s)  # type: ignore[arg-type]
        b = ep.bets(y, 0.5, s)  # type: ignore[arg-type]
        assert np.array_equal(a[:31], b[:31]), s  # bet at step 31 uses only X_1..X_30


def test_bets_respect_cap() -> None:
    x = np.ones(100)
    for s in STRATEGIES:
        lam = ep.bets(x, 0.3, s)  # type: ignore[arg-type]
        assert np.min(lam) >= 0 and np.max(lam) <= ep.DEFAULT_TRUNC / 0.3 + 1e-12


def test_wealth_is_finite_at_extreme_data() -> None:
    for x in (np.zeros(200), np.ones(200)):
        for name, lw in _all_log_wealth(x[None, :], 0.5, binary=True).items():
            assert np.all(np.isfinite(lw)), name


def test_input_validation() -> None:
    with pytest.raises(ValueError):
        ep.betting_log_wealth(np.array([0.2, 1.3]), 0.5)
    with pytest.raises(ValueError):
        ep.beta_mixture_log_wealth(np.array([0.2, 1.0]), 0.5)
    with pytest.raises(ValueError):
        ep.bets(np.array([0.2]), 1.0, "agrapa")


def test_mixture_is_average_of_constant_bets() -> None:
    x = make_rng(5).uniform(size=(3, 60))
    grid = ep.DEFAULT_TRUNC / 0.4 * np.arange(1, 5) / 4
    manual = np.mean(
        [np.exp(ep.betting_log_wealth(x, 0.4, "constant", constant=g)) for g in grid], axis=0
    )
    assert np.allclose(np.exp(ep.mixture_log_wealth(x, 0.4, n_grid=4)), manual)


def test_beta_mixture_matches_numerical_integration() -> None:
    x = np.array([1, 0, 1, 1, 0, 1, 1, 1], dtype=float)
    p0, a, b = 0.4, 2.0, 3.0
    s, f = x.sum(), x.size - x.sum()

    def lik(q: float) -> float:
        return float(q**s * (1 - q) ** f)

    def prior(q: float) -> float:
        return float(q ** (a - 1) * (1 - q) ** (b - 1))

    num = integrate.quad(lambda q: lik(q) * prior(q), p0, 1)[0]
    den = integrate.quad(prior, p0, 1)[0]
    expected = num / den / lik(p0)
    got = np.exp(ep.beta_mixture_log_wealth(x, p0, a, b)[-1])
    assert got == pytest.approx(expected, rel=1e-8)


@pytest.mark.parametrize(
    ("label", "binary", "mean"),
    [("bernoulli_boundary", True, 0.5), ("bernoulli_interior", True, 0.45), ("beta", False, 0.5)],
)
def test_null_guarantees(label: str, binary: bool, mean: float) -> None:
    """Under H0: E[K_t] <= 1 at fixed t, and Ville: P(sup K >= 1/alpha) <= alpha."""
    key = {"bernoulli_boundary": 0, "bernoulli_interior": 1, "beta": 2}[label]
    x = _bernoulli(mean, key) if binary else _beta(mean, key)
    se_rate = np.sqrt(ALPHA * (1 - ALPHA) / REPS)
    for name, lw in _all_log_wealth(x, 0.5, binary).items():
        k_end = np.exp(lw[:, -1])
        assert k_end.mean() <= 1 + 4 * k_end.std(ddof=1) / np.sqrt(REPS), name
        crossed = np.isfinite(first_index_at_or_above(lw, ALPHA)).mean()
        assert crossed <= ALPHA + 3 * se_rate, (name, crossed)


def test_power_under_alternative() -> None:
    x = _bernoulli(0.6, 9, reps=500, t=2000)
    for name, lw in _all_log_wealth(x, 0.5, binary=True).items():
        power = np.isfinite(first_index_at_or_above(lw, ALPHA)).mean()
        assert power > 0.9, (name, power)


def test_verification_times_map_to_scale_steps() -> None:
    lw = np.array([[0.0, 0.0, 3.1, 3.5, 0.0, 0.0], [0.0] * 6])
    looks = [2, 4, 6]
    tau = verification_times(lw, looks, ALPHA)  # log(20) is about 3.0
    assert tau.tolist() == [2.0, np.inf]
