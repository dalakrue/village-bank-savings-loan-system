"""Staff screens: customer list and editing a customer.

The customer detail page and the new-customer form stay in
routes/accounts.py (they were built in Phase 1/2) — this
blueprint only adds what was missing: a full customer list
with village filter, and editing a customer. All validation
lives in app/services/customer_service.py.
"""

from flask import Blueprint, current_app, flash, redirect, render_template, \
    request, url_for

from app.routes.auth import current_actor, login_required
from app.services.customer_service import CustomerService

customers_bp = Blueprint("customers", __name__)


def _repo():
    return current_app.extensions["repo"]


@customers_bp.route("/customers")
@login_required
def customer_list():
    repo = _repo()
    query = request.args.get("q", "").strip()
    village = request.args.get("village", "").strip()
    customers = (repo.search_customers(query) if query
                 else repo.list_customers())
    if village:
        customers = [c for c in customers if c.village == village]
    villages = sorted({c.village for c in repo.list_customers() if c.village})
    accounts = {a.customer_id: a for a in repo.list_accounts()}
    return render_template("customers/list.html", customers=customers,
                           query=query, village=village,
                           villages=villages, accounts=accounts)


@customers_bp.route("/customers/<int:customer_id>/edit",
                    methods=["GET", "POST"])
@login_required
def edit_customer(customer_id):
    repo = _repo()
    customer = repo.get_customer(customer_id)
    if customer is None:
        flash("Customer not found.")
        return redirect(url_for("customers.customer_list"))
    if request.method == "POST":
        try:
            CustomerService(repo).update_customer(
                customer_id,
                request.form.get("name", ""),
                request.form.get("village", ""),
                request.form.get("phone", ""),
                request.form.get("id_card", ""),
                actor=current_actor())
            flash("Customer updated.")
            return redirect(url_for("accounts.customer_detail",
                                    customer_id=customer_id))
        except ValueError as exc:
            flash(str(exc))
            customer = repo.get_customer(customer_id)
    return render_template("customers/edit.html", customer=customer)
