"""Audit log for the Village Bank system (Phase 4).

One place that records "who did what, when, to which record".
Services call AuditService.record() after a successful action;
the audit route reads the rows back. This never duplicates
TRANSACTION: that table is the money trail per account, this
one is the staff-action trail for the whole bank — including
actions that move no money (customer edits, password changes).
"""

from app.models import AuditLog


class AuditService:
    def __init__(self, repo):
        self.repo = repo

    def record(self, actor, action, entity_type, entity_id, detail):
        """Write one audit row. `actor` is the staff username
        (from the login session); `action` is one of the verbs
        below; `entity_id` is the customer id, account number or
        loan id the action touched ('' for bank-wide actions)."""
        return self.repo.add_audit(AuditLog(
            actor=actor or "staff", action=action,
            entity_type=entity_type, entity_id=str(entity_id or ""),
            detail=detail))

    def recent(self, limit=100, action=None, actor=None,
               date_from=None, date_to=None):
        """Newest audit rows first, with the same filters the
        audit page offers."""
        return self.repo.list_audit(limit=limit, action=action,
                                    actor=actor, date_from=date_from,
                                    date_to=date_to)


# Action verbs used across the app. Services and routes import
# these instead of spelling the strings by hand, so the audit
# page filter list and the writers can never drift apart.
ACTIONS = [
    "DEPOSIT", "WITHDRAW", "INTEREST", "ACCOUNT_OPENED",
    "ACCOUNT_CLOSED", "LOAN_CREATED", "LOAN_REPAY",
    "CUSTOMER_CREATED", "CUSTOMER_UPDATED", "INTEREST_POSTED",
    "PASSWORD_CHANGED",
]
