import numpy as np
import pytest
from scipy import stats

from verified_too_early.config import make_rng
from verified_too_early.stats import sequential as seq

# One-sided alpha = 0.025 constants; these agree with the two-sided 0.05 tables for Pocock and
# O'Brien-Fleming designs (Jennison and Turnbull, 2000, Table 2.1) to the digits shown.
POCOCK = {2: 2.178, 5: 2.413, 10: 2.555}
OBF = {2: 1.977, 5: 2.040, 10: 2.087}


def test_single_look_is_fixed_sample_test() -> None:
    for kind in ("pocock", "obf"):
        b = seq.group_sequential_boundaries(1, 0.05, kind)
        assert b[0] == pytest.approx(stats.norm.isf(0.05), abs=1e-4)


@pytest.mark.parametrize("n_looks", [2, 5, 10])
def test_group_sequential_constants_match_tables(n_looks: int) -> None:
    pocock = seq.group_sequential_boundaries(n_looks, 0.025, "pocock")
    obf = seq.group_sequential_boundaries(n_looks, 0.025, "obf")
    assert pocock[0] == pytest.approx(POCOCK[n_looks], abs=0.005)
    assert obf[-1] == pytest.approx(OBF[n_looks], abs=0.005)
    assert np.allclose(pocock, pocock[0])
    assert np.all(np.diff(obf) < 0)


def test_first_crossing() -> None:
    hits = np.array([[False, True, True], [False, False, False]])
    assert seq.first_crossing(hits).tolist() == [2.0, np.inf]


def test_look_statistics_match_numpy() -> None:
    x = make_rng(0).uniform(size=(3, 20))
    mean, sd, n = seq.look_statistics(x, [5, 20])
    assert np.allclose(mean[:, 0], x[:, :5].mean(axis=1))
    assert np.allclose(sd[:, 1], x.std(axis=1, ddof=1))
    assert n[0].tolist() == [5.0, 20.0]


def test_looks_out_of_range() -> None:
    with pytest.raises(ValueError):
        seq.look_statistics(np.zeros((2, 5)), [0, 5])


METHOD_KEYS = {"peeking": 0, "bonferroni": 1, "pocock": 2, "obf": 3}


def _null_type1(method: str, reps: int = 4000) -> float:
    """Monte Carlo type I error over 20 looks of 25 Bernoulli(0.5) observations each."""
    looks = np.arange(1, 21) * 25
    x = (make_rng(1, METHOD_KEYS[method]).uniform(size=(reps, looks[-1])) < 0.5).astype(float)
    alpha = 0.05
    if method == "peeking":
        tau = seq.peeking_times(x, looks, 0.5, alpha, test="binomial")
    elif method == "bonferroni":
        tau = seq.bonferroni_times(x, looks, 0.5, alpha, test="binomial")
    else:
        b = seq.group_sequential_boundaries(looks.size, alpha, method)  # type: ignore[arg-type]
        tau = seq.group_sequential_times(x, looks, 0.5, b, null_sd=0.5)
    return float(np.isfinite(tau).mean())


def test_peeking_inflates_type_one_error() -> None:
    assert _null_type1("peeking") > 0.10


@pytest.mark.parametrize("method", ["bonferroni", "pocock", "obf"])
def test_corrected_procedures_control_type_one_error(method: str) -> None:
    # 4000 replicates: standard error about 0.0035 at 0.05; allow three standard errors.
    assert _null_type1(method) <= 0.05 + 3 * np.sqrt(0.05 * 0.95 / 4000)
