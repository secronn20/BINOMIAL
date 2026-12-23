import math

import pytest

from backend.calculations.probability_calculator import calculate


def test_one_sigma_and_point():
    r = calculate("normal", {"mu": 70, "sigma": 10}, {"type": "between", "lower": 60, "upper": 80})
    assert r["probability"] == pytest.approx(math.erf(1 / math.sqrt(2)))


def test_far_tail_keeps_precision():
    r = calculate("normal", {"mu": 0, "sigma": 1}, {"type": "between", "lower": 9, "upper": 10})
    assert 1e-20 < r["probability"] < 2e-19
