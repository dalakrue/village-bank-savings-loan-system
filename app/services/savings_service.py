"""Savings business rules for the Village Bank system.

Uses only the repository interface and interest.py - no Flask,
no SQL. The same rules are used by the web routes and by the
tests. RPG program SAVMAINT enforces the same rules on IBM i.
"""

from decimal import Decimal

from app.models import SavingsAccount, Transaction
from app.services.audit_service import AuditService
from app.services.interest import savings_interest, to_money


class SavingsService:
    def __init__(self, repo):
        self.repo = repo

    def open_account(self, customer_id, rate_percent="6.00",
                     actor="staff") -> SavingsAccount:
        """Open a new savings account with balance 0."""
        if self.repo.get_customer(customer_id) is None:
            raise ValueError("Customer not found.")
        account = SavingsAccount(
            account_no=self.repo.next_account_no(),
            customer_id=customer_id,
            balance=Decimal("0.00"),
            rate_percent=Decimal(str(rate_percent)),
        )
        account = self.repo.save_account(account)
        AuditService(self.repo).record(
            actor, "ACCOUNT_OPENED", "ACCOUNT", account.account_no,
            f"Account {account.account_no} opened for customer "
            f"{customer_id} at {account.rate_percent}%.")
        return account

    def deposit(self, account_no, amount, note="", actor="staff") \
            -> SavingsAccount:
        amount = to_money(amount)
        if amount <= 0:
            raise ValueError("Deposit amount must be more than 0.")
        account = self._get(account_no)
        account.balance = to_money(account.balance + amount)
        self.repo.save_account(account)
        self.repo.add_transaction(Transaction(
            account_no=account_no, txn_type="DEPOSIT", amount=amount,
            balance_after=account.balance, note=note))
        AuditService(self.repo).record(
            actor, "DEPOSIT", "ACCOUNT", account_no,
            f"Deposit {amount:,.2f} Ks to {account_no}; new balance "
            f"{account.balance:,.2f} Ks.")
        return account

    def withdraw(self, account_no, amount, note="", actor="staff") \
            -> SavingsAccount:
        amount = to_money(amount)
        if amount <= 0:
            raise ValueError("Withdraw amount must be more than 0.")
        account = self._get(account_no)
        if amount > account.balance:
            raise ValueError("Not enough balance.")
        account.balance = to_money(account.balance - amount)
        self.repo.save_account(account)
        self.repo.add_transaction(Transaction(
            account_no=account_no, txn_type="WITHDRAW", amount=amount,
            balance_after=account.balance, note=note))
        AuditService(self.repo).record(
            actor, "WITHDRAW", "ACCOUNT", account_no,
            f"Withdrawal {amount:,.2f} Ks from {account_no}; new "
            f"balance {account.balance:,.2f} Ks.")
        return account

    def apply_interest(self, account_no, days, actor="staff") \
            -> SavingsAccount:
        """Add savings interest for a period (COBOL SAVINT formula)."""
        if int(days) < 0:
            raise ValueError("Days must not be negative.")
        account = self._get(account_no)
        interest = savings_interest(account.balance, account.rate_percent, days)
        if interest > 0:
            account.balance = to_money(account.balance + interest)
            self.repo.save_account(account)
            self.repo.add_transaction(Transaction(
                account_no=account_no, txn_type="INTEREST", amount=interest,
                balance_after=account.balance,
                note=f"Interest for {days} days at {account.rate_percent}%"))
            AuditService(self.repo).record(
                actor, "INTEREST", "ACCOUNT", account_no,
                f"Interest {interest:,.2f} Ks for {days} days at "
                f"{account.rate_percent}% on {account_no}.")
        return account

    def close_account(self, account_no, actor="staff") -> SavingsAccount:
        """Close an account. Only a zero-balance account can be
        closed — a customer must withdraw everything first, so
        no money is ever lost by closing."""
        account = self._get(account_no)
        if account.balance != Decimal("0.00"):
            raise ValueError(
                "Balance must be 0.00 Ks before the account can close.")
        account.status = "CLOSED"
        account = self.repo.save_account(account)
        AuditService(self.repo).record(
            actor, "ACCOUNT_CLOSED", "ACCOUNT", account_no,
            f"Account {account_no} closed (balance 0.00 Ks).")
        return account

    def _get(self, account_no) -> SavingsAccount:
        account = self.repo.get_account(account_no)
        if account is None:
            raise ValueError("Account not found.")
        if account.status != "ACTIVE":
            raise ValueError("Account is not active.")
        return account
