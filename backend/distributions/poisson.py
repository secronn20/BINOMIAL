import math

from scipy import stats

from .base import Discrete, fmt, param


class Poisson(Discrete):
    id, name, icon = "poisson", "Poisson", "bell"
    short = "Banyaknya kejadian dalam selang waktu atau ruang tertentu."
    theory = ("Distribusi Poisson memodelkan banyaknya kejadian dalam selang waktu atau ruang tertentu "
              "bila kejadian terjadi saling bebas dengan laju rata-rata λ yang konstan.")
    characteristics = ["Nilai X: 0, 1, 2, ...", "E[X] = λ", "Var(X) = λ"]
    conditions = ["Kejadian saling bebas", "Laju rata-rata konstan",
                  "Dua kejadian hampir tidak mungkin terjadi bersamaan"]
    params = [param("lam", r"\lambda", "Rata-rata kejadian (λ)", 4, 0.000001, 1_000_000)]
    pdf_latex = r"P(X=x)=\frac{e^{-\lambda}\lambda^x}{x!}"
    cdf_latex = r"P(X\leq x)=\sum_{k=0}^{x}P(X=k)"

    def dist(self, p):
        return stats.poisson(p["lam"])

    def bounds(self, p):
        return 0, None

    def substitute(self, p, x):
        lam = fmt(p["lam"])
        return rf"\frac{{e^{{-{lam}}}({lam})^{{{x}}}}}{{{x}!}}"

    def components(self, p, x):
        lam = p["lam"]
        out = [rf"e^{{-{fmt(lam)}}}={fmt(math.exp(-lam))}" if lam < 700
               else rf"\ln e^{{-\lambda}}=-{fmt(lam)}"]
        if x <= 100 and lam <= 1000:
            out += [rf"\lambda^{{{x}}}={fmt(lam ** x)}", rf"{x}!={fmt(float(math.factorial(x)))}"]
        else:
            out += [rf"\ln \lambda^{{x}}={fmt(x * math.log(lam))}", rf"\ln x!={fmt(math.lgamma(x + 1))}"]
        return out

    def sample(self, rng, p, size):
        return rng.poisson(p["lam"], size)
