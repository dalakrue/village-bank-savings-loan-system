"""Monthly interest posting for the Village Bank system (Phase 4).

One staff action, once a month: "Post monthly interest" pays
every ACTIVE savings account its interest for that calendar
month, using the same COBOL SAVINT formula as the per-account
interest button (interest.py: principal * rate * days / 36500,
days = the days in that month). Each payment is an INTEREST
transaction on the account, and the whole run is recorded in
INTEREST_POSTING plus one AUDIT_LOG row.

Idempotency: the month ('YYYY-MM') is the primary key of
INTEREST_POSTING, and post_monthly_interest() checks it first
— posting the same month twice returns the first run's
summary and changes no balance. A month with no active
accounts (or no interest due) still records a posting, so
the "already posted" answer stays honest.
"""

import calendar
from datetime import date
from decimal import Decimal

from app.models import InterestPosting, Transaction
from app.services.audit_service import AuditService
from app.services.interest import savings_interest, to_money


def days_in_month(year, month):
    """Days in a calendar month (28–31)."""
    return calendar.monthrange(int(year), int(month))[1]


def post_monthly_interest(repo, year, month, actor="staff"):
    """Post interest for one month. Returns a dict:
      posted: True if this call posted, False if the month was
        already posted (balances untouched)
      month: 'YYYY-MM'
      days, accounts_count, total_interest: the run's figures
      lines: one dict per account paid (account_no, customer,
        balance_before, interest)
    Raises ValueError for an invalid month.
    """
    year, month = int(year), int(month)
    if month < 1 or month > 12:
        raise ValueError("Month must be between 1 and 12.")
    month_key = f"{year:04d}-{month:02d}"
    existing = repo.get_interest_posting(month_key)
    if existing is not None:
        return {
            "posted": False,
            "month": month_key,
            "days": existing.days,
            "accounts_count": existing.accounts_count,
            "total_interest": existing.total_interest,
            "lines": [],
        }
    days = days_in_month(year, month)
    lines = []
    total = Decimal("0.00")
    for account in repo.list_accounts():
        if account.status != "ACTIVE" or account.balance <= 0:
            continue
        interest = savings_interest(account.balance,
                                    account.rate_percent, days)
        if interest <= 0:
            continue
        before = account.balance
        account.balance = to_money(account.balance + interest)
        repo.save_account(account)
        repo.add_transaction(Transaction(
            account_no=account.account_no, txn_type="INTEREST",
            amount=interest, balance_after=account.balance,
            note=f"Monthly interest for {month_key} ({days} days at "
                 f"{account.rate_percent}%)"))
        total = to_money(total + interest)
        lines.append({
            "account_no": account.account_no,
            "customer_id": account.customer_id,
            "balance_before": before,
            "interest": interest,
        })
    posting = repo.save_interest_posting(InterestPosting(
        month=month_key, days=days, accounts_count=len(lines),
        total_interest=total, posted_by=actor or "staff"))
    AuditService(repo).record(
        actor or "staff", "INTEREST_POSTED", "SYSTEM", month_key,
        f"Monthly interest posted for {month_key}: "
        f"{len(lines)} accounts, {total:,.2f} Ks total.")
    return {
        "posted": True,
        "month": posting.month,
        "days": posting.days,
        "accounts_count": posting.accounts_count,
        "total_interest": posting.total_interest,
        "lines": lines,
    }


def interest_posting_history(repo):
    """Every posting, newest month first (for the interest page)."""
    return repo.list_interest_postings()


def current_month():
    """(year, month) for today — the default on the interest page."""
    today = date.today()
    return today.year, today.month
