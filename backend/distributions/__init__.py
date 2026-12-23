from .base import ValidationError
from .beta import Beta
from .binomial import Binomial
from .gamma import Gamma
from .geometric import Geometric
from .hypergeometric import Hypergeometric
from .normal import Normal
from .poisson import Poisson
from .uniform import Uniform

REGISTRY = {d.id: d for d in (Binomial(), Hypergeometric(), Geometric(), Poisson(),
                              Normal(), Uniform(), Gamma(), Beta())}


def get_distribution(name):
    if name not in REGISTRY:
        raise ValidationError(f"Distribusi '{name}' tidak dikenal.")
    return REGISTRY[name]
