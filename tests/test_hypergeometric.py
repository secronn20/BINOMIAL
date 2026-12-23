import math

import pytest

from backend.calculations.probability_calculator import calculate
from backend.distributions import ValidationError

P = {"N": 50, "K": 12, "n": 10}


def manual(k):
    return math.comb(12, k) * math.comb(38, 10 - k) / math.comb(50, 10)


def test_exact_and_cumulative():
    assert calculate("hypergeometric", P, {"type": "eq", "x": 3})["probability"] == pytest.approx(manual(3))
    assert calculate("hypergeometric", P, {"type": "le", "x": 3})["probability"] == pytest.approx(
        sum(map(manual, range(4))))


def test_support():
    with pytest.raises(ValidationError):
        calculate("hypergeometric", {"N": 10, "K": 8, "n": 5}, {"type": "eq", "x": 2})
    with pytest.raises(ValidationError):
        calculate("hypergeometric", {"N": 10, "K": 11, "n": 5}, {"type": "eq", "x": 2})
