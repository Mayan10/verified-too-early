import numpy as np
import pytest

from verified_too_early import metrics

INF = np.inf


def test_cumulative_curve() -> None:
    tau = np.array([1, 2, 2, INF])
    assert metrics.cumulative_curve(tau, 3).tolist() == [0.25, 0.75, 0.75]


def test_summarize_fade_cell() -> None:
    # claim holds at steps 1-2, fails at step 3 (the largest)
    h = np.array([True, True, False])
    tau = np.array([1, 3, INF, INF])
    s = metrics.summarize(tau, h)
    assert s["verified"] == 0.5
    assert s["pvr_S"] == 0.5
    assert s["stale"] == 0.25  # the replicate verified at step 3, where the claim fails
    assert s["p_never"] == 0.5
    assert s["tau_median"] == 2.0
    assert s["verified_lo"] < 0.5 < s["verified_hi"]


def test_summarize_true_claim_has_no_pvr() -> None:
    s = metrics.summarize(np.array([2.0, INF]), np.array([True, True]))
    assert s["pvr_S"] == 0.0
    assert s["verified"] == 0.5


def test_survival_table() -> None:
    taus = [np.array([1, 1, INF]), np.array([1, 2])]
    table = metrics.survival_table(taus, [False, True], 2)
    first = table.iloc[0]
    assert first["n_verified_at"] == 3
    assert first["surv_exact"] == pytest.approx(1 / 3)
    second = table.iloc[1]
    assert second["surv_exact"] == 1.0
    assert second["surv_cum"] == pytest.approx(2 / 4)
    assert second["pvr"] == pytest.approx(2 / 5)
