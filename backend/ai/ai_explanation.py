import json

from ..distributions import REGISTRY
from .client import chat

SYSTEM = """Anda asisten belajar di aplikasi Probability Distribution Learning System (PDLS).
Jawab dalam bahasa Indonesia, ringkas, akurat secara statistika, teks biasa tanpa markdown dan LaTeX.
Aplikasi memuat: """ + ", ".join(d.name for d in REGISTRY.values()) + """.
Gamma memakai parameterisasi shape-scale; Geometrik menghitung nomor percobaan keberhasilan pertama.
Jika ditanya di luar statistika/aplikasi, arahkan kembali dengan sopan."""


def explain(question, history=(), context=None):
    messages = []
    for turn in list(history)[-6:]:
        if isinstance(turn, dict) and turn.get("role") in ("user", "assistant") and turn.get("content"):
            messages.append({"role": turn["role"], "content": str(turn["content"])[:4000]})
    while messages and messages[0]["role"] != "user":
        messages.pop(0)
    if context:
        question = f"Konteks perhitungan terakhir: {json.dumps(context)}\n\nPertanyaan: {question}"
    return chat(SYSTEM, messages + [{"role": "user", "content": question}], 2000)
