import math

import pytest

from backend.calculations.probability_calculator import calculate
from backend.visualization.chart_generator import chart_data
from backend.distributions import REGISTRY


def test_erlang_closed_form():
    r = calculate("gamma", {"alpha": 2, "theta": 3}, {"type": "le", "x": 6})
    assert r["probability"] == pytest.approx(1 - math.exp(-2) * (1 + 2))


def test_infinite_density_is_json_safe():
    data = chart_data(REGISTRY["gamma"], {"alpha": 0.5, "theta": 1})
    assert data["y"][0] is None
