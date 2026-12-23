import math

from scipy import stats

from .base import Continuous, fmt, param


class Normal(Continuous):
    id, name, icon = "normal", "Normal", "activity"
    short = "Kurva lonceng simetris di sekitar rata-rata."
    theory = ("Distribusi Normal adalah distribusi kontinu simetris yang ditentukan oleh rata-rata μ dan "
              "simpangan baku σ. Ia muncul ketika banyak pengaruh kecil saling menjumlah.")
    characteristics = ["Simetris terhadap μ", "Mean = median = modus = μ", "Sekitar 68% data pada μ ± σ"]
    conditions = ["Variabel kontinu", "Sebaran kira-kira simetris berbentuk lonceng"]
    params = [param("mu", r"\mu", "Rata-rata (μ)", 70, -1e9, 1e9),
              param("sigma", r"\sigma", "Simpangan baku (σ)", 10, 1e-9, 1e9)]
    pdf_latex = r"f(x)=\frac{1}{\sigma\sqrt{2\pi}}\exp\left[-\frac{(x-\mu)^2}{2\sigma^2}\right]"
    cdf_latex = r"F(x)=\Phi(Z),\quad Z=\frac{x-\mu}{\sigma}"

    def dist(self, p):
        return stats.norm(p["mu"], p["sigma"])

    def substitute(self, p, x):
        m, s = fmt(p["mu"]), fmt(p["sigma"])
        return rf"\frac{{1}}{{{s}\sqrt{{2\pi}}}}\exp\left[-\frac{{({x}-{m})^2}}{{2({s})^2}}\right]"

    def z(self, p, x):
        return (x - p["mu"]) / p["sigma"]

    def cdf_steps(self, p, x, label):
        z = self.z(p, x)
        phi = 0.5 * math.erfc(-z / math.sqrt(2))
        return ([rf"Z_{{{label}}}=\frac{{{fmt(x)}-{fmt(p['mu'])}}}{{{fmt(p['sigma'])}}}={fmt(z)}",
                 rf"F({fmt(x)})=\Phi({fmt(z)})={fmt(phi)}"],
                "Φ dievaluasi secara numerik dengan fungsi galat: Φ(z) = ½ erfc(−z/√2).")

    def sample(self, rng, p, size):
        return rng.normal(p["mu"], p["sigma"], size)
