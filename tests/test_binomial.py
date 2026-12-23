import math

import pytest

from backend.calculations.probability_calculator import calculate
from backend.distributions import ValidationError

P = {"n": 20, "p": 0.1}


def manual(k):
    return math.comb(20, k) * 0.1**k * 0.9**(20 - k)


@pytest.mark.parametrize("t,ks", [("eq", [2]), ("lt", [0, 1]), ("le", [0, 1, 2]),
                                  ("gt", range(3, 21)), ("ge", range(2, 21))])
def test_types(t, ks):
    got = calculate("binomial", P, {"type": t, "x": 2})["probability"]
    assert got == pytest.approx(sum(map(manual, ks)), rel=1e-10)


def test_spec_example_and_between():
    assert round(calculate("binomial", P, {"type": "eq", "x": 2})["probability"], 4) == 0.2852
    got = calculate("binomial", P, {"type": "between", "lower": 1, "upper": 4})["probability"]
    assert got == pytest.approx(sum(map(manual, range(1, 5))))


@pytest.mark.parametrize("params,x", [({"n": 0, "p": .5}, 0), ({"n": 5, "p": 1.2}, 1),
                                      ({"n": 5.5, "p": .5}, 1), ({"n": 5, "p": .5}, 6),
                                      ({"n": 5, "p": .5}, 1.5), ({"n": 5, "p": "nan"}, 1)])
def test_invalid(params, x):
    with pytest.raises(ValidationError):
        calculate("binomial", params, {"type": "eq", "x": x})


def test_large_n_no_overflow():
    r = calculate("binomial", {"n": 1_000_000, "p": 0.5}, {"type": "eq", "x": 500_000})
    assert 0 < r["probability"] < 0.001
