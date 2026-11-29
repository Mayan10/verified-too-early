from pathlib import Path

import numpy as np
import pytest

from verified_too_early import config


def test_paths_are_under_root() -> None:
    for path in (
        config.DATA_DIR,
        config.RAW_DATA_DIR,
        config.RESULTS_DIR,
        config.SIM_RESULTS_DIR,
        config.REAL_RESULTS_DIR,
        config.FIGURES_DIR,
    ):
        assert isinstance(path, Path)
        assert path.is_relative_to(config.ROOT)


def test_root_contains_pyproject() -> None:
    assert (config.ROOT / "pyproject.toml").is_file()


def test_make_rng_is_deterministic() -> None:
    a = config.make_rng(1, 2).standard_normal(5)
    b = config.make_rng(1, 2).standard_normal(5)
    np.testing.assert_array_equal(a, b)


def test_make_rng_keys_give_distinct_streams() -> None:
    a = config.make_rng(1, 2).standard_normal(5)
    b = config.make_rng(1, 3).standard_normal(5)
    assert not np.array_equal(a, b)


def test_make_rng_rejects_negative_keys() -> None:
    with pytest.raises(ValueError):
        config.make_rng(-1)
