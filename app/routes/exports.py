"""CSV exports and the printable passbook (Phase 4).

Exports are plain CSV built from the real repository data —
customers, loans and transactions — so staff can open them
in Excel or LibreOffice. The passbook is the printable
per-account book (print CSS in static/css/print.css), reusing
the same statement data as the account statement page.
"""

import csv
import io

from flask import Blueprint, current_app, render_template, Response, \
    request

from app.routes.auth import login_required
from app.services.loan_service import LoanService
from app.services.report_service import ReportService
from app.services.statement_service import StatementService

exports_bp = Blueprint("exports", __name__)


def _repo():
    return current_app.extensions["repo"]


def _csv_response(filename, header, rows):
    """Build a CSV in memory and send it as a download."""
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(header)
    writer.writerows(rows)
    return Response(
        buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition":
                 f'attachment; filename="{filename}"'})


@exports_bp.route("/export/customers.csv")
@login_required
def export_customers():
    rows = [[c.customer_id, c.name, c.village, c.phone, c.id_card,
             c.created_at or ""]
            for c in _repo().list_customers()]
    return _csv_response(
        "customers.csv",
        ["customer_id", "name", "village", "phone", "id_card",
         "created_at"],
        rows)


@exports_bp.route("/export/loans.csv")
@login_required
def export_loans():
    repo = _repo()
    overview = ReportService(repo).loan_overview()
    rows = [[row["loan"].loan_id, row["loan"].customer_id,
             row["customer"].name if row["customer"] else "",
             row["loan"].account_no, f"{row['loan'].principal:.2f}",
             f"{row['loan'].rate_percent:.2f}", row["loan"].months,
             f"{row['loan'].monthly_payment:.2f}",
             f"{row['repaid']:.2f}", f"{row['remaining']:.2f}",
             row["loan"].start_date or "", row["loan"].status]
            for row in overview]
    return _csv_response(
        "loans.csv",
        ["loan_id", "customer_id", "customer_name", "account_no",
         "principal", "rate_percent", "months", "monthly_payment",
         "repaid", "remaining", "start_date", "status"],
        rows)


@exports_bp.route("/export/transactions.csv")
@login_required
def export_transactions():
    repo = _repo()
    txn_type = request.args.get("type", "").strip() or None
    account_no = request.args.get("account", "").strip() or None
    rows = [[t.txn_id, t.account_no, t.loan_id or "", t.txn_type,
             f"{t.amount:.2f}", f"{t.balance_after:.2f}",
             t.txn_at or "", t.note]
            for t in repo.list_all_transactions(
                limit=2000, txn_type=txn_type, account_no=account_no)]
    return _csv_response(
        "transactions.csv",
        ["txn_id", "account_no", "loan_id", "txn_type", "amount",
         "balance_after", "txn_at", "note"],
        rows)


@exports_bp.route("/accounts/<account_no>/passbook")
@login_required
def account_passbook(account_no):
    """Printable passbook for one savings account."""
    statement = StatementService(_repo()).account_statement(account_no)
    if statement is None:
        from flask import flash, redirect, url_for
        flash("Account not found.")
        return redirect(url_for("accounts.dashboard"))
    return render_template("accounts/passbook.html",
                           statement=statement)
