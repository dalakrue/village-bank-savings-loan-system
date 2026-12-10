"""Staff screens: new loan, loan detail, repayment, eligibility.

Before a loan is created, the eligibility check
(app/services/loan_eligibility.py) runs on the real data: a
REJECT verdict blocks the loan and shows the reasons; PASS
and REVIEW create it. The loan detail page shows the same
check for the loan as it stands.
"""

from flask import Blueprint, current_app, flash, redirect, render_template, \
    request, url_for

from app.routes.auth import current_actor, login_required
from app.services.interest import repayment_schedule
from app.services.loan_eligibility import check_eligibility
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


@loans_bp.route("/loans/eligibility")
@login_required
def loan_eligibility():
    """Standalone eligibility check (GET): fill in the loan
    figures and see Pass / Review / Reject with reasons,
    before deciding to create the loan."""
    repo = _repo()
    result = None
    form = {
        "customer_id": request.args.get("customer_id", ""),
        "account_no": request.args.get("account_no", ""),
        "principal": request.args.get("principal", ""),
        "rate_percent": request.args.get("rate_percent", "12.00"),
        "months": request.args.get("months", "12"),
    }
    if request.args.get("check"):
        try:
            result = check_eligibility(
                repo, int(form["customer_id"]), form["account_no"],
                form["principal"], form["rate_percent"],
                int(form["months"]))
        except (ValueError, TypeError) as exc:
            flash(str(exc))
    return render_template("loans/eligibility.html",
                           customers=repo.list_customers(),
                           accounts=repo.list_accounts(),
                           form=form, result=result)


@loans_bp.route("/loans/new", methods=["GET", "POST"])
@login_required
def new_loan():
    repo = _repo()
    eligibility = None
    if request.method == "POST":
        try:
            customer_id = int(request.form["customer_id"])
            account_no = request.form["account_no"].strip()
            principal = request.form["principal"]
            rate = request.form.get("rate_percent", "12.00")
            months = int(request.form["months"])
            # Eligibility runs first, on the real data. A REJECT
            # blocks the loan — the reasons are shown on the form.
            eligibility = check_eligibility(
                repo, customer_id, account_no, principal, rate, months)
            if eligibility["verdict"] == "REJECT":
                for reason in eligibility["reasons"]:
                    flash("Eligibility REJECT: " + reason)
            else:
                loan = _loans().create_loan(
                    customer_id, account_no, principal, rate, months,
                    actor=current_actor())
                flash(f"Loan {loan.loan_id} created "
                      f"(eligibility: {eligibility['verdict']}). "
                      f"Monthly payment: {loan.monthly_payment} MMK.")
                return redirect(url_for("loans.loan_detail",
                                        loan_id=loan.loan_id))
        except ValueError as exc:
            flash(str(exc))
    return render_template("new_loan.html",
                           customers=repo.list_customers(),
                           accounts=repo.list_accounts(),
                           eligibility=eligibility)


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
            _loans().record_repayment(loan_id, request.form["amount"],
                                      actor=current_actor())
            flash("Repayment recorded.")
            loan = repo.get_loan(loan_id)
        except ValueError as exc:
            flash(str(exc))
    # The eligibility check for this loan as it stands (the
    # loan itself is not counted against the customer).
    try:
        eligibility = check_eligibility(
            repo, loan.customer_id, loan.account_no, loan.principal,
            loan.rate_percent, loan.months, exclude_loan_id=loan.loan_id)
    except ValueError:
        eligibility = None
    return render_template("loan.html", loan=loan,
                           customer=repo.get_customer(loan.customer_id),
                           repaid=repo.total_repaid(loan_id),
                           remaining=_loans().remaining_due(loan_id),
                           schedule=repayment_schedule(
                               loan.principal, loan.rate_percent,
                               loan.months),
                           transactions=repo.list_transactions(
                               loan.account_no),
                           eligibility=eligibility)
