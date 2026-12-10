"""Staff screens: new loan, loan detail, repayment."""

from flask import Blueprint, current_app, flash, redirect, render_template, \
    request, url_for

from app.routes.auth import login_required
from app.services.interest import repayment_schedule
from app.services.loan_service import LoanService
from app.services.report_service import ReportService

loans_bp = Blueprint("loans", __name__)


def _repo():
    return current_app.extensions["repo"]


def _loans():
    return LoanService(_repo())


@loans_bp.route("/loans")
@login_required
def loan_list():
    """Every loan with repaid / remaining / overdue state."""
    return render_template("loans/list.html",
                           overview=ReportService(_repo()).loan_overview())


@loans_bp.route("/loans/new", methods=["GET", "POST"])
@login_required
def new_loan():
    repo = _repo()
    if request.method == "POST":
        try:
            loan = _loans().create_loan(
                int(request.form["customer_id"]),
                request.form["account_no"].strip(),
                request.form["principal"],
                request.form.get("rate_percent", "12.00"),
                int(request.form["months"]))
            flash(f"Loan {loan.loan_id} created. "
                  f"Monthly payment: {loan.monthly_payment} MMK.")
            return redirect(url_for("loans.loan_detail",
                                    loan_id=loan.loan_id))
        except ValueError as exc:
            flash(str(exc))
    return render_template("new_loan.html",
                           customers=repo.list_customers(),
                           accounts=repo.list_accounts())


@loans_bp.route("/loans/<int:loan_id>", methods=["GET", "POST"])
@login_required
def loan_detail(loan_id):
    repo = _repo()
    loan = repo.get_loan(loan_id)
    if loan is None:
        flash("Loan not found.")
        return redirect(url_for("accounts.dashboard"))
    if request.method == "POST":
        try:
            _loans().record_repayment(loan_id, request.form["amount"])
            flash("Repayment recorded.")
            loan = repo.get_loan(loan_id)
        except ValueError as exc:
            flash(str(exc))
    return render_template("loan.html", loan=loan,
                           customer=repo.get_customer(loan.customer_id),
                           repaid=repo.total_repaid(loan_id),
                           remaining=_loans().remaining_due(loan_id),
                           schedule=repayment_schedule(
                               loan.principal, loan.rate_percent,
                               loan.months),
                           transactions=repo.list_transactions(
                               loan.account_no))
