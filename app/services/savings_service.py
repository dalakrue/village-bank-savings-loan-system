"""Savings business rules for the Village Bank system.

Uses only the repository interface and interest.py - no Flask,
no SQL. The same rules are used by the web routes and by the
tests. RPG program SAVMAINT enforces the same rules on IBM i.
"""

from decimal import Decimal

from app.models import SavingsAccount, Transaction
from app.services.interest import savings_interest, to_money


class SavingsService:
    def __init__(self, repo):
        self.repo = repo

    def open_account(self, customer_id, rate_percent="6.00") -> SavingsAccount:
        """Open a new savings account with balance 0."""
        if self.repo.get_customer(customer_id) is None:
            raise ValueError("Customer not found.")
        account = SavingsAccount(
            account_no=self.repo.next_account_no(),
            customer_id=customer_id,
            balance=Decimal("0.00"),
            rate_percent=Decimal(str(rate_percent)),
        )
        return self.repo.save_account(account)

    def deposit(self, account_no, amount, note="") -> SavingsAccount:
        amount = to_money(amount)
        if amount <= 0:
            raise ValueError("Deposit amount must be more than 0.")
        account = self._get(account_no)
        account.balance = to_money(account.balance + amount)
        self.repo.save_account(account)
        self.repo.add_transaction(Transaction(
            account_no=account_no, txn_type="DEPOSIT", amount=amount,
            balance_after=account.balance, note=note))
        return account

    def withdraw(self, account_no, amount, note="") -> SavingsAccount:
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
        return account

    def apply_interest(self, account_no, days) -> SavingsAccount:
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
        return account

    def close_account(self, account_no) -> SavingsAccount:
        """Close an account. Only a zero-balance account can be
        closed — a customer must withdraw everything first, so
        no money is ever lost by closing."""
        account = self._get(account_no)
        if account.balance != Decimal("0.00"):
            raise ValueError(
                "Balance must be 0.00 Ks before the account can close.")
        account.status = "CLOSED"
        return self.repo.save_account(account)

    def _get(self, account_no) -> SavingsAccount:
        account = self.repo.get_account(account_no)
        if account is None:
            raise ValueError("Account not found.")
        if account.status != "ACTIVE":
            raise ValueError("Account is not active.")
        return account
