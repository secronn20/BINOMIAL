"""Langkah penyelesaian. Angka yang ditampilkan berasal dari operasi yang benar-benar dijalankan."""
import math

from ..distributions.base import fmt
from .formula_generator import formulas, target_latex

MAX_TERMS = 15  # jumlah suku maksimum yang dijabarkan satu per satu


def solve_discrete(dist, p, query):
    """Mengembalikan (hasil, proses, keterangan_metode)."""
    frozen = dist.dist(p)
    lo, hi = dist.bounds(p)
    t = query["type"]
    if t == "eq":
        x = query["x"]
        value = float(frozen.pmf(x))
        lines = dist.components(p, x) + [rf"P(X={x})={dist.substitute(p, x)}={fmt(value)}"]
        return value, lines, ("Faktor-faktor di atas dirinci untuk penjelasan; nilai akhir dievaluasi "
                              "dengan scipy.stats (stabil untuk bilangan besar).")

    if t == "between":
        first, last = query["lower"], query["upper"]
    else:
        x = query["x"]
        first, last = {"lt": (lo, x - 1), "le": (lo, x), "gt": (x + 1, hi), "ge": (x, hi)}[t]

    if last is not None and last < first:
        return 0.0, [r"\text{Tidak ada nilai X yang memenuhi, sehingga peluangnya 0.}"], ""

    if last is not None and last - first + 1 <= MAX_TERMS:
        terms = [float(frozen.pmf(k)) for k in range(first, last + 1)]
        value = min(1.0, math.fsum(terms))
        lines = [rf"P(X={k})={fmt(v)}" for k, v in zip(range(first, last + 1), terms)]
        lines.append(rf"\text{{Jumlah }}{len(terms)}\text{{ suku}}={fmt(value)}")
        return value, lines, "Setiap suku PMF dievaluasi dengan scipy.stats lalu dijumlahkan."

    # Jumlah panjang / tak hingga: gunakan CDF atau survival function.
    if last is None or (hi is not None and last == hi):
        value = float(frozen.sf(first - 1))
        lines = [rf"P(X\geq {first})=1-F({first - 1})={fmt(value)}"]
    elif first <= lo:
        value = float(frozen.cdf(last))
        lines = [rf"F({last})={fmt(value)}"]
    else:
        # Pilih ekor yang lebih kecil agar tidak kehilangan presisi.
        if frozen.cdf(first - 1) > 0.5:
            u, v = float(frozen.sf(first - 1)), float(frozen.sf(last))
            lines = [rf"P(X>{first - 1})={fmt(u)}", rf"P(X>{last})={fmt(v)}",
                     rf"{fmt(u)}-{fmt(v)}={fmt(u - v)}"]
        else:
            u, v = float(frozen.cdf(last)), float(frozen.cdf(first - 1))
            lines = [rf"F({last})={fmt(u)}", rf"F({first - 1})={fmt(v)}", rf"{fmt(u)}-{fmt(v)}={fmt(u - v)}"]
        value = u - v
    note = ("Karena sukunya banyak, penjumlahan tidak dijabarkan: CDF/survival dievaluasi dengan "
            "fungsi khusus di scipy.stats.")
    if dist.id == "geometric":
        note = "CDF Geometrik memiliki bentuk tertutup F(x) = 1 − (1−p)^x; dievaluasi oleh scipy.stats."
    return value, lines, note


def solve_continuous(dist, p, query):
    frozen = dist.dist(p)
    t = query["type"]
    if t == "between":
        a, b = query["lower"], query["upper"]
        la, note = dist.cdf_steps(p, a, "a")
        lb, _ = dist.cdf_steps(p, b, "b")
        if frozen.cdf(a) > 0.5:
            value = float(frozen.sf(a) - frozen.sf(b))
            extra = rf"P=[1-F(a)]-[1-F(b)]={fmt(frozen.sf(a))}-{fmt(frozen.sf(b))}={fmt(value)}"
        else:
            value = float(frozen.cdf(b) - frozen.cdf(a))
            extra = rf"P=F(b)-F(a)={fmt(frozen.cdf(b))}-{fmt(frozen.cdf(a))}={fmt(value)}"
        return value, la + lb + [extra], note
    x = query["x"]
    lines, note = dist.cdf_steps(p, x, "x")
    if t == "le":
        value = float(frozen.cdf(x))
        lines.append(rf"P(X\leq {fmt(x)})=F({fmt(x)})={fmt(value)}")
    else:
        value = float(frozen.sf(x))
        lines.append(rf"P(X\geq {fmt(x)})=1-F({fmt(x)})={fmt(value)}")
    return value, lines, note


def interpretation(dist, query, value):
    t = query["type"]
    pct = f"{value * 100:.2f}%" if value == 0 or value >= 0.0001 else f"{value * 100:.3g}%"
    if t == "between":
        event = f"X berada antara {plain(query['lower'])} dan {plain(query['upper'])} (inklusif)"
    else:
        words = {"eq": "tepat", "lt": "kurang dari", "gt": "lebih dari",
                 "le": "paling banyak", "ge": "paling sedikit"}
        if dist.category == "continuous":
            words = {"le": "tidak lebih dari", "ge": "tidak kurang dari"}
        event = f"X {words[t]} {plain(query['x'])}"
    return (f"Peluang {event} pada distribusi {dist.name} adalah sekitar {pct}. "
            f"Artinya, dalam jangka panjang kejadian ini diharapkan muncul sekitar "
            f"{value * 1000:.1f} kali dari 1.000 pengulangan.")


def plain(v):
    return str(int(v)) if float(v).is_integer() else f"{v:g}"


def build_steps(dist, p, query, value, process, note):
    target = target_latex(dist.category, query)
    f = formulas(dist, p, query)
    known = [rf"{s['symbol']}={fmt(p[s['key']])}" for s in dist.params]
    known += [rf"{ {'x': 'x', 'lower': 'a_1', 'upper': 'b_1'}[k] if dist.id == 'uniform' else {'x': 'x', 'lower': 'a', 'upper': 'b'}[k]}={fmt(query[k])}"
              for k in ("x", "lower", "upper") if k in query]
    rumus = [f["general"]]
    if not (dist.category == "discrete" and query["type"] == "eq"):
        rumus.append(f["cumulative"])
    if dist.category == "continuous":
        rumus.append(r"P(a\leq X\leq b)=F(b)-F(a),\qquad P(X=x)=0")
    process = list(process)
    return [
        {"title": "Diketahui", "latex": known},
        {"title": "Ditanyakan", "latex": [target]},
        {"title": "Distribusi", "text": f"{dist.name} ({'diskrit' if dist.category == 'discrete' else 'kontinu'}). {dist.theory}"},
        {"title": "Rumus", "latex": rumus},
        {"title": "Substitusi", "latex": [f["substituted"]]},
        {"title": "Proses", "latex": process, "text": note},
        {"title": "Hasil", "latex": [rf"{target}={fmt(value)}"]},
        {"title": "Interpretasi", "text": interpretation(dist, query, value)},
    ]
