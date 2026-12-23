from scipy import stats

from .base import Continuous, ValidationError, fmt, param


class Uniform(Continuous):
    id, name, icon = "uniform", "Uniform", "ruler"
    short = "Semua nilai dalam interval [a, b] sama padatnya."
    theory = "Distribusi Uniform kontinu memiliki kepadatan peluang yang konstan pada interval [a, b]."
    characteristics = ["E[X] = (a+b)/2", "Var(X) = (b-a)²/12", "Grafik berbentuk persegi panjang"]
    conditions = ["Nilai terbatas pada [a, b]", "Subinterval yang sama panjang berpeluang sama"]
    params = [param("a", "a", "Batas bawah distribusi (a)", 0, -1e9, 1e9),
              param("b", "b", "Batas atas distribusi (b)", 10, -1e9, 1e9)]
    pdf_latex = r"f(x)=\frac{1}{b-a},\quad a\leq x\leq b"
    cdf_latex = r"F(x)=\frac{x-a}{b-a},\quad a\leq x\leq b"

    def check(self, p):
        if p["b"] <= p["a"]:
            raise ValidationError("b harus lebih besar daripada a.")

    def dist(self, p):
        return stats.uniform(p["a"], p["b"] - p["a"])

    def substitute(self, p, x):
        return rf"\frac{{1}}{{{fmt(p['b'])}-({fmt(p['a'])})}}"

    def cdf_steps(self, p, x, label):
        a, b = p["a"], p["b"]
        if x < a:
            line = rf"F({fmt(x)})=0\quad(x<a)"
        elif x > b:
            line = rf"F({fmt(x)})=1\quad(x>b)"
        else:
            line = (rf"F({fmt(x)})=\frac{{{fmt(x)}-({fmt(a)})}}{{{fmt(b)}-({fmt(a)})}}"
                    rf"={fmt((x - a) / (b - a))}")
        return [line], "Dihitung langsung dengan rumus CDF Uniform."

    def sample(self, rng, p, size):
        return rng.uniform(p["a"], p["b"], size)
