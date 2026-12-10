"""Tests for the Phase 3 report / statement / overdue logic.

No Flask, no IBM i — services on a temporary SQLite DB.
Overdue is tested by back-dating a loan's start date in the
database (the loan service itself always starts loans today).

Run: python -m unittest discover -s tests -v
"""

import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.loan_service import LoanService  # noqa: E402
from app.services.report_service import ReportService  # noqa: E402
from app.services.savings_service import SavingsService  # noqa: E402
from app.services.statement_service import StatementService  # noqa: E402
from app.utils.format import format_kyat, format_money, loan_due_date  # noqa: E402
from tests.helpers import BankTestCase  # noqa: E402


class FormatTestCase(unittest.TestCase):
    def test_money_format(self):
        self.assertEqual(format_money("1500000"), "1,500,000.00")
        self.assertEqual(format_money("0"), "0.00")
        self.assertEqual(format_kyat("88848.79"), "88,848.79 Ks")

    def test_loan_due_date(self):
        self.assertEqual(str(loan_due_date("2026-01-15", 12)),
                         "2027-01-15")
        self.assertEqual(str(loan_due_date("2026-01-31", 1)),
                         "2026-02-28")


class ReportTestCase(BankTestCase):
    def setUp(self):
        super().setUp()
        self.customer, self.account = self.make_customer()
        self.loans = LoanService(self.repo)
        self.reports = ReportService(self.repo)

    def test_dashboard_summary_totals(self):
        summary = self.reports.dashboard_summary()
        self.assertEqual(summary["customers"], 1)
        self.assertEqual(summary["accounts"], 1)
        self.assertEqual(summary["total_balance"], Decimal("500000.00"))
        self.assertEqual(summary["active_loans"], 0)
        self.assertEqual(summary["overdue_count"], 0)
        self.assertEqual(len(summary["monthly_series"]), 6)
        self.assertEqual(len(summary["recent_transactions"]), 1)

    def test_monthly_summary(self):
        today = date.today()
        summary = self.reports.monthly_summary(today.year, today.month)
        self.assertEqual(summary["by_type"]["DEPOSIT"],
                         Decimal("500000.00"))
        self.assertEqual(summary["transaction_count"], 1)
        self.assertEqual(summary["total_balance"],
                         Decimal("500000.00"))

    def test_overdue_loan_detected(self):
        loan = self.loans.create_loan(
            self.customer.customer_id, self.account.account_no,
            "120000", "0", 12)
        # Back-date the loan so its due date has passed.
        self.repo.conn.execute(
            "UPDATE LOAN SET start_date = '2025-01-01' WHERE loan_id = ?",
            (loan.loan_id,))
        self.repo.conn.commit()
        overdue = self.reports.overdue_loans()
        self.assertEqual(len(overdue), 1)
        self.assertEqual(overdue[0]["loan"].loan_id, loan.loan_id)
        self.assertGreater(overdue[0]["months_overdue"], 0)
        self.assertEqual(overdue[0]["remaining"], Decimal("120000.00"))

    def test_loan_overview_paid_loan_not_overdue(self):
        loan = self.loans.create_loan(
            self.customer.customer_id, self.account.account_no,
            "120000", "0", 12)
        self.repo.conn.execute(
            "UPDATE LOAN SET start_date = '2025-01-01' WHERE loan_id = ?",
            (loan.loan_id,))
        self.repo.conn.commit()
        self.loans.record_repayment(loan.loan_id, "10000")
        overview = self.reports.loan_overview()
        self.assertEqual(overview[0]["repaid"], Decimal("10000.00"))
        self.assertEqual(overview[0]["remaining"], Decimal("110000.00"))
        # Still ACTIVE and past due, so still flagged overdue.
        self.assertTrue(overview[0]["is_overdue"])

    def test_statement(self):
        statement = StatementService(self.repo).account_statement(
            self.account.account_no)
        self.assertEqual(statement["closing_balance"],
                         Decimal("500000.00"))
        self.assertEqual(statement["transaction_count"], 1)
        # 90 days at 6% on 500,000 = 7,397.26 (COBOL SAVINT formula).
        self.assertEqual(statement["interest_preview_90d"],
                         Decimal("7397.26"))
        self.assertIsNone(
            StatementService(self.repo).account_statement("SV-9999"))


if __name__ == "__main__":
    unittest.main()
