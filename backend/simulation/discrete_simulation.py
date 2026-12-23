from ..distributions import REGISTRY, ValidationError
from .common import simulate


def simulate_discrete(name, *args, **kwargs):
    if name not in REGISTRY or REGISTRY[name].category != "discrete":
        raise ValidationError("Bukan distribusi diskrit.")
    return simulate(name, *args, **kwargs)
