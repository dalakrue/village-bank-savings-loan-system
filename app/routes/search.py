"""Global search (Phase 4).

One search box in the top bar finds customers by name,
village or phone AND savings accounts by account number.
It reuses the repository search methods, so it works on
SQLite and on IBM i without a new code path.
"""

from flask import Blueprint, current_app, render_template, request

from app.routes.auth import login_required

search_bp = Blueprint("search", __name__)


def _repo():
    return current_app.extensions["repo"]


@search_bp.route("/search")
@login_required
def search():
    query = request.args.get("q", "").strip()
    customers = []
    accounts = []
    customer_names = {}
    if query:
        repo = _repo()
        customers = repo.search_customers(query)
        accounts = repo.search_accounts(query)
        customer_names = {c.customer_id: c.name
                          for c in repo.list_customers()}
    return render_template("search/results.html", query=query,
                           customers=customers, accounts=accounts,
                           customer_names=customer_names)
