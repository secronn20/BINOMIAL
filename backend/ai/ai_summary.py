import json

from .client import chat

SYSTEM = """Anda asisten pengajar statistika. Tulis dalam bahasa Indonesia yang jelas, sederhana, akademis.
Angka pada DATA dihitung oleh backend dan bersifat final: salin apa adanya, jangan dihitung ulang atau diubah.
Jangan membuat angka simulasi bila DATA tidak memuatnya. Tulis teks biasa tanpa markdown dan tanpa LaTeX.
Gunakan enam bagian berjudul: Ringkasan perhitungan, Penjelasan distribusi, Interpretasi hasil,
Makna dalam kehidupan nyata, Kesimpulan, Teori dan simulasi."""


def summarize(calc, simulation=None):
    data = {k: calc[k] for k in ("name", "category", "parameters", "query", "probability", "percent",
                                 "formulas", "interpretation", "mean", "variance")}
    data["simulation"] = simulation
    return chat(SYSTEM, [{"role": "user", "content": "DATA:\n" + json.dumps(data, ensure_ascii=False)}])
