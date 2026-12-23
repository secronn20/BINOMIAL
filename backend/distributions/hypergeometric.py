from scipy import stats

from .base import Discrete, ValidationError, comb_latex, param


class Hypergeometric(Discrete):
    id, name, icon = "hypergeometric", "Hipergeometrik", "package-open"
    short = "Keberhasilan pada sampel yang diambil tanpa pengembalian."
    theory = ("Distribusi Hipergeometrik memodelkan banyaknya keberhasilan dalam sampel berukuran n yang "
              "diambil tanpa pengembalian dari populasi berukuran N yang memuat K keberhasilan.")
    characteristics = ["Percobaan tidak saling bebas", "E[X] = nK/N",
                       "Var(X) = n(K/N)(1-K/N)(N-n)/(N-1)"]
    conditions = ["Populasi berhingga", "Pengambilan tanpa pengembalian",
                  "Setiap anggota tergolong berhasil atau gagal"]
    params = [param("N", "N", "Ukuran populasi (N)", 50, 1, 10_000_000, integer=True),
              param("K", "K", "Keberhasilan dalam populasi (K)", 12, 0, None, integer=True),
              param("n", "n", "Ukuran sampel (n)", 10, 0, None, integer=True)]
    pdf_latex = r"P(X=x)=\frac{\binom{K}{x}\binom{N-K}{n-x}}{\binom{N}{n}}"
    cdf_latex = r"P(X\leq x)=\sum_{k=\max(0,\,n-N+K)}^{x}P(X=k)"

    def check(self, p):
        if p["K"] > p["N"]:
            raise ValidationError("K tidak boleh melebihi N.")
        if p["n"] > p["N"]:
            raise ValidationError("n tidak boleh melebihi N.")

    def dist(self, p):
        return stats.hypergeom(p["N"], p["K"], p["n"])

    def moments(self, p):
        N, K, n = p["N"], p["K"], p["n"]
        var = 0.0 if N == 1 else n * (K / N) * (1 - K / N) * (N - n) / (N - 1)
        return n * K / N, var

    def bounds(self, p):
        return max(0, p["n"] - (p["N"] - p["K"])), min(p["n"], p["K"])

    def substitute(self, p, x):
        N, K, n = p["N"], p["K"], p["n"]
        return rf"\frac{{\binom{{{K}}}{{{x}}}\binom{{{N}-{K}}}{{{n}-{x}}}}}{{\binom{{{N}}}{{{n}}}}}"

    def components(self, p, x):
        N, K, n = p["N"], p["K"], p["n"]
        return [comb_latex(K, x), comb_latex(N - K, n - x), comb_latex(N, n)]

    def sample(self, rng, p, size):
        return rng.hypergeometric(p["K"], p["N"] - p["K"], p["n"], size)
