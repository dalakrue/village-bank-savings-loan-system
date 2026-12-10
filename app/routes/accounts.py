"""Staff screens: customers, savings accounts, deposit, withdraw."""

from flask import Blueprint, current_app, flash, redirect, render_template, \
    request, url_for

from app.models import Customer
from app.routes.auth import login_required
from app.services.savings_service import SavingsService

accounts_bp = Blueprint("accounts", __name__)


def _repo():
    return current_app.extensions["repo"]


def _savings():
    return SavingsService(_repo())


@accounts_bp.route("/")
@login_required
def dashboard():
    repo = _repo()
    return render_template("dashboard.html",
                           customers=repo.list_customers(),
                           accounts=repo.list_accounts(),
                           loans=repo.list_loans())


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
            return redirect(url_for("accounts.dashboard"))
    return render_template("new_customer.html")


@accounts_bp.route("/accounts/new", methods=["GET", "POST"])
@login_required
def new_account():
    repo = _repo()
    if request.method == "POST":
        try:
            account = _savings().open_account(
                int(request.form["customer_id"]),
                request.form.get("rate_percent", "6.00"))
            flash(f"Account {account.account_no} opened.")
            return redirect(url_for("accounts.account_detail",
                                    account_no=account.account_no))
        except ValueError as exc:
            flash(str(exc))
    return render_template("new_account.html",
                           customers=repo.list_customers())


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
                _savings().deposit(account_no, request.form["amount"])
                flash("Deposit saved.")
            elif action == "withdraw":
                _savings().withdraw(account_no, request.form["amount"])
                flash("Withdrawal saved.")
            elif action == "interest":
                _savings().apply_interest(account_no,
                                          int(request.form["days"]))
                flash("Interest added.")
            account = repo.get_account(account_no)
        except ValueError as exc:
            flash(str(exc))
    customer = repo.get_customer(account.customer_id)
    return render_template("account.html", account=account,
                           customer=customer,
                           transactions=repo.list_transactions(account_no))
