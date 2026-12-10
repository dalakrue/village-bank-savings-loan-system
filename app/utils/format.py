"""Money and date helpers for the Village Bank system.

Money is shown the way a Myanmar bank statement shows it:
thousands separated by commas, exactly 2 decimal places, and
the kyat suffix "Ks" — e.g. 1,500,000.00 Ks. The raw Decimal is
never changed by formatting; this only changes how it looks.
"""

import calendar
from datetime import date, datetime
from decimal import Decimal


def format_money(value) -> str:
    """1,500,000.00 — commas, 2 decimals, no currency suffix."""
    amount = Decimal(str(value)) if value is not None else Decimal("0.00")
    return f"{amount:,.2f}"


def format_kyat(value) -> str:
    """1,500,000.00 Ks — the format used on every staff screen."""
    return f"{format_money(value)} Ks"


def parse_date(value):
    """Parse a 'YYYY-MM-DD' (or datetime) value to a date, or None."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()[:10]
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


def add_months(day: date, months: int) -> date:
    """Add whole calendar months to a date (31 Jan + 1 month = 28 Feb)."""
    month = day.month - 1 + months
    year = day.year + month // 12
    month = month % 12 + 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last))


def loan_due_date(start_date, months: int):
    """The date the last repayment is due: start date + months."""
    start = parse_date(start_date)
    if start is None:
        return None
    return add_months(start, int(months))


def months_overdue(start_date, months: int, today=None) -> int:
    """Whole months past the due date (0 if not yet due)."""
    due = loan_due_date(start_date, months)
    if due is None:
        return 0
    today = today or date.today()
    if today <= due:
        return 0
    return (today.year - due.year) * 12 + (today.month - due.month) + (
        1 if today.day > due.day else 0)
