"""Tests for the interest maths (app/services/interest.py).

Pure Python, no Flask, no database. These numbers must match the
COBOL programs in src/cobol/ (SAVINT, LOANINT) exactly.

Run: python -m unittest discover -s tests -v
"""

import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.interest import (  # noqa: E402
    loan_total_interest,
    monthly_payment,
    savings_interest,
)


class TestSavingsInterest(unittest.TestCase):
    def test_example_from_readme(self):
        # 500,000 MMK at 6% for 90 days = 7,397.26
        self.assertEqual(
            savings_interest("500000", "6", 90), Decimal("7397.26"))

    def test_full_year(self):
        # 100,000 at 6% for 365 days = 6,000.00
        self.assertEqual(
            savings_interest("100000", "6", 365), Decimal("6000.00"))

    def test_zero_days_is_zero(self):
        self.assertEqual(
            savings_interest("500000", "6", 0), Decimal("0.00"))

    def test_negative_rejected(self):
        with self.assertRaises(ValueError):
            savings_interest("-100", "6", 90)


class TestMonthlyPayment(unittest.TestCase):
    def test_example_from_readme(self):
        # 1,000,000 MMK at 12% for 12 months = 88,848.79 / month
        self.assertEqual(
            monthly_payment("1000000", "12", 12), Decimal("88848.79"))

    def test_zero_rate_is_simple_division(self):
        self.assertEqual(
            monthly_payment("120000", "0", 12), Decimal("10000.00"))

    def test_total_interest(self):
        # Schedule total, not payment x months: the final month is
        # adjusted so the balance ends at 0.00, so this is 66,185.45
        # (payment x months would give 66,185.48). See interest.py.
        self.assertEqual(
            loan_total_interest("1000000", "12", 12), Decimal("66185.45"))

    def test_bad_inputs_rejected(self):
        with self.assertRaises(ValueError):
            monthly_payment("0", "12", 12)
        with self.assertRaises(ValueError):
            monthly_payment("1000000", "12", 0)


if __name__ == "__main__":
    unittest.main()
