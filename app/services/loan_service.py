"""Loan business rules for the Village Bank system.

Uses only the repository interface and interest.py - no Flask,
no SQL. The monthly payment formula is identical to the COBOL
program LOANINT. RPG program LOANMAINT records the same loans
and repayments on IBM i.
"""

from decimal import Decimal

from app.models import Loan, Transaction
from app.services.audit_service import AuditService
from app.services.interest import loan_total_interest, monthly_payment, to_money


class LoanService:
    def __init__(self, repo):
        self.repo = repo

    def create_loan(self, customer_id, account_no, principal,
                    rate_percent="12.00", months=12, actor="staff") -> Loan:
        """Create a loan. The monthly payment is calculated here
        (COBOL LOANINT formula); it is stored on the loan record."""
        principal = to_money(principal)
        if principal <= 0:
            raise ValueError("Loan amount must be more than 0.")
        if int(months) <= 0:
            raise ValueError("Months must be more than 0.")
        account = self.repo.get_account(account_no)
        if account is None:
            raise ValueError("Account not found.")
        if account.customer_id != int(customer_id):
            raise ValueError("Account does not belong to this customer.")
        payment = monthly_payment(principal, rate_percent, months)
        loan = Loan(customer_id=int(customer_id), account_no=account_no,
                    principal=principal,
                    rate_percent=Decimal(str(rate_percent)),
                    months=int(months), monthly_payment=payment)
        loan = self.repo.save_loan(loan)
        # The loan money goes into the savings account, and the
        # disbursement is written to the audit trail.
        account.balance = to_money(account.balance + principal)
        self.repo.save_account(account)
        self.repo.add_transaction(Transaction(
            account_no=account_no, loan_id=loan.loan_id,
            txn_type="LOAN_DISBURSE", amount=principal,
            balance_after=account.balance, note="Loan disbursed"))
        AuditService(self.repo).record(
            actor, "LOAN_CREATED", "LOAN", loan.loan_id,
            f"Loan {loan.loan_id} created: {principal:,.2f} Ks for "
            f"{months} months at {rate_percent}%, monthly payment "
            f"{payment:,.2f} Ks, disbursed to {account_no}.")
        return loan

    def record_repayment(self, loan_id, amount, note="", actor="staff") \
            -> Loan:
        """Record one repayment. When the total repaid reaches
        principal + total interest, the loan is marked PAID."""
        amount = to_money(amount)
        if amount <= 0:
            raise ValueError("Repayment amount must be more than 0.")
        loan = self.repo.get_loan(loan_id)
        if loan is None:
            raise ValueError("Loan not found.")
        if loan.status != "ACTIVE":
            raise ValueError("Loan is not active.")
        account = self.repo.get_account(loan.account_no)
        if amount > account.balance:
            raise ValueError("Not enough balance in the account to repay.")
        account.balance = to_money(account.balance - amount)
        self.repo.save_account(account)
        self.repo.add_transaction(Transaction(
            account_no=loan.account_no, loan_id=loan.loan_id,
            txn_type="LOAN_REPAY", amount=amount,
            balance_after=account.balance, note=note))
        total_due = to_money(loan.principal + loan_total_interest(
            loan.principal, loan.rate_percent, loan.months))
        if self.repo.total_repaid(loan.loan_id) >= total_due:
            loan.status = "PAID"
            self.repo.save_loan(loan)
        AuditService(self.repo).record(
            actor, "LOAN_REPAY", "LOAN", loan.loan_id,
            f"Repayment {amount:,.2f} Ks on loan {loan.loan_id}; "
            f"status now {loan.status}.")
        return loan

    def remaining_due(self, loan_id) -> Decimal:
        """Principal + total interest, minus what has been repaid."""
        loan = self.repo.get_loan(loan_id)
        if loan is None:
            raise ValueError("Loan not found.")
        total_due = to_money(loan.principal + loan_total_interest(
            loan.principal, loan.rate_percent, loan.months))
        return to_money(total_due - self.repo.total_repaid(loan.loan_id))
