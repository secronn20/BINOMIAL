from ..distributions import REGISTRY, ValidationError
from .common import simulate


def simulate_continuous(name, *args, **kwargs):
    if name not in REGISTRY or REGISTRY[name].category != "continuous":
        raise ValidationError("Bukan distribusi kontinu.")
    return simulate(name, *args, **kwargs)
