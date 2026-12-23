from scipy import special, stats

from .base import Continuous, fmt, param


class Gamma(Continuous):
    id, name, icon = "gamma", "Gamma", "hourglass"
    short = "Waktu tunggu positif dengan bentuk α dan skala θ."
    theory = ("Distribusi Gamma (parameterisasi shape–scale) memodelkan besaran positif yang menceng ke "
              "kanan, misalnya waktu sampai kejadian ke-α pada proses Poisson.")
    characteristics = ["Nilai x > 0", "E[X] = αθ", "Var(X) = αθ²", "α = 1 menjadi distribusi Eksponensial"]
    conditions = ["Variabel kontinu positif", "α > 0 dan θ > 0"]
    params = [param("alpha", r"\alpha", "Shape (α)", 2, 0.01, 10_000),
              param("theta", r"\theta", "Scale (θ)", 3, 1e-6, 1e6)]
    pdf_latex = r"f(x)=\frac{x^{\alpha-1}e^{-x/\theta}}{\Gamma(\alpha)\,\theta^{\alpha}}"
    cdf_latex = r"F(x)=\frac{\gamma(\alpha,\,x/\theta)}{\Gamma(\alpha)}"

    def dist(self, p):
        return stats.gamma(p["alpha"], scale=p["theta"])

    def substitute(self, p, x):
        a, t = fmt(p["alpha"]), fmt(p["theta"])
        return rf"\frac{{{x}^{{{a}-1}}e^{{-{x}/{t}}}}}{{\Gamma({a})\,({t})^{{{a}}}}}"

    def cdf_steps(self, p, x, label):
        a, t = p["alpha"], p["theta"]
        if x <= 0:
            return [rf"F({fmt(x)})=0\quad(x\leq 0)"], "Gamma hanya bernilai positif."
        u = x / t
        return ([rf"u=\frac{{x}}{{\theta}}=\frac{{{fmt(x)}}}{{{fmt(t)}}}={fmt(u)}",
                 rf"F({fmt(x)})=P({fmt(a)},\,{fmt(u)})={fmt(special.gammainc(a, u))}"],
                "P(α,u) adalah fungsi gamma tak lengkap teregularisasi, dievaluasi numerik oleh SciPy.")

    def sample(self, rng, p, size):
        return rng.gamma(p["alpha"], p["theta"], size)
