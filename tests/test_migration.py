"""Tests for migration / seeding and the new repository search.

- scripts/seed.py (via SqliteRepository.init_db) is idempotent:
  running it twice adds no duplicate customers, accounts or loans.
- search_customers finds by name / village / phone, case-insensitive.
- repayment_schedule sums back to principal + total interest and
  ends at 0.00 remaining.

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
from app.services.interest import (  # noqa: E402
    loan_total_interest,
    monthly_payment,
    repayment_schedule,
)


class MigrationTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = SqliteRepository(str(Path(self.tmp.name) / "test.db"))

    def tearDown(self):
        self.repo.close()
        self.tmp.cleanup()

    def test_seed_is_idempotent(self):
        """init_db twice = same counts, no duplicates (seed.py runs it twice)."""
        self.repo.init_db()
        first = (len(self.repo.list_customers()),
                 len(self.repo.list_accounts()),
                 len(self.repo.list_loans()))
        self.repo.init_db()
        second = (len(self.repo.list_customers()),
                  len(self.repo.list_accounts()),
                  len(self.repo.list_loans()))
        self.assertEqual(first, (3, 3, 1))
        self.assertEqual(second, first)

    def test_search_by_name_village_phone(self):
        self.repo.init_db()
        # "aung" matches Aung Kyaw (name) and Ko Ko (village
        # "Nyaung Village") — search covers name, village and phone.
        self.assertEqual(
            [c.name for c in self.repo.search_customers("aung kyaw")],
            ["Aung Kyaw"])
        self.assertEqual(
            sorted(c.name for c in self.repo.search_customers("aung")),
            ["Aung Kyaw", "Ko Ko"])
        self.assertEqual(
            len(self.repo.search_customers("Shwe Village")), 2)
        self.assertEqual(
            [c.name for c in self.repo.search_customers("09-333333333")],
            ["Ko Ko"])
        self.assertEqual(len(self.repo.search_customers("Nobody")), 0)
        self.assertEqual(len(self.repo.search_customers("")), 3)

    def test_search_after_new_customer(self):
        self.repo.init_db()
        self.repo.save_customer(
            Customer(name="Test User", village="Test Village",
                     phone="09-000000000", id_card="TEST-001"))
        self.assertEqual(
            [c.name for c in self.repo.search_customers("test user")],
            ["Test User"])


class ScheduleTestCase(unittest.TestCase):
    def test_schedule_sums_and_ends_at_zero(self):
        schedule = repayment_schedule("1000000", "12", 12)
        self.assertEqual(len(schedule), 12)
        self.assertEqual(schedule[0]["payment"], Decimal("88848.79"))
        self.assertEqual(schedule[-1]["remaining"], Decimal("0.00"))
        total_interest = sum((s["interest"] for s in schedule),
                             Decimal("0.00"))
        self.assertEqual(total_interest,
                         loan_total_interest("1000000", "12", 12))
        total_principal = sum((s["principal_part"] for s in schedule),
                              Decimal("0.00"))
        self.assertEqual(total_principal, Decimal("1000000.00"))

    def test_zero_rate_schedule(self):
        schedule = repayment_schedule("120000", "0", 12)
        self.assertEqual(len(schedule), 12)
        self.assertTrue(all(s["payment"] == Decimal("10000.00")
                            for s in schedule))
        self.assertEqual(schedule[-1]["remaining"], Decimal("0.00"))

    def test_bad_schedule_input_rejected(self):
        with self.assertRaises(ValueError):
            repayment_schedule("abc", "12", 12)
        with self.assertRaises(ValueError):
            repayment_schedule("1000000", "12", 0)


if __name__ == "__main__":
    unittest.main()
