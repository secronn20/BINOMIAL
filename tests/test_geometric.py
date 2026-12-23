import pytest

from backend.calculations.probability_calculator import calculate
from backend.distributions import ValidationError


def test_formulae():
    p = {"p": 0.2}
    assert calculate("geometric", p, {"type": "eq", "x": 3})["probability"] == pytest.approx(0.8**2 * 0.2)
    assert calculate("geometric", p, {"type": "le", "x": 30})["probability"] == pytest.approx(1 - 0.8**30)
    assert calculate("geometric", p, {"type": "gt", "x": 30})["probability"] == pytest.approx(0.8**30)
    assert calculate("geometric", p, {"type": "lt", "x": 1})["probability"] == 0


def test_p_zero_invalid():
    with pytest.raises(ValidationError):
        calculate("geometric", {"p": 0}, {"type": "eq", "x": 1})
