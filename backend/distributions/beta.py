from scipy import special, stats

from .base import Continuous, ValidationError, fmt, param, to_number


class Beta(Continuous):
    id, name, icon = "beta", "Beta", "percent"
    short = "Proporsi atau peluang pada rentang 0 sampai 1."
    theory = ("Distribusi Beta adalah distribusi kontinu pada (0, 1) yang sangat lentur, cocok untuk "
              "memodelkan proporsi, persentase, dan ketidakpastian suatu peluang.")
    characteristics = ["Nilai 0 < x < 1", "E[X] = α/(α+β)", "α = β = 1 menjadi Uniform(0,1)"]
    conditions = ["Variabel berupa proporsi", "α > 0 dan β > 0"]
    params = [param("alpha", r"\alpha", "Shape pertama (α)", 2, 0.01, 10_000),
              param("beta", r"\beta", "Shape kedua (β)", 5, 0.01, 10_000)]
    pdf_latex = r"f(x)=\frac{x^{\alpha-1}(1-x)^{\beta-1}}{B(\alpha,\beta)}"
    cdf_latex = r"F(x)=I_x(\alpha,\beta)"

    def dist(self, p):
        return stats.beta(p["alpha"], p["beta"])

    def check_value(self, p, x, label="x"):
        x = to_number(x, label)
        if not 0 <= x <= 1:
            raise ValidationError(f"{label} harus berada antara 0 dan 1.")
        return x

    def substitute(self, p, x):
        a, b = fmt(p["alpha"]), fmt(p["beta"])
        return rf"\frac{{{x}^{{{a}-1}}(1-{x})^{{{b}-1}}}}{{B({a},{b})}}"

    def cdf_steps(self, p, x, label):
        a, b = p["alpha"], p["beta"]
        return ([rf"B({fmt(a)},{fmt(b)})={fmt(special.beta(a, b))}",
                 rf"F({fmt(x)})=I_{{{fmt(x)}}}({fmt(a)},{fmt(b)})={fmt(special.betainc(a, b, x))}"],
                "I_x adalah fungsi beta tak lengkap teregularisasi, dievaluasi numerik oleh SciPy.")

    def sample(self, rng, p, size):
        return rng.beta(p["alpha"], p["beta"], size)
