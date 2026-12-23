from scipy import stats

from .base import Discrete, fmt, param, power_latex


class Geometric(Discrete):
    id, name, icon = "geometric", "Geometrik", "repeat"
    short = "Nomor percobaan saat keberhasilan pertama terjadi."
    theory = ("X adalah nomor percobaan saat keberhasilan pertama terjadi pada percobaan Bernoulli "
              "yang saling bebas dengan peluang p.")
    characteristics = ["Nilai X: 1, 2, 3, ...", "E[X] = 1/p", "Var(X) = (1-p)/p²", "Tanpa memori"]
    conditions = ["Percobaan saling bebas", "Peluang p konstan", "Berhenti pada keberhasilan pertama"]
    params = [param("p", "p", "Peluang berhasil (p)", 0.2, 0.000001, 1, 0.01)]
    pdf_latex = r"P(X=x)=(1-p)^{x-1}p"
    cdf_latex = r"P(X\leq x)=1-(1-p)^x"

    def dist(self, p):
        return stats.geom(p["p"])

    def bounds(self, p):
        return 1, None

    def substitute(self, p, x):
        return rf"({fmt(1 - p['p'])})^{{{x}-1}}({fmt(p['p'])})"

    def components(self, p, x):
        return [power_latex(1 - p["p"], x - 1), rf"p={fmt(p['p'])}"]

    def sample(self, rng, p, size):
        return rng.geometric(p["p"], size)
