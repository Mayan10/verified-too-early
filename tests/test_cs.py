import numpy as np
import pytest

from verified_too_early.config import make_rng
from verified_too_early.stats import cs

ALPHA = 0.05


def _beta(mean: float, reps: int, t: int, key: int, conc: float = 4.0) -> np.ndarray:
    return make_rng(6, key).beta(mean * conc, (1 - mean) * conc, size=(reps, t))


def test_hoeffding_time_uniform_coverage() -> None:
    reps = 4000
    x = _beta(0.3, reps, 500, 0)
    seq = cs.hoeffding_cs(x, ALPHA)
    miss = (~seq.contains(0.3)).any(axis=-1).mean()
    assert miss <= ALPHA + 3 * np.sqrt(ALPHA * (1 - ALPHA) / reps)


def test_betting_time_uniform_coverage_at_true_mean() -> None:
    # The true mean is excluded at some t exactly when the hedged capital at mu crosses 1/alpha.
    reps = 4000
    for key, mu in enumerate([0.2, 0.5]):
        x = _beta(mu, reps, 400, 10 + key)
        lc = cs.hedged_log_capital(x, mu, ALPHA)
        miss = (lc >= np.log(1 / ALPHA)).any(axis=-1).mean()
        assert miss <= ALPHA + 3 * np.sqrt(ALPHA * (1 - ALPHA) / reps), mu


def test_betting_cs_brackets_mean_and_shrinks() -> None:
    x = _beta(0.4, 1, 2000, 20)[0]
    seq = cs.betting_cs(x, ALPHA).intersected()
    assert seq.lower[-1] < x.mean() < seq.upper[-1]
    width = seq.upper - seq.lower
    assert width[-1] < width[99] < width[9]
    assert np.all(np.diff(width) <= 1e-12)


def test_betting_tighter_than_hoeffding_for_low_variance_data() -> None:
    widths = []
    for key in range(20):
        x = _beta(0.4, 1, 1000, 30 + key, conc=40.0)[0]
        b = cs.betting_cs(x, ALPHA).intersected()
        h = cs.hoeffding_cs(x, ALPHA).intersected()
        widths.append((b.upper[-1] - b.lower[-1], h.upper[-1] - h.lower[-1]))
    w = np.array(widths)
    assert w[:, 0].mean() < w[:, 1].mean()


def test_intersection_is_nested() -> None:
    x = _beta(0.5, 1, 300, 40)[0]
    seq = cs.hoeffding_cs(x).intersected()
    assert np.all(np.diff(seq.lower) >= 0) and np.all(np.diff(seq.upper) <= 0)


def test_scale_local_tracks_changing_mean() -> None:
    rng = make_rng(7)
    means = [0.7, 0.3]
    x = np.concatenate([rng.beta(m * 4, (1 - m) * 4, size=800) for m in means])
    looks = [800, 1600]
    local = cs.scale_local_cs(x, looks, ALPHA)
    for seq, m in zip(local, means, strict=True):
        assert seq.contains(m)[-1]
    pooled = cs.betting_cs(x, ALPHA).intersected()
    assert not pooled.contains(0.3)[-1]


def test_scale_local_alpha_weights_validated() -> None:
    x = np.full(20, 0.5)
    with pytest.raises(ValueError):
        cs.scale_local_cs(x, [10, 20], alpha_weights=[0.7, 0.7])
    with pytest.raises(ValueError):
        cs.scale_local_cs(x, [10, 20], alpha_weights=[1.0])
