import csv
import io
import json

from flask import Flask, abort, jsonify, render_template, request, send_file
from sqlalchemy import func, select
from werkzeug.exceptions import HTTPException

from backend.ai import ai_explanation, ai_summary, case_generator
from backend.ai.client import AIError, configured
from backend.calculations.formula_generator import CONTINUOUS_TYPES, DISCRETE_TYPES, formulas
from backend.calculations.probability_calculator import calculate, parse_query
from backend.database import AIResult, CalculationHistory, Distribution, SimulationHistory, init_db, key_of
from backend.distributions import REGISTRY, ValidationError, get_distribution
from backend.reports.pdf_report import build_case_report, build_report
from backend.simulation.common import simulate
from backend.visualization.chart_generator import chart_data
from config import Config


def create_app(database_url=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.json.sort_keys = False
    Session = init_db(database_url or Config.DATABASE_URL)
    infos = {k: d.info() for k, d in REGISTRY.items()}

    @app.context_processor
    def shared():
        return {"distributions": infos, "ai_ready": configured()}

    # ---------- halaman ----------
    def page(rule, template, **ctx):
        app.add_url_rule(rule, template, lambda: render_template(f"{template}.html", **ctx))

    for rule, tpl in [("/calculator", "calculator"), ("/visualization", "visualization"),
                      ("/simulation", "simulation"), ("/ai", "ai_assistant"), ("/about", "about"),
                      ("/history", "history")]:
        page(rule, tpl)
    page("/discrete", "discrete", category="discrete")
    page("/continuous", "continuous", category="continuous")
    page("/case-study", "case_study", contexts=case_generator.CONTEXTS)

    @app.get("/")
    def dashboard():
        with Session() as s:
            total = s.scalar(select(func.count()).select_from(CalculationHistory))
            sims = s.scalar(select(func.count()).select_from(SimulationHistory))
            recent = s.scalars(select(CalculationHistory).order_by(CalculationHistory.id.desc()).limit(5)).all()
            recent = [serialize(r) for r in recent]
        return render_template("dashboard.html", total=total, sims=sims, recent=recent)

    @app.get("/learn/<name>")
    def learn(name):
        if name not in REGISTRY:
            abort(404)
        return render_template("learn.html", d=infos[name])

    # ---------- util ----------
    def body():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValidationError("Body harus berupa objek JSON.")
        return data

    def serialize(row):
        stored = json.loads(row.parameters)
        return {"id": row.id, "distribution": row.distribution.name,
                "name": REGISTRY[row.distribution.name].name, "parameters": stored["parameters"],
                "query": stored["query"], "probability_type": row.probability_type,
                "result": row.result, "created_at": row.created_at.isoformat() + "Z"}

    def dist_id(s, name):
        return s.scalar(select(Distribution.id).where(Distribution.name == name))

    def load(s, calc_id):
        row = s.get(CalculationHistory, calc_id)
        if not row:
            abort(404, "Riwayat tidak ditemukan.")
        return row

    def latest_simulation(s, calc):
        row = s.scalar(select(SimulationHistory).where(
            SimulationHistory.distribution_id == dist_id(s, calc["distribution"]),
            SimulationHistory.parameters == key_of(calc["parameters"], calc["query"]),
        ).order_by(SimulationHistory.id.desc()).limit(1))
        return row and {"count": row.simulation_count, "theoretical": row.theoretical_result,
                        "empirical": row.empirical_result}

    def latest_summary(s, calc_id):
        return s.scalar(select(AIResult.summary).where(
            AIResult.calculation_id == calc_id, AIResult.summary.is_not(None)
        ).order_by(AIResult.id.desc()).limit(1))

    # ---------- API ----------
    @app.post("/api/calculate/<name>")
    def api_calculate(name):
        data = body()
        result = calculate(name, data.get("parameters"), data.get("query"))
        result["chart"] = chart_data(get_distribution(name), result["parameters"], result["query"])
        if data.get("save"):
            with Session.begin() as s:
                row = CalculationHistory(distribution_id=dist_id(s, name),
                                         parameters=key_of(result["parameters"], result["query"]),
                                         probability_type=result["query"]["type"], result=result["probability"])
                s.add(row)
                s.flush()
                result["id"] = row.id
        return jsonify(result)

    @app.post("/api/visualize/<name>")
    def api_visualize(name):
        data = body()
        dist = get_distribution(name)
        p = dist.parse(data.get("parameters"))
        query = parse_query(dist, p, data["query"]) if data.get("query") else None
        mean, var = dist.moments(p)
        return jsonify({"chart": chart_data(dist, p, query), "mean": mean, "variance": var,
                        "formulas": formulas(dist, p, query or {"type": "le"}),
                        "types": DISCRETE_TYPES if dist.category == "discrete" else CONTINUOUS_TYPES})

    @app.post("/api/simulation/<name>")
    def api_simulation(name):
        data = body()
        result = simulate(name, data.get("parameters"), data.get("query"), data.get("count"),
                          data.get("seed"), Config.MAX_SIMULATIONS)
        with Session.begin() as s:
            s.add(SimulationHistory(distribution_id=dist_id(s, name),
                                    parameters=key_of(result["parameters"], result["query"]),
                                    simulation_count=result["count"], theoretical_result=result["theoretical"],
                                    empirical_result=result["empirical"]))
        return jsonify(result)

    @app.post("/api/ai/summary")
    def api_summary():
        calc_id = body().get("calculation_id")
        if not isinstance(calc_id, int):
            raise ValidationError("calculation_id wajib diisi (simpan perhitungan terlebih dahulu).")
        with Session() as s:
            item = serialize(load(s, calc_id))
            calc = calculate(item["distribution"], item["parameters"], item["query"])
            sim = latest_simulation(s, calc)
        summary = ai_summary.summarize(calc, sim)
        with Session.begin() as s:
            s.add(AIResult(calculation_id=calc_id, summary=summary))
        return jsonify({"summary": summary, "probability": calc["probability"]})

    @app.post("/api/ai/explanation")
    def api_explanation():
        data = body()
        question = str(data.get("question", "")).strip()
        if not 3 <= len(question) <= 2000:
            raise ValidationError("Pertanyaan harus 3 sampai 2000 karakter.")
        history = data.get("history") if isinstance(data.get("history"), list) else []
        answer = ai_explanation.explain(question, history, data.get("context"))
        with Session.begin() as s:
            s.add(AIResult(explanation=f"T: {question}\nJ: {answer}"))
        return jsonify({"answer": answer})

    @app.post("/api/ai/case-study")
    def api_case():
        d = body()
        result = case_generator.generate(d.get("distribution"), d.get("level", "mudah"),
                                         d.get("count", 1), d.get("context", "Industri"))
        with Session.begin() as s:
            row = AIResult(case_study=json.dumps(result))
            s.add(row)
            s.flush()
            result["id"] = row.id
        return jsonify(result)

    @app.get("/api/case-study/<int:case_id>/pdf")
    def case_pdf(case_id):
        with Session() as s:
            row = s.get(AIResult, case_id)
            if not row or not row.case_study:
                abort(404, "Studi kasus tidak ditemukan.")
            result = json.loads(row.case_study)
        return send_file(build_case_report(result), "application/pdf", True, f"studi-kasus-{case_id}.pdf")

    def filtered(s):
        stmt = select(CalculationHistory).join(Distribution).order_by(CalculationHistory.id.desc())
        if name := request.args.get("distribution"):
            stmt = stmt.where(Distribution.name == name)
        rows = [serialize(r) for r in s.scalars(stmt)]
        if term := request.args.get("q", "").strip().lower():
            rows = [r for r in rows if term in json.dumps(r).lower()]
        return rows

    @app.get("/api/history")
    def api_history():
        with Session() as s:
            return jsonify(filtered(s)[:500])

    @app.get("/api/history/export.csv")
    def history_csv():
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(["id", "distribusi", "parameter", "pertanyaan", "hasil", "waktu_utc"])
        with Session() as s:
            for r in filtered(s):
                writer.writerow([r["id"], r["name"], json.dumps(r["parameters"]), json.dumps(r["query"]),
                                 r["result"], r["created_at"]])
        return send_file(io.BytesIO(out.getvalue().encode("utf-8-sig")), "text/csv", True, "riwayat-pdls.csv")

    @app.get("/api/history/<int:calc_id>")
    def history_detail(calc_id):
        with Session() as s:
            item = serialize(load(s, calc_id))
            calc = calculate(item["distribution"], item["parameters"], item["query"])
            calc.update(id=calc_id, created_at=item["created_at"], summary=latest_summary(s, calc_id),
                        simulation=latest_simulation(s, calc))
        calc["chart"] = chart_data(get_distribution(calc["distribution"]), calc["parameters"], calc["query"])
        return jsonify(calc)

    @app.delete("/api/history/<int:calc_id>")
    def history_delete(calc_id):
        with Session.begin() as s:
            s.delete(load(s, calc_id))
        return jsonify({"deleted": calc_id})

    @app.get("/api/history/<int:calc_id>/pdf")
    def history_pdf(calc_id):
        with Session() as s:
            item = serialize(load(s, calc_id))
            calc = calculate(item["distribution"], item["parameters"], item["query"])
            pdf = build_report(calc, latest_simulation(s, calc), latest_summary(s, calc_id))
        return send_file(pdf, "application/pdf", True, f"pdls-{calc['distribution']}-{calc_id}.pdf")

    # ---------- error ----------
    @app.errorhandler(ValidationError)
    def invalid(e):
        return jsonify({"error": str(e)}), 400

    @app.errorhandler(AIError)
    def ai_failed(e):
        return jsonify({"error": str(e)}), e.status

    @app.errorhandler(Exception)
    def unexpected(e):
        if isinstance(e, HTTPException):
            if request.path.startswith("/api/"):
                return jsonify({"error": e.description}), e.code
            return e
        app.logger.exception("Kesalahan tak terduga")
        return jsonify({"error": "Terjadi kesalahan pada server."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    import os
    app.run(host="127.0.0.1", port=5000, debug=os.getenv("FLASK_DEBUG") == "1")
