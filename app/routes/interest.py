"""Admin screen: monthly interest posting (Phase 4).

One staff action, once a month: pay every ACTIVE savings
account its interest for that calendar month (COBOL SAVINT
formula, days = the days in the month). Posting the same
month twice is impossible — the service returns the first
run's summary and changes no balance (idempotency).
"""

from datetime import date

from flask import Blueprint, current_app, flash, render_template, request

from app.routes.auth import admin_required, current_actor
from app.services.interest_posting import (
    current_month, interest_posting_history, post_monthly_interest)

interest_bp = Blueprint("interest", __name__)


def _repo():
    return current_app.extensions["repo"]


@interest_bp.route("/interest", methods=["GET", "POST"])
@admin_required
def interest_index():
    year, month = current_month()
    summary = None
    if request.method == "POST":
        try:
            year = int(request.form.get("year", year))
            month = int(request.form.get("month", month))
            summary = post_monthly_interest(
                _repo(), year, month, actor=current_actor())
            if summary["posted"]:
                flash(f"Interest posted for {summary['month']}: "
                      f"{summary['accounts_count']} accounts, "
                      f"{summary['total_interest']:,.2f} Ks total.")
            else:
                flash(f"Interest for {summary['month']} was already "
                      f"posted ({summary['accounts_count']} accounts, "
                      f"{summary['total_interest']:,.2f} Ks) — "
                      "nothing was posted again.")
        except ValueError as exc:
            flash(str(exc))
    return render_template(
        "interest/index.html", year=year, month=month,
        today=date.today(), summary=summary,
        history=interest_posting_history(_repo()))
