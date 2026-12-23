"""Membentuk pernyataan peluang dan rumus LaTeX dari distribusi + pertanyaan."""
from ..distributions.base import fmt

DISCRETE_TYPES = {"eq": "Tepat x", "lt": "Kurang dari x", "le": "Paling banyak x",
                  "gt": "Lebih dari x", "ge": "Paling sedikit x", "between": "Antara a dan b"}
CONTINUOUS_TYPES = {"le": "Kurang dari x", "ge": "Lebih dari x", "between": "Antara a dan b"}


def target_latex(category, query):
    t = query["type"]
    if t == "between":
        return rf"P({fmt(query['lower'])}\leq X\leq {fmt(query['upper'])})"
    signs = {"eq": "=", "lt": "<", "le": r"\leq ", "gt": ">", "ge": r"\geq "}
    return rf"P(X{signs[t]}{fmt(query['x'])})"


def formulas(dist, params, query):
    """Rumus umum dan rumus dengan parameter tersubstitusi."""
    variable = query.get("x", "x")
    variable = fmt(variable) if isinstance(variable, (int, float)) else variable
    if dist.category == "discrete":
        arg = variable if query["type"] == "eq" else "k"
        return {"general": dist.pdf_latex, "cumulative": dist.cdf_latex,
                "substituted": rf"P(X={arg})={dist.substitute(params, arg)}"}
    return {"general": dist.pdf_latex, "cumulative": dist.cdf_latex,
            "substituted": rf"f(x)={dist.substitute(params, 'x')}"}
