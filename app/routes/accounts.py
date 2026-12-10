"""Staff screens: customers, savings accounts, deposit, withdraw.

Dashboard search (?q=) uses the repository search, so it works
on SQLite and on IBM i without a new code path.
"""

from decimal import Decimal, InvalidOperation

from flask import Blueprint, current_app, flash, redirect, render_template, \
    request, url_for

from app.models import Customer
from app.routes.auth import current_actor, login_required
from app.services.audit_service import AuditService
from app.services.report_service import ReportService
from app.services.savings_service import SavingsService
from app.services.statement_service import StatementService

accounts_bp = Blueprint("accounts", __name__)


def _repo():
    return current_app.extensions["repo"]


def _savings():
    return SavingsService(_repo())


@accounts_bp.route("/")
@login_required
def dashboard():
    repo = _repo()
    query = request.args.get("q", "").strip()
    customers = (repo.search_customers(query) if query
                 else repo.list_customers())
    accounts = repo.list_accounts()
    loans = repo.list_loans()
    # Totals come from ReportService (one place for every report
    # number on the dashboard) — the search still filters the
    # customer table below, so "customers" here is the filtered
    # count and the summary keeps the true bank total.
    summary = ReportService(repo).dashboard_summary()
    totals = dict(summary)
    totals["customers"] = len(customers)
    customer_names = {c.customer_id: c.name for c in repo.list_customers()}
    return render_template("dashboard.html", customers=customers,
                           accounts=accounts, loans=loans,
                           query=query, totals=totals,
                           customer_names=customer_names)


@accounts_bp.route("/customers/<int:customer_id>")
@login_required
def customer_detail(customer_id):
    repo = _repo()
    customer = repo.get_customer(customer_id)
    if customer is None:
        flash("Customer not found.")
        return redirect(url_for("accounts.dashboard"))
    accounts = [a for a in repo.list_accounts()
                if a.customer_id == customer_id]
    loans = [l for l in repo.list_loans()
             if l.customer_id == customer_id]
    return render_template("customer.html", customer=customer,
                           accounts=accounts, loans=loans)


@accounts_bp.route("/customers/new", methods=["GET", "POST"])
@login_required
def new_customer():
    if request.method == "POST":
        customer = Customer(name=request.form["name"].strip(),
                            village=request.form["village"].strip(),
                            phone=request.form.get("phone", "").strip(),
                            id_card=request.form.get("id_card", "").strip())
        if not customer.name or not customer.village:
            flash("Name and village are required.")
        else:
            _repo().save_customer(customer)
            AuditService(_repo()).record(
                current_actor(), "CUSTOMER_CREATED", "CUSTOMER",
                customer.customer_id,
                f"Customer {customer.customer_id} created: "
                f"{customer.name}, {customer.village}.")
            return redirect(url_for("accounts.dashboard"))
    return render_template("new_customer.html")


@accounts_bp.route("/accounts/new", methods=["GET", "POST"])
@login_required
def new_account():
    repo = _repo()
    if request.method == "POST":
        try:
            try:
                rate = Decimal(str(request.form.get("rate_percent", "6.00")))
            except InvalidOperation as exc:
                raise ValueError("Rate must be a number.") from exc
            if rate < 0 or rate > 100:
                raise ValueError("Rate must be between 0 and 100.")
            account = _savings().open_account(
                int(request.form["customer_id"]), rate,
                actor=current_actor())
            flash(f"Account {account.account_no} opened.")
            return redirect(url_for("accounts.account_detail",
                                    account_no=account.account_no))
        except ValueError as exc:
            flash(str(exc))
    return render_template("new_account.html",
                           customers=repo.list_customers())


@accounts_bp.route("/accounts/<account_no>/statement")
@login_required
def account_statement(account_no):
    """Printable bank statement for one account."""
    statement = StatementService(_repo()).account_statement(account_no)
    if statement is None:
        flash("Account not found.")
        return redirect(url_for("accounts.dashboard"))
    return render_template("accounts/statement.html",
                           statement=statement)


@accounts_bp.route("/accounts/<account_no>", methods=["GET", "POST"])
@login_required
def account_detail(account_no):
    repo = _repo()
    account = repo.get_account(account_no)
    if account is None:
        flash("Account not found.")
        return redirect(url_for("accounts.dashboard"))
    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action == "deposit":
                _savings().deposit(account_no, request.form["amount"],
                                   actor=current_actor())
                flash("Deposit saved.")
            elif action == "withdraw":
                _savings().withdraw(account_no, request.form["amount"],
                                    actor=current_actor())
                flash("Withdrawal saved.")
            elif action == "interest":
                _savings().apply_interest(account_no,
                                          int(request.form["days"]),
                                          actor=current_actor())
                flash("Interest added.")
            elif action == "close":
                _savings().close_account(account_no,
                                         actor=current_actor())
                flash("Account closed.")
            account = repo.get_account(account_no)
        except ValueError as exc:
            flash(str(exc))
    customer = repo.get_customer(account.customer_id)
    statement = StatementService(repo).account_statement(account_no)
    return render_template("account.html", account=account,
                           customer=customer, statement=statement,
                           transactions=repo.list_transactions(account_no))
