"""Staff screen: full transaction history for the whole bank.

One list, newest first, with filters for type, account and
date — the audit trail the dashboard's "recent transactions"
is a short version of. Uses repository.list_all_transactions,
so it works on SQLite and on IBM i without a new code path.
"""

from flask import Blueprint, current_app, render_template, request

from app.routes.auth import login_required

transactions_bp = Blueprint("transactions", __name__)

TXN_TYPES = ["DEPOSIT", "WITHDRAW", "INTEREST", "LOAN_DISBURSE",
             "LOAN_REPAY"]


def _repo():
    return current_app.extensions["repo"]


@transactions_bp.route("/transactions")
@login_required
def transaction_list():
    repo = _repo()
    txn_type = request.args.get("type", "").strip() or None
    account_no = request.args.get("account", "").strip() or None
    date_from = request.args.get("from", "").strip() or None
    date_to = request.args.get("to", "").strip() or None
    if txn_type not in TXN_TYPES:
        txn_type = None
    transactions = repo.list_all_transactions(
        limit=200, txn_type=txn_type, account_no=account_no,
        date_from=date_from, date_to=date_to)
    customers = {c.customer_id: c for c in repo.list_customers()}
    accounts = {a.account_no: a for a in repo.list_accounts()}
    return render_template(
        "transactions/list.html", transactions=transactions,
        txn_type=txn_type, account_no=account_no,
        date_from=date_from, date_to=date_to,
        txn_types=TXN_TYPES, customers=customers, accounts=accounts)
