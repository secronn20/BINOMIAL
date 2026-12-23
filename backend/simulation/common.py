import numpy as np

from ..calculations.probability_calculator import calculate
from ..distributions import ValidationError, get_distribution
from ..distributions.base import to_number
from ..visualization.chart_generator import chart_data, selected_mask


def simulate(name, raw_params, raw_query, count, seed=None, max_count=100_000):
    dist = get_distribution(name)
    theory = calculate(name, raw_params, raw_query)
    p, query = theory["parameters"], theory["query"]
    count = to_number(count, "Jumlah percobaan", integer=True)
    if not 1 <= count <= max_count:
        raise ValidationError(f"Jumlah percobaan harus 1 sampai {max_count:,}.")
    if seed in (None, ""):
        seed = int(np.random.SeedSequence().entropy % 2**31)
    seed = to_number(seed, "Seed", integer=True)
    if not 0 <= seed < 2**53:
        raise ValidationError("Seed harus bilangan bulat nonnegatif.")
    rng = np.random.default_rng(seed)
    samples = dist.sample(rng, p, count)
    hits = selected_mask(samples, query) if dist.category == "discrete" else _in_interval(samples, query)
    empirical = float(np.mean(hits))
    return {
        "distribution": name, "name": dist.name, "category": dist.category, "parameters": p, "query": query,
        "count": count, "seed": seed, "target": theory["target"],
        "samples": samples.tolist(), "hits": hits.astype(int).tolist(),
        "theoretical": theory["probability"], "empirical": empirical,
        "difference": abs(theory["probability"] - empirical),
        "mean": float(np.mean(samples)), "variance": float(np.var(samples)), "std": float(np.std(samples)),
        "theory_mean": theory["mean"], "theory_variance": theory["variance"],
        "chart": chart_data(dist, p, query),
    }


def _in_interval(samples, query):
    if query["type"] == "between":
        return (samples >= query["lower"]) & (samples <= query["upper"])
    return samples <= query["x"] if query["type"] == "le" else samples >= query["x"]
