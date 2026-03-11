"""
SEO Audit Dashboard – Flask application entry point.
"""

import uuid
from flask import Flask, render_template, request, redirect, url_for, session, flash
from seo_analyzer import analyze

app = Flask(__name__)
app.secret_key = "seo-audit-dashboard-secret-key-change-in-production"

# In-memory store: { analysis_id -> result_dict }
_results: dict = {}


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def run_analysis():
    url = request.form.get("url", "").strip()
    if not url:
        flash("Please enter a URL to analyse.", "error")
        return redirect(url_for("index"))

    result = analyze(url)

    if "error" in result:
        flash(f"Analysis failed: {result['error']}", "error")
        return redirect(url_for("index"))

    analysis_id = str(uuid.uuid4())
    _results[analysis_id] = result

    # Keep store bounded
    if len(_results) > 200:
        oldest = next(iter(_results))
        del _results[oldest]

    return redirect(url_for("report", analysis_id=analysis_id))


@app.route("/report/<analysis_id>")
def report(analysis_id):
    result = _results.get(analysis_id)
    if result is None:
        flash("Report not found or expired. Please run a new analysis.", "error")
        return redirect(url_for("index"))
    return render_template("report.html", data=result, analysis_id=analysis_id)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
