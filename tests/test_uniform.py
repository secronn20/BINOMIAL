import pytest

from backend.calculations.probability_calculator import calculate
from backend.distributions import ValidationError


@pytest.mark.parametrize("t,x,expected", [("le", -1, 0), ("le", 2.5, .25), ("le", 11, 1), ("ge", 2.5, .75)])
def test_cdf(t, x, expected):
    assert calculate("uniform", {"a": 0, "b": 10}, {"type": t, "x": x})["probability"] == pytest.approx(expected)


def test_bad_bounds():
    with pytest.raises(ValidationError):
        calculate("uniform", {"a": 3, "b": 3}, {"type": "le", "x": 3})
