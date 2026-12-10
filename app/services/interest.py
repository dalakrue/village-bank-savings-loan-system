"""Interest maths for the Village Bank system.

Pure Python, no Flask, no database. The formulas here are identical
to the COBOL programs in src/cobol/ (SAVINT, LOANINT). Change a
formula in both places, and in tests/test_interest.py.

Money is decimal.Decimal, rounded ROUND_HALF_UP to 2 places.
Never float for money.
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENT = Decimal("0.01")


def _dec(value) -> Decimal:
    """Decimal() that raises ValueError (not InvalidOperation) on
    bad input, so web routes can catch it with one except clause."""
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Not a number: {value!r}") from exc


def to_money(value) -> Decimal:
    """Round any number to exact money (2 decimal places)."""
    return _dec(value).quantize(CENT, rounding=ROUND_HALF_UP)


def savings_interest(principal, rate_percent, days) -> Decimal:
    """Simple savings interest for a period.

    interest = principal * rate_percent * days / 36500
    Example: 500000 at 6% for 90 days -> 7397.26
    """
    principal = _dec(principal)
    rate = _dec(rate_percent)
    days = _dec(days)
    if principal < 0 or rate < 0 or days < 0:
        raise ValueError("principal, rate and days must not be negative")
    interest = principal * rate * days / Decimal("36500")
    return to_money(interest)


def monthly_payment(principal, rate_percent, months) -> Decimal:
    """Monthly repayment for a loan (reducing balance).

    r = rate_percent / 1200 (monthly rate)
    payment = P * r * (1+r)^n / ((1+r)^n - 1);  if r = 0, P / n.
    Example: 1000000 at 12% for 12 months -> 88848.79
    """
    principal = _dec(principal)
    rate = _dec(rate_percent)
    try:
        months = int(months)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Months must be a whole number: {months!r}") from exc
    if principal <= 0:
        raise ValueError("principal must be more than 0")
    if rate < 0:
        raise ValueError("rate must not be negative")
    if months <= 0:
        raise ValueError("months must be more than 0")
    monthly_rate = rate / Decimal("1200")
    if monthly_rate == 0:
        return to_money(principal / months)
    factor = (Decimal(1) + monthly_rate) ** months
    payment = principal * monthly_rate * factor / (factor - Decimal(1))
    return to_money(payment)


def loan_total_interest(principal, rate_percent, months) -> Decimal:
    """Total interest paid over the whole loan.

    Taken from the repayment schedule, not from payment x months:
    the final month's payment is adjusted so the balance ends at
    exactly 0.00, so the schedule total (66,185.45 on the
    1,000,000 / 12% / 12-month example) is 0.03 less than the
    unadjusted payment x months figure (66,185.48). The schedule
    is what the customer actually pays, so it is the honest total
    — and remaining_due() uses it, so it always matches the
    schedule shown on the loan screen.
    """
    return to_money(sum((row["interest"] for row in repayment_schedule(
        principal, rate_percent, months)), Decimal("0.00")))


def repayment_schedule(principal, rate_percent, months):
    """Month-by-month repayment schedule for a loan.

    Returns a list of dicts, one per month:
      month, payment, interest, principal_part, remaining
    All money is Decimal, ROUND_HALF_UP to 2 places. The last
    month's principal part is adjusted so the remaining balance
    ends at exactly 0.00 (rounding never leaves a few kyat over).
    This is the schedule shown on the loan detail screen.
    """
    principal = _dec(principal)
    payment = monthly_payment(principal, rate_percent, months)
    monthly_rate = _dec(rate_percent) / Decimal("1200")
    remaining = to_money(principal)
    schedule = []
    for month in range(1, int(months) + 1):
        interest = to_money(remaining * monthly_rate)
        if month == int(months):
            principal_part = remaining
            this_payment = to_money(principal_part + interest)
        else:
            principal_part = to_money(payment - interest)
            this_payment = payment
        remaining = to_money(remaining - principal_part)
        schedule.append({
            "month": month,
            "payment": this_payment,
            "interest": interest,
            "principal_part": principal_part,
            "remaining": remaining,
        })
    return schedule
