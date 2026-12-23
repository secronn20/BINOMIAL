import math

import pytest

from backend.calculations.probability_calculator import calculate


def test_exact_and_tail():
    f = lambda k: math.exp(-4) * 4**k / math.factorial(k)
    assert calculate("poisson", {"lam": 4}, {"type": "eq", "x": 2})["probability"] == pytest.approx(f(2))
    assert calculate("poisson", {"lam": 4}, {"type": "ge", "x": 3})["probability"] == pytest.approx(
        1 - f(0) - f(1) - f(2))


def test_large_lambda():
    r = calculate("poisson", {"lam": 10000}, {"type": "eq", "x": 10000})
    assert r["probability"] == pytest.approx(1 / math.sqrt(2 * math.pi * 10000), rel=1e-3)
