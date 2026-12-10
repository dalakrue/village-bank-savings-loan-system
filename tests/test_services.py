"""Tests for the savings and loan services on a temporary SQLite DB.

No Flask, no IBM i. The same rules are enforced by the RPG
programs SAVMAINT / LOANMAINT on IBM i.

Run: python -m unittest discover -s tests -v
"""

import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models import Customer  # noqa: E402
from app.repositories.sqlite_repo import SqliteRepository  # noqa: E402
from app.services.loan_service import LoanService  # noqa: E402
from app.services.savings_service import SavingsService  # noqa: E402


class ServiceTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        db_path = str(Path(self.tmp.name) / "test.db")
        self.repo = SqliteRepository(db_path)
        self.repo.init_db()
        # The schema seeds 3 sample customers; clear them for a
        # clean test, then add one test customer.
        self.repo.conn.execute('DELETE FROM "TRANSACTION"')
        self.repo.conn.execute("DELETE FROM LOAN")
        self.repo.conn.execute("DELETE FROM SAVINGS_ACCOUNT")
        self.repo.conn.execute("DELETE FROM CUSTOMER")
        self.repo.conn.commit()
        self.customer = self.repo.save_customer(
            Customer(name="Test User", village="Test Village",
                     phone="09-000000000", id_card="TEST-001"))
        self.savings = SavingsService(self.repo)
        self.loans = LoanService(self.repo)

    def tearDown(self):
        self.repo.close()
        self.tmp.cleanup()

    def test_deposit_and_withdraw(self):
        account = self.savings.open_account(self.customer.customer_id)
        self.assertEqual(account.balance, Decimal("0.00"))
        account = self.savings.deposit(account.account_no, "100000")
        self.assertEqual(account.balance, Decimal("100000.00"))
        account = self.savings.withdraw(account.account_no, "40000")
        self.assertEqual(account.balance, Decimal("60000.00"))
        txns = self.repo.list_transactions(account.account_no)
        self.assertEqual(len(txns), 2)
        self.assertEqual(txns[0].txn_type, "WITHDRAW")
        self.assertEqual(txns[0].balance_after, Decimal("60000.00"))

    def test_withdraw_more_than_balance_rejected(self):
        account = self.savings.open_account(self.customer.customer_id)
        self.savings.deposit(account.account_no, "10000")
        with self.assertRaises(ValueError):
            self.savings.withdraw(account.account_no, "10001")

    def test_interest_added(self):
        account = self.savings.open_account(self.customer.customer_id)
        self.savings.deposit(account.account_no, "500000")
        account = self.savings.apply_interest(account.account_no, 90)
        self.assertEqual(account.balance, Decimal("507397.26"))

    def test_loan_and_repayment(self):
        account = self.savings.open_account(self.customer.customer_id)
        loan = self.loans.create_loan(self.customer.customer_id,
                                      account.account_no, "1000000",
                                      "12.00", 12)
        self.assertEqual(loan.monthly_payment, Decimal("88848.79"))
        # The loan money went into the account.
        account = self.repo.get_account(account.account_no)
        self.assertEqual(account.balance, Decimal("1000000.00"))
        # Repay one month from the account balance.
        loan = self.loans.record_repayment(loan.loan_id, "88848.79")
        self.assertEqual(loan.status, "ACTIVE")
        remaining = self.loans.remaining_due(loan.loan_id)
        # Total due is the schedule total 1,066,185.45 (see
        # interest.loan_total_interest), minus 88,848.79 repaid.
        self.assertEqual(remaining, Decimal("977336.66"))

    def test_loan_fully_repaid_marks_paid(self):
        account = self.savings.open_account(self.customer.customer_id)
        loan = self.loans.create_loan(self.customer.customer_id,
                                      account.account_no, "120000",
                                      "0", 12)
        # 0% loan: 12 x 10,000 = 120,000 total due. Fund the account
        # first so the repayments can come out of it.
        self.savings.deposit(account.account_no, "120000")
        for _ in range(12):
            loan = self.loans.record_repayment(loan.loan_id, "10000")
        self.assertEqual(loan.status, "PAID")


if __name__ == "__main__":
    unittest.main()
