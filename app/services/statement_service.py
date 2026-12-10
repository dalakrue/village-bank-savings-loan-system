"""Account statements for the Village Bank system.

A statement is a printable record for one savings account:
opening balance, every transaction in order, closing balance,
and a savings-interest preview (COBOL SAVINT formula, 90 days)
so staff can tell the customer what interest is coming. All
numbers come from the repository and interest.py — nothing here
invents a balance.
"""

from decimal import Decimal

from app.services.interest import savings_interest, to_money


class StatementService:
    def __init__(self, repo):
        self.repo = repo

    def account_statement(self, account_no, limit=100):
        """Full statement for one account, or None if no account."""
        account = self.repo.get_account(account_no)
        if account is None:
            return None
        transactions = self.repo.list_transactions(account_no, limit=limit)
        oldest_first = list(reversed(transactions))
        if oldest_first:
            first = oldest_first[0]
            opening = to_money(first.balance_after - first.amount
                               if first.txn_type in
                               ("DEPOSIT", "INTEREST", "LOAN_DISBURSE")
                               else first.balance_after + first.amount)
        else:
            opening = Decimal("0.00")
        return {
            "account": account,
            "customer": self.repo.get_customer(account.customer_id),
            "transactions": transactions,
            "transaction_count": len(transactions),
            "opening_balance": opening,
            "closing_balance": account.balance,
            "interest_preview_90d": savings_interest(
                account.balance, account.rate_percent, 90),
        }
