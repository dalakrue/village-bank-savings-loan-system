"""Staff screens: bank reports.

Reports are computed from the real data by
app/services/report_service.py — this blueprint only picks the
month and renders the page. The monthly report is printable
(see static/css/print.css).
"""

from datetime import date

from flask import Blueprint, current_app, render_template, request

from app.routes.auth import login_required
from app.services.report_service import ReportService

reports_bp = Blueprint("reports", __name__)


def _reports():
    return ReportService(current_app.extensions["repo"])


@reports_bp.route("/reports")
@login_required
def report_index():
    today = date.today()
    try:
        year = int(request.args.get("year", today.year))
        month = int(request.args.get("month", today.month))
    except ValueError:
        year, month = today.year, today.month
    if month < 1 or month > 12:
        year, month = today.year, today.month
    service = _reports()
    summary = service.monthly_summary(year, month)
    overview = service.loan_overview()
    return render_template("reports/index.html", summary=summary,
                           overview=overview, year=year, month=month)
