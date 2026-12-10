"""Shared test setup for the Village Bank tests (Phase 3).

One place to build a Flask test app on a clean temporary
SQLite database — the new Phase 3 tests use this, so they do
not copy the setup from test_web.py. The older tests keep
their own setup, unchanged.
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402


class BankTestCase(unittest.TestCase):
    """A clean bank (seed rows cleared) with a logged-in client."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        db_path = str(Path(self.tmp.name) / "test.db")

        class TestConfig(Config):
            SECRET_KEY = "test-secret-key"
            DB = "sqlite"
            SQLITE_PATH = db_path
            STAFF_USER = "staff"
            STAFF_PASSWORD = "staff123"

        self.app = create_app(TestConfig)
        self.app.testing = True
        self.client = self.app.test_client()
        self.repo = self.app.extensions["repo"]
        self.repo.conn.execute('DELETE FROM "TRANSACTION"')
        self.repo.conn.execute("DELETE FROM LOAN")
        self.repo.conn.execute("DELETE FROM SAVINGS_ACCOUNT")
        self.repo.conn.execute("DELETE FROM CUSTOMER")
        self.repo.conn.execute("DELETE FROM sqlite_sequence")
        self.repo.conn.commit()

    def tearDown(self):
        self.repo.close()
        self.tmp.cleanup()

    def login(self, password="staff123"):
        return self.client.post(
            "/login", data={"username": "staff", "password": password},
            follow_redirects=True)

    def make_customer(self, name="Test User", village="Test Village"):
        """One customer + one funded account; returns (customer, account)."""
        from app.models import Customer
        from app.services.savings_service import SavingsService
        customer = self.repo.save_customer(
            Customer(name=name, village=village, phone="09-000000000",
                     id_card=f"TEST-{name.replace(' ', '')}"))
        account = SavingsService(self.repo).open_account(
            customer.customer_id)
        SavingsService(self.repo).deposit(account.account_no, "500000")
        return customer, self.repo.get_account(account.account_no)
