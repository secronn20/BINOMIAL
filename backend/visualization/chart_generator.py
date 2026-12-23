"""Data grafik (dipakai Chart.js di browser dan matplotlib pada PDF)."""
import math

import numpy as np

MAX_BARS = 201


def _finite(v):
    return float(v) if math.isfinite(v) else None


def selected_mask(ks, query):
    if not query:
        return np.zeros(len(ks), bool)
    t = query["type"]
    if t == "between":
        return (ks >= query["lower"]) & (ks <= query["upper"])
    x = query["x"]
    return {"eq": ks == x, "lt": ks < x, "le": ks <= x, "gt": ks > x, "ge": ks >= x}[t]


def chart_data(dist, p, query=None):
    frozen = dist.dist(p)
    mean, var = dist.moments(p)
    std = math.sqrt(var)
    if dist.category == "discrete":
        lo, hi = dist.bounds(p)
        first = int(max(lo, frozen.ppf(1e-6)))
        last = int(frozen.ppf(1 - 1e-6))
        if hi is not None and hi - lo < MAX_BARS:
            first, last = lo, hi
        note = ""
        if last - first >= MAX_BARS:
            center = int(round(mean))
            first = max(lo, center - MAX_BARS // 2)
            last = first + MAX_BARS - 1
        if first > lo or (hi is None or last < hi):
            note = f"Grafik menampilkan X = {first} sampai {last}."
        ks = np.arange(first, last + 1)
        return {"kind": "discrete", "x": ks.tolist(), "y": frozen.pmf(ks).tolist(),
                "cdf": frozen.cdf(ks).tolist(), "selected": selected_mask(ks, query).tolist(),
                "mean": mean, "note": note}

    if dist.id == "uniform":
        a, b = p["a"], p["b"]
        pad = (b - a) * 0.15
        left, right = a - pad, b + pad
    elif dist.id == "beta":
        left, right = 0.0, 1.0
    elif dist.id == "gamma":
        left, right = 0.0, float(frozen.ppf(0.999))
    else:
        left, right = p["mu"] - 4 * p["sigma"], p["mu"] + 4 * p["sigma"]
    lower = upper = None
    if query:
        if query["type"] == "between":
            lower, upper = query["lower"], query["upper"]
        elif query["type"] == "le":
            upper = query["x"]
        else:
            lower = query["x"]
        # perluas sumbu agar batas tetap terlihat (maks. 3x lebar)
        width = right - left
        for v in (lower, upper):
            if v is not None and left - width <= v <= right + width:
                left, right = min(left, v), max(right, v)
    xs = np.linspace(left, right, 301)
    extra = [v for v in (lower, upper) if v is not None and left <= v <= right]
    if dist.id == "uniform":
        eps = (p["b"] - p["a"]) * 1e-6
        extra += [p["a"] - eps, p["a"], p["b"], p["b"] + eps]
    xs = np.unique(np.concatenate([xs, extra]))
    ys = frozen.pdf(xs)
    shaded = np.zeros(len(xs), bool)
    if query:
        shaded = (xs >= (-np.inf if lower is None else lower)) & (xs <= (np.inf if upper is None else upper))
    markers = [{"x": mean, "label": "mean"}]
    for v in (lower, upper):
        if v is not None and left <= v <= right:
            label = f"{v:g}"
            if dist.id == "normal":
                label += f" (z={dist.z(p, v):.2f})"
            markers.append({"x": v, "label": label})
    return {"kind": "continuous", "x": xs.tolist(), "y": [_finite(v) for v in ys],
            "cdf": frozen.cdf(xs).tolist(), "selected": shaded.tolist(), "markers": markers,
            "mean": mean, "std": std, "note": ""}
