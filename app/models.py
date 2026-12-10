"""Data models for the Village Bank system.

One dataclass per table. These are the same tables in SQLite
(db/schema.sql) and on IBM i (db/ibmi-ddl.sql, library THET1).
Money fields are decimal.Decimal, never float.
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class Customer:
    customer_id: Optional[int] = None
    name: str = ""
    village: str = ""
    phone: str = ""
    id_card: str = ""
    created_at: Optional[str] = None


@dataclass
class SavingsAccount:
    account_no: str = ""
    customer_id: int = 0
    balance: Decimal = Decimal("0.00")
    rate_percent: Decimal = Decimal("6.00")
    opened_at: Optional[str] = None
    status: str = "ACTIVE"


@dataclass
class Loan:
    loan_id: Optional[int] = None
    customer_id: int = 0
    account_no: str = ""
    principal: Decimal = Decimal("0.00")
    rate_percent: Decimal = Decimal("12.00")
    months: int = 0
    monthly_payment: Decimal = Decimal("0.00")
    start_date: Optional[str] = None
    status: str = "ACTIVE"


@dataclass
class Transaction:
    txn_id: Optional[int] = None
    account_no: str = ""
    loan_id: Optional[int] = None
    txn_type: str = ""  # DEPOSIT, WITHDRAW, INTEREST, LOAN_DISBURSE, LOAN_REPAY
    amount: Decimal = Decimal("0.00")
    balance_after: Decimal = Decimal("0.00")
    txn_at: Optional[str] = None
    note: str = ""


@dataclass
class AuditLog:
    """One staff action: who did what, when, to which record.

    This is NOT a copy of Transaction — Transaction is the money
    trail per account; AuditLog is the staff-action trail for
    the whole bank, including actions that move no money
    (customer edits, password changes, interest postings).
    """
    audit_id: Optional[int] = None
    actor: str = ""        # staff username, e.g. "staff" or "admin"
    action: str = ""       # DEPOSIT, WITHDRAW, LOAN_CREATED, ...
    entity_type: str = ""  # CUSTOMER, ACCOUNT, LOAN, SYSTEM
    entity_id: str = ""    # customer_id / account_no / loan_id
    detail: str = ""       # human-readable "what happened"
    created_at: Optional[str] = None


@dataclass
class InterestPosting:
    """One monthly interest posting. `month` is the primary key
    ('YYYY-MM'), so a month can never be posted twice."""
    month: str = ""            # 'YYYY-MM'
    days: int = 0              # days in that month
    accounts_count: int = 0    # accounts that earned interest
    total_interest: Decimal = Decimal("0.00")
    posted_by: str = ""
    posted_at: Optional[str] = None
