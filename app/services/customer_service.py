"""Customer rules for the Village Bank system.

Only validation lives here — the data itself is stored by the
repository (SQLite or IBM i). Name and village are required;
phone and ID card are optional, as on the new-customer form.
"""

from app.models import Customer
from app.services.audit_service import AuditService


class CustomerService:
    def __init__(self, repo):
        self.repo = repo

    def update_customer(self, customer_id, name, village, phone="",
                        id_card="", actor="staff") -> Customer:
        """Update an existing customer. Raises ValueError if the
        customer does not exist or name/village are blank."""
        customer = self.repo.get_customer(customer_id)
        if customer is None:
            raise ValueError("Customer not found.")
        name = (name or "").strip()
        village = (village or "").strip()
        if not name or not village:
            raise ValueError("Name and village are required.")
        customer.name = name
        customer.village = village
        customer.phone = (phone or "").strip()
        customer.id_card = (id_card or "").strip()
        customer = self.repo.update_customer(customer)
        AuditService(self.repo).record(
            actor, "CUSTOMER_UPDATED", "CUSTOMER", customer_id,
            f"Customer {customer_id} updated: {name}, {village}.")
        return customer
