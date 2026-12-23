"""Studi kasus: backend memilih parameter valid & menghitung kunci; AI hanya menulis ceritanya."""
import json
import random

from ..calculations.probability_calculator import calculate
from ..distributions import ValidationError, get_distribution
from .client import AIError, chat, configured

LEVELS = ("mudah", "menengah", "sulit")
CONTEXTS = ("Industri", "Pendidikan", "Kesehatan", "Transportasi", "Bisnis", "Teknologi",
            "Pelayanan publik", "Produksi")

SUBJECTS = {  # konteks: (subjek diskrit, subjek kontinu)
    "Industri": ("komponen mesin", "umur pakai komponen"), "Pendidikan": ("mahasiswa", "nilai ujian"),
    "Kesehatan": ("pasien", "waktu pelayanan pasien"), "Transportasi": ("bus", "waktu tempuh"),
    "Bisnis": ("pelanggan", "nilai transaksi"), "Teknologi": ("permintaan server", "waktu respons"),
    "Pelayanan publik": ("pemohon layanan", "lama antrean"), "Produksi": ("produk", "berat produk"),
}


def random_problem(name, level, rng):
    if name == "binomial":
        params = {"n": rng.randint(8, 12 if level == "mudah" else 30), "p": rng.choice([0.05, 0.1, 0.2, 0.3, 0.4])}
    elif name == "hypergeometric":
        N = rng.randint(20, 60)
        params = {"N": N, "K": rng.randint(5, N // 2), "n": rng.randint(4, 10)}
    elif name == "geometric":
        params = {"p": rng.choice([0.1, 0.15, 0.2, 0.25, 0.3, 0.4])}
    elif name == "poisson":
        params = {"lam": rng.randint(2, 9)}
    elif name == "normal":
        params = {"mu": rng.randrange(50, 101, 5), "sigma": rng.randint(4, 12)}
    elif name == "uniform":
        a = rng.randint(0, 10)
        params = {"a": a, "b": a + rng.randint(10, 30)}
    elif name == "gamma":
        params = {"alpha": rng.randint(2, 5), "theta": rng.randint(2, 6)}
    else:
        params = {"alpha": rng.randint(2, 6), "beta": rng.randint(2, 6)}
    dist = get_distribution(name)
    p = dist.parse(params)
    frozen = dist.dist(p)
    types = {"mudah": ["eq", "le"], "menengah": ["le", "ge", "gt"], "sulit": ["between"]}[level]
    if dist.category == "continuous":
        types = ["between"] if level == "sulit" else ["le"] if level == "mudah" else ["le", "ge"]

    def pick(q):
        v = float(frozen.ppf(q))
        if dist.category == "discrete":
            return int(v)
        return round(v, 2 if name == "beta" else 0 if name == "normal" else 1)

    t = rng.choice(types)
    if t == "between":
        query = {"type": t, "lower": pick(rng.uniform(0.15, 0.4)), "upper": pick(rng.uniform(0.6, 0.9))}
    else:
        query = {"type": t, "x": pick(rng.uniform(0.25, 0.75))}
    return params, query


def offline_story(calc, context):
    discrete = calc["category"] == "discrete"
    subject = SUBJECTS[context][0 if discrete else 1]
    p, q = calc["parameters"], calc["query"]
    if q["type"] == "between":
        event = f"antara {q['lower']:g} dan {q['upper']:g}"
    else:
        words = {"eq": "tepat", "le": "paling banyak", "ge": "paling sedikit", "gt": "lebih dari", "lt": "kurang dari"}
        if not discrete:
            words = {"le": "tidak lebih dari", "ge": "tidak kurang dari"}
        event = f"{words[q['type']]} {q['x']:g}"
    name = calc["distribution"]
    if name == "binomial":
        bg = (f"Diperiksa {p['n']} {subject} yang saling bebas. Setiap {subject} berpeluang {p['p']:g} "
              "memenuhi kriteria khusus.")
        ask = f"Berapa peluang banyaknya {subject} yang memenuhi kriteria {event}?"
    elif name == "hypergeometric":
        bg = (f"Dari {p['N']} {subject}, {p['K']} di antaranya memenuhi kriteria khusus. "
              f"Dipilih acak {p['n']} tanpa pengembalian.")
        ask = f"Berapa peluang banyaknya yang memenuhi kriteria dalam sampel {event}?"
    elif name == "geometric":
        bg = (f"{subject.capitalize()} diperiksa satu per satu dan saling bebas. Peluang satu "
              f"{subject} memenuhi kriteria khusus adalah {p['p']:g}.")
        ask = f"Berapa peluang temuan pertama terjadi pada pemeriksaan ke-X dengan X {event}?"
    elif name == "poisson":
        bg = f"Rata-rata {p['lam']:g} {subject} datang atau tercatat setiap jam, secara acak dan saling bebas."
        ask = f"Berapa peluang banyaknya dalam satu jam {event}?"
    elif name == "beta":
        bg = (f"Proporsi {SUBJECTS[context][0]} yang memenuhi target harian mengikuti distribusi Beta "
              f"dengan α={p['alpha']:g} dan β={p['beta']:g}.")
        ask = f"Berapa peluang proporsi tersebut {event}?"
    else:
        desc = {"normal": lambda: f"Normal dengan rata-rata {p['mu']:g} dan simpangan baku {p['sigma']:g}",
                "uniform": lambda: f"Uniform pada interval {p['a']:g} sampai {p['b']:g}",
                "gamma": lambda: f"Gamma dengan shape {p['alpha']:g} dan scale {p['theta']:g}"}[name]()
        bg = f"Data {subject} (dalam satuan pengukuran) diasumsikan berdistribusi {desc}."
        ask = f"Berapa peluang {subject} {event}?"
    return {"title": f"Studi kasus {calc['name']}: {subject}", "background": bg, "question": ask,
            "conclusion": calc["interpretation"]}


SYSTEM = """Anda penulis soal statistika berbahasa Indonesia. Untuk setiap soal pada DATA, tulis cerita studi kasus
yang segar dan bervariasi sesuai konteks. Pakai PERSIS parameter dan kejadian yang diberikan; jangan menyebut
jawaban pada background/question. Balas HANYA array JSON, satu objek per soal, urut, dengan kunci
"title", "background", "question", "conclusion" (semua string)."""


def _ai_stories(calcs, context, level):
    data = [{"distribution": c["name"], "parameters": c["parameters"], "query": c["query"],
             "answer": c["probability"]} for c in calcs]
    text = chat(SYSTEM, [{"role": "user", "content": json.dumps(
        {"context": context, "level": level, "variation": random.randint(1, 10**6), "DATA": data})}], 8000)
    try:
        stories = json.loads(text[text.index("["):text.rindex("]") + 1])
        assert len(stories) == len(calcs)
        return [{k: str(s[k]) for k in ("title", "background", "question", "conclusion")} for s in stories]
    except (ValueError, KeyError, TypeError, AssertionError):
        raise AIError("Format jawaban AI tidak sesuai. Coba buat ulang.")


def generate(name, level="mudah", count=1, context="Industri", seed=None):
    get_distribution(name)
    if level not in LEVELS:
        raise ValidationError("Tingkat kesulitan tidak valid.")
    if context not in CONTEXTS:
        raise ValidationError("Konteks tidak valid.")
    if not isinstance(count, int) or not 1 <= count <= 5:
        raise ValidationError("Jumlah soal harus 1 sampai 5.")
    rng = random.Random(seed)
    calcs = [calculate(name, *random_problem(name, level, rng)) for _ in range(count)]
    warning, source = None, "template"
    stories = None
    if configured():
        try:
            stories, source = _ai_stories(calcs, context, level), "ai"
        except AIError as e:
            warning = f"{e} Soal dibuat dari templat bawaan."
    else:
        warning = "AI belum aktif (AI_API_KEY kosong), soal dibuat dari templat bawaan."
    stories = stories or [offline_story(c, context) for c in calcs]
    return {"cases": [{**s, "calculation": c} for s, c in zip(stories, calcs)],
            "source": source, "warning": warning, "level": level, "context": context}
