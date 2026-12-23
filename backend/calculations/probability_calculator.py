from ..distributions import ValidationError, get_distribution
from .formula_generator import CONTINUOUS_TYPES, DISCRETE_TYPES, formulas, target_latex
from .step_solver import build_steps, interpretation, solve_continuous, solve_discrete


def parse_query(dist, p, raw):
    if not isinstance(raw, dict):
        raise ValidationError("query harus berupa objek JSON.")
    types = DISCRETE_TYPES if dist.category == "discrete" else CONTINUOUS_TYPES
    t = raw.get("type")
    if dist.category == "continuous":
        t = {"lt": "le", "gt": "ge"}.get(t, t)  # sama untuk variabel kontinu
    if t not in types:
        raise ValidationError("Jenis probabilitas tidak valid untuk distribusi ini.")
    if t == "between":
        lower = dist.check_value(p, raw.get("lower"), "Batas bawah")
        upper = dist.check_value(p, raw.get("upper"), "Batas atas")
        if lower > upper:
            raise ValidationError("Batas bawah tidak boleh melebihi batas atas.")
        return {"type": t, "lower": lower, "upper": upper}
    return {"type": t, "x": dist.check_value(p, raw.get("x"))}


def calculate(name, raw_params, raw_query):
    dist = get_distribution(name)
    p = dist.parse(raw_params)
    query = parse_query(dist, p, raw_query)
    solver = solve_discrete if dist.category == "discrete" else solve_continuous
    value, process, note = solver(dist, p, query)
    value = min(1.0, max(0.0, value))
    mean, var = dist.moments(p)
    return {
        "distribution": dist.id, "name": dist.name, "category": dist.category,
        "parameters": p, "query": query, "probability": value, "percent": value * 100,
        "target": target_latex(dist.category, query), "formulas": formulas(dist, p, query),
        "steps": build_steps(dist, p, query, value, process, note),
        "interpretation": interpretation(dist, query, value),
        "mean": mean, "variance": var, "std": var ** 0.5,
    }
