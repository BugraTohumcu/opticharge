import pytest

from opticharge import config


def test_weight_schemes_sum_to_one():
    for name, w in config.WEIGHT_SCHEMES.items():
        assert set(w) == {"btw", "clo", "poi", "pop"}, name
        assert sum(w.values()) == pytest.approx(1.0, abs=0.001), name


def test_poi_keys_match():
    assert set(config.POI_TAGS) == set(config.POI_WEIGHTS)
