import pytest

from backend.calculations.probability_calculator import calculate
from backend.distributions import ValidationError


def test_polynomial_case():
    # Beta(2,2): F(x) = 3x^2 - 2x^3
    r = calculate("beta", {"alpha": 2, "beta": 2}, {"type": "le", "x": .3})
    assert r["probability"] == pytest.approx(3 * .09 - 2 * .027)


def test_bounds():
    with pytest.raises(ValidationError):
        calculate("beta", {"alpha": 2, "beta": 2}, {"type": "le", "x": 1.2})
