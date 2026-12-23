from scipy import stats

from .base import Discrete, comb_latex, fmt, param, power_latex


class Binomial(Discrete):
    id, name, icon = "binomial", "Binomial", "coins"
    short = "Banyaknya keberhasilan dalam n percobaan yang saling bebas."
    theory = ("Distribusi Binomial memodelkan banyaknya keberhasilan X dari n percobaan Bernoulli "
              "yang saling bebas, masing-masing dengan peluang keberhasilan p yang sama.")
    characteristics = ["Nilai X: 0, 1, ..., n", "E[X] = np", "Var(X) = np(1-p)"]
    conditions = ["Jumlah percobaan tetap", "Hanya dua hasil: berhasil atau gagal",
                  "Percobaan saling bebas", "Peluang p konstan"]
    params = [param("n", "n", "Jumlah percobaan (n)", 20, 1, 1_000_000, integer=True),
              param("p", "p", "Peluang berhasil (p)", 0.1, 0, 1, 0.01)]
    pdf_latex = r"P(X=x)=\binom{n}{x}p^x(1-p)^{n-x}"
    cdf_latex = r"P(X\leq x)=\sum_{k=0}^{x}P(X=k)"

    def dist(self, p):
        return stats.binom(p["n"], p["p"])

    def bounds(self, p):
        return 0, p["n"]

    def substitute(self, p, x):
        n, q = p["n"], p["p"]
        return rf"\binom{{{n}}}{{{x}}}({fmt(q)})^{{{x}}}({fmt(1 - q)})^{{{n}-{x}}}"

    def components(self, p, x):
        n, q = p["n"], p["p"]
        return [comb_latex(n, x), power_latex(q, x), power_latex(1 - q, n - x)]

    def sample(self, rng, p, size):
        return rng.binomial(p["n"], p["p"], size)
