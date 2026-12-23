import io
from datetime import datetime
from xml.sax.saxutils import escape

import matplotlib

matplotlib.use("Agg")
from matplotlib.figure import Figure
from matplotlib.mathtext import math_to_image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table

from ..distributions import get_distribution
from ..visualization.chart_generator import chart_data

NAVY, BLUE, CYAN = "#14213D", "#2563EB", "#06B6D4"
WIDTH = A4[0] - 4 * cm

_styles = getSampleStyleSheet()
BODY = _styles["BodyText"]
TITLE = _styles["Title"]
TITLE.textColor = colors.HexColor(NAVY)
H2 = _styles["Heading2"]
H2.textColor = colors.HexColor(NAVY)


def text(s):
    safe = str(s).replace("−", "-")
    return Paragraph(escape(safe).replace("\n", "<br/>"), BODY)


def formula(latex):
    """Render LaTeX lewat mathtext; bila tidak didukung, tampilkan sebagai teks."""
    expr = latex.replace(r"\qquad", r"\quad \quad")
    try:
        buf = io.BytesIO()
        math_to_image(f"${expr}$", buf, dpi=220, format="png", color=NAVY)
        buf.seek(0)
        w, h = ImageReader(buf).getSize()
        scale = min(72 / 220 * 0.95, WIDTH / w)
        buf.seek(0)
        img = Image(buf, width=w * scale, height=h * scale)
        img.hAlign = "LEFT"
        return img
    except Exception:
        return text(latex)


def chart_image(calc):
    dist = get_distribution(calc["distribution"])
    data = chart_data(dist, calc["parameters"], calc["query"])
    fig = Figure(figsize=(7, 3), dpi=170)
    ax = fig.subplots()
    if data["kind"] == "discrete":
        ax.bar(data["x"], data["y"], color=[CYAN if s else "#9DB4E8" for s in data["selected"]])
        ax.set_ylabel("P(X=x)")
    else:
        y = [float("nan") if v is None else v for v in data["y"]]
        ax.plot(data["x"], y, color=BLUE)
        ax.fill_between(data["x"], 0, y, where=data["selected"], color=CYAN, alpha=0.4)
        ax.axvline(data["mean"], color=NAVY, linestyle="--", linewidth=1, label="mean")
        ax.legend()
        ax.set_ylabel("f(x)")
    ax.set_xlabel("x")
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    buf.seek(0)
    return Image(buf, width=WIDTH, height=WIDTH * 3 / 7)


def build_report(calc, simulation=None, summary=None):
    dist = get_distribution(calc["distribution"])
    story = [Paragraph("Probability Distribution Learning System", TITLE), text("Laporan perhitungan probabilitas (PDLS)"),
             text(f"Dibuat: {datetime.now():%d-%m-%Y %H:%M}"), Spacer(1, 10),
             Paragraph(f"Distribusi {dist.name}", H2),
             text(f"Kategori: {'Diskrit' if dist.category == 'discrete' else 'Kontinu'}"), text(dist.theory),
             Paragraph("Parameter input", H2)]
    story += [text(f"{s['label']}: {calc['parameters'][s['key']]:g}") for s in dist.params]
    story.append(Paragraph("Penyelesaian langkah demi langkah", H2))
    for i, step in enumerate(calc["steps"], 1):
        story.append(Paragraph(f"{i}. {step['title']}", _styles["Heading4"]))
        for line in step.get("latex", []):
            story += [formula(line), Spacer(1, 4)]
        if step.get("text"):
            story.append(text(step["text"]))
    story += [Paragraph("Hasil perhitungan", H2),
              text(f"Peluang = {calc['probability']:.10g} ({calc['percent']:.4f}%)"),
              Paragraph("Grafik", H2), chart_image(calc), Paragraph("Simulasi: teori dan hasil", H2)]
    if simulation:
        rows = [["Jumlah percobaan", "Teoretis", "Simulasi", "Selisih"],
                [f"{simulation['count']:,}", f"{simulation['theoretical']:.6f}", f"{simulation['empirical']:.6f}",
                 f"{abs(simulation['theoretical'] - simulation['empirical']):.6f}"]]
        story.append(Table(rows, colWidths=[WIDTH / 4] * 4, style=[
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey), ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    else:
        story.append(text("Belum ada simulasi untuk parameter ini."))
    story += [Paragraph("Rangkuman AI", H2), text(summary or "Rangkuman AI belum dibuat.")]
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                      title=f"PDLS - {dist.name}").build(story)
    buf.seek(0)
    return buf


def build_case_report(result):
    story = [Paragraph("Studi Kasus PDLS", TITLE),
             text(f"Konteks: {result['context']} | Tingkat: {result['level']} | {datetime.now():%d-%m-%Y}")]
    for i, case in enumerate(result["cases"], 1):
        calc = case["calculation"]
        story += [Paragraph(escape(f"{i}. {case['title']}"), H2), text(case["background"]), Spacer(1, 6),
                  text("Pertanyaan: " + case["question"])]
    story.append(Paragraph("Kunci jawaban dan pembahasan", H2))
    for i, case in enumerate(result["cases"], 1):
        calc = case["calculation"]
        story.append(Paragraph(f"Soal {i}: {calc['probability']:.6f} ({calc['percent']:.2f}%)", _styles["Heading3"]))
        for step in calc["steps"][:-1]:
            story.append(Paragraph(step["title"], _styles["Heading4"]))
            for line in step.get("latex", []):
                story += [formula(line), Spacer(1, 3)]
            if step.get("text"):
                story.append(text(step["text"]))
        story += [Paragraph("Kesimpulan", _styles["Heading4"]), text(case["conclusion"])]
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, title="Studi Kasus PDLS").build(story)
    buf.seek(0)
    return buf
