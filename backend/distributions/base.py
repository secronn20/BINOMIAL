"""Kontrak bersama untuk semua distribusi."""
import math


class ValidationError(ValueError):
    pass


def fmt(v, digits=6):
    """Format angka untuk tampilan (perhitungan tetap memakai presisi penuh)."""
    if v is None:
        return "-"
    v = float(v)
    if v == 0:
        return "0"
    if not math.isfinite(v):
        return r"\infty"
    if v.is_integer() and abs(v) < 1e9:
        return str(int(v))
    if abs(v) < 1e-4 or abs(v) >= 1e9:
        m, e = f"{v:.{digits - 1}e}".split("e")
        return rf"{m}\times 10^{{{int(e)}}}"
    return f"{v:.{digits}f}".rstrip("0").rstrip(".")


def param(key, symbol, label, default, lo=None, hi=None, step="any", integer=False):
    return dict(key=key, symbol=symbol, label=label, default=default,
                min=lo, max=hi, step=1 if integer else step, integer=integer)


def to_number(value, label, integer=False):
    if isinstance(value, bool) or value is None or value == "":
        raise ValidationError(f"{label} wajib diisi.")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{label} harus berupa angka.")
    if not math.isfinite(number):
        raise ValidationError(f"{label} harus berhingga.")
    if integer:
        if not number.is_integer():
            raise ValidationError(f"{label} harus bilangan bulat.")
        return int(number)
    return number


class Distribution:
    id = name = category = icon = short = theory = ""
    characteristics = conditions = ()
    params = ()
    pdf_latex = cdf_latex = ""

    def parse(self, raw):
        raw = raw or {}
        if not isinstance(raw, dict):
            raise ValidationError("parameters harus berupa objek JSON.")
        p = {s["key"]: to_number(raw.get(s["key"]), s["label"], s["integer"]) for s in self.params}
        for s in self.params:
            v = p[s["key"]]
            if s["min"] is not None and v < s["min"]:
                raise ValidationError(f"{s['label']} minimal {s['min']}.")
            if s["max"] is not None and v > s["max"]:
                raise ValidationError(f"{s['label']} maksimal {s['max']}.")
        self.check(p)
        return p

    def check(self, p):
        pass

    def dist(self, p):
        raise NotImplementedError

    def moments(self, p):
        mean, var = self.dist(p).stats(moments="mv")
        return float(mean), float(var)

    def sample(self, rng, p, size):
        raise NotImplementedError

    def info(self):
        keys = ("id", "name", "category", "icon", "short", "theory", "characteristics",
                "conditions", "params", "pdf_latex", "cdf_latex")
        return {k: getattr(self, k) for k in keys}


class Discrete(Distribution):
    category = "discrete"

    def bounds(self, p):
        """(min, max) support; max None berarti tak hingga."""
        raise NotImplementedError

    def check_value(self, p, x, label="x"):
        x = to_number(x, label, integer=True)
        lo, hi = self.bounds(p)
        if x < lo or (hi is not None and x > hi):
            top = "∞" if hi is None else hi
            raise ValidationError(f"{label} harus berada pada rentang {lo} sampai {top}.")
        if x > 10_000_000:
            raise ValidationError(f"{label} terlalu besar (maksimal 10.000.000).")
        return x

    def substitute(self, p, x):
        """PMF dengan parameter tersubstitusi; x boleh berupa angka atau 'k'."""
        raise NotImplementedError

    def components(self, p, x):
        """Daftar string LaTeX yang merinci faktor PMF pada x."""
        raise NotImplementedError


class Continuous(Distribution):
    category = "continuous"

    def check_value(self, p, x, label="x"):
        return to_number(x, label)

    def substitute(self, p, x):
        raise NotImplementedError

    def cdf_steps(self, p, x, label):
        """(daftar latex, keterangan metode) untuk F(x)."""
        raise NotImplementedError


def comb_latex(n, k):
    """C(n,k): bilangan eksak bila pendek, selain itu dalam notasi ilmiah."""
    if n <= 1000:
        c = math.comb(n, k)
        text = str(c) if c < 10**15 else fmt(float(c)) if c < 10**300 else None
        if text:
            return rf"\binom{{{n}}}{{{k}}}={text}"
    log10 = (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)) / math.log(10)
    exp = math.floor(log10)
    return rf"\binom{{{n}}}{{{k}}}\approx {10 ** (log10 - exp):.6f}\times 10^{{{exp}}}"


def power_latex(base, exp):
    if base == 0:
        return rf"{fmt(base)}^{{{exp}}}={1 if exp == 0 else 0}"
    value = base ** exp
    if value == 0:
        log10 = exp * math.log10(base)
        e = math.floor(log10)
        return rf"{fmt(base)}^{{{exp}}}\approx {10 ** (log10 - e):.6f}\times 10^{{{e}}}"
    return rf"{fmt(base)}^{{{exp}}}={fmt(value)}"
