import numpy as np

from verified_too_early.config import make_rng
from verified_too_early.sim import settings
from verified_too_early.sim.methods import methods_for, verification_steps
from verified_too_early.sim.runner import Results, run_cell, survival_frame


def test_design_has_expected_cells() -> None:
    cells = settings.all_cells()
    counts: dict[str, int] = {}
    for c in cells:
        counts[c.setting] = counts.get(c.setting, 0) + 1
    assert counts == {
        "no_effect": 1,
        "true": 2,
        "fade": 20,
        "late": 3,
        "noise_growth": 2,
        "misdeclared_range": 4,
    }


def test_fade_truth_matches_design_rule() -> None:
    for c in settings.all_cells():
        if c.setting == "fade":
            expected = c.params["rate"] * (settings.N_STEPS - c.params["onset"]) < c.params["delta"]
            assert bool(c.holds()[-1]) == expected, c.label()


def test_misdeclared_range_matches_exact_clipped_mean() -> None:
    eps = 0.2
    cell = settings.Cell("misdeclared_range", 0, 20_000, {"eps": eps}, ("bounded",))
    x = settings.generate(cell, "bounded", make_rng(0))
    assert np.min(x) >= 0 and np.max(x) <= 1
    exact = settings.clipped_mean(eps)
    assert exact > settings.M0
    se = x.std() / np.sqrt(x.size)
    assert abs(x.mean() - exact) < 4 * se
    assert settings.clipped_mean(0.0) == settings.M0


def test_generated_shapes_and_ranges() -> None:
    cell = settings.Cell("fade", 0, 7, {"delta": 0.1, "rate": 0.02, "onset": 5})
    for fam in cell.families:
        x = settings.generate(cell, fam, make_rng(1))
        assert x.shape == (7, settings.N_STEPS * settings.N_PER_STEP)
        assert np.min(x) >= 0 and np.max(x) <= 1


def test_every_method_runs_on_both_families() -> None:
    cell = settings.Cell("true", 0, 50, {"delta": 0.1})
    for fam in cell.families:
        taus = verification_steps(settings.generate(cell, fam, make_rng(2)), fam, 0.05)
        assert set(taus) == set(methods_for(fam))
        for tau in taus.values():
            finite = tau[np.isfinite(tau)]
            assert np.all((finite >= 1) & (finite <= settings.N_STEPS))


def test_run_cell_is_deterministic() -> None:
    cell = settings.Cell("fade", 0, 40, {"delta": 0.1, "rate": 0.02, "onset": 5})
    a, b = Results(), Results()
    run_cell(cell, "binary", a)
    run_cell(cell, "binary", b)
    assert a.metrics == b.metrics
    assert survival_frame(a).equals(survival_frame(b))
