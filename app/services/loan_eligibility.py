"""Loan eligibility check for the Village Bank system (Phase 4).

A simple, explainable check run BEFORE a loan is approved
(the new-loan form shows it; a rejected check blocks the
loan). It uses only real repository data — the customer's
savings balance, their existing active loans, and the monthly
repayment the COBOL LOANINT formula would produce. Nothing
here is a credit score or a guess: every reason names the
number that caused it, so staff can explain the decision to
the customer.

Rules (documented in the README too):
  REJECT if the savings balance is below 10% of the loan
    amount (the bank lends against savings it can see).
  REJECT if the customer already has 2 or more active loans.
  REJECT if one monthly repayment is more than the whole
    savings balance (they could not pay even one month).
  REVIEW if the customer already has 1 active loan.
  REVIEW if one monthly repayment is more than half the
    savings balance.
  Otherwise PASS.
"""

from decimal import Decimal

from app.services.interest import monthly_payment, to_money


MIN_SAVINGS_FRACTION = Decimal("0.10")   # savings >= 10% of principal
MAX_ACTIVE_LOANS_REJECT = 2              # 2+ active loans -> Reject
REVIEW_PAYMENT_FRACTION = Decimal("0.50")  # payment > 50% of savings


def check_eligibility(repo, customer_id, account_no, principal,
                      rate_percent="12.00", months=12,
                      exclude_loan_id=None):
    """Check one proposed loan. Returns a dict:
      verdict: "PASS" | "REVIEW" | "REJECT"
      reasons: list of human-readable strings (never empty)
      savings_balance, active_loans, monthly_payment: the
        numbers behind the verdict (Decimals / int)
    Raises ValueError if the account is missing or does not
    belong to this customer, or the loan figures are invalid.
    `exclude_loan_id` skips one loan when counting active
    loans — the loan detail page passes its own loan id, so
    the loan is not counted against itself.
    """
    principal = to_money(principal)
    if principal <= 0:
        raise ValueError("Loan amount must be more than 0.")
    if int(months) <= 0:
        raise ValueError("Months must be more than 0.")
    account = repo.get_account(account_no)
    if account is None:
        raise ValueError("Account not found.")
    if account.customer_id != int(customer_id):
        raise ValueError("Account does not belong to this customer.")
    payment = monthly_payment(principal, rate_percent, months)
    active_loans = [loan for loan in repo.list_loans()
                    if loan.customer_id == int(customer_id)
                    and loan.status == "ACTIVE"
                    and loan.loan_id != exclude_loan_id]
    savings = account.balance

    reasons = []
    verdict = "PASS"
    min_savings = to_money(principal * MIN_SAVINGS_FRACTION)
    if savings < min_savings:
        verdict = "REJECT"
        reasons.append(
            f"Savings balance {savings:,.2f} Ks is below 10% of the "
            f"loan amount ({min_savings:,.2f} Ks).")
    if len(active_loans) >= MAX_ACTIVE_LOANS_REJECT:
        verdict = "REJECT"
        reasons.append(
            f"Customer already has {len(active_loans)} active loans "
            "(maximum 1 more is allowed).")
    elif len(active_loans) == 1:
        verdict = "REVIEW" if verdict == "PASS" else verdict
        reasons.append(
            "Customer already has 1 active loan — check the "
            "repayment history before approving.")
    if payment > savings:
        verdict = "REJECT"
        reasons.append(
            f"Monthly repayment {payment:,.2f} Ks is more than the "
            f"whole savings balance {savings:,.2f} Ks.")
    elif payment > to_money(savings * REVIEW_PAYMENT_FRACTION):
        verdict = "REVIEW" if verdict == "PASS" else verdict
        reasons.append(
            f"Monthly repayment {payment:,.2f} Ks is more than half "
            f"the savings balance {savings:,.2f} Ks.")
    if verdict == "PASS":
        reasons.append(
            f"Savings {savings:,.2f} Ks cover 10% of the loan, "
            f"no active loans, and the monthly repayment "
            f"{payment:,.2f} Ks is affordable.")
    return {
        "verdict": verdict,
        "reasons": reasons,
        "savings_balance": savings,
        "active_loans": len(active_loans),
        "monthly_payment": payment,
        "principal": principal,
        "months": int(months),
        "rate_percent": str(rate_percent),
    }
