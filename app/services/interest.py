"""Interest maths for the Village Bank system.

Pure Python, no Flask, no database. The formulas here are identical
to the COBOL programs in src/cobol/ (SAVINT, LOANINT). Change a
formula in both places, and in tests/test_interest.py.

Money is decimal.Decimal, rounded ROUND_HALF_UP to 2 places.
Never float for money.
"""

from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")


def to_money(value) -> Decimal:
    """Round any number to exact money (2 decimal places)."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def savings_interest(principal, rate_percent, days) -> Decimal:
    """Simple savings interest for a period.

    interest = principal * rate_percent * days / 36500
    Example: 500000 at 6% for 90 days -> 7397.26
    """
    principal = Decimal(str(principal))
    rate = Decimal(str(rate_percent))
    days = Decimal(str(days))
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
    principal = Decimal(str(principal))
    rate = Decimal(str(rate_percent))
    months = int(months)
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
    """Total interest paid over the whole loan."""
    payment = monthly_payment(principal, rate_percent, months)
    return to_money(payment * months - Decimal(str(principal)))
