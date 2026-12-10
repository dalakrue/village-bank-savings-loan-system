"""End-to-end web test for the Village Bank Flask app.

Uses Flask's test client against a temporary SQLite database —
no IBM i, no real server. Covers the full staff flow the README
promises: login, create customer, open account, deposit, withdraw,
loan, repayment, balance, history, over-withdraw blocked, search,
customer detail, repayment schedule, change password, logout,
and the /healthz check.

Run: python -m unittest discover -s tests -v
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402


class WebTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        db_path = str(Path(self.tmp.name) / "web.db")

        class TestConfig(Config):
            SECRET_KEY = "test-secret-key"
            DB = "sqlite"
            SQLITE_PATH = db_path
            STAFF_USER = "staff"
            STAFF_PASSWORD = "staff123"

        self.app = create_app(TestConfig)
        self.app.testing = True
        self.client = self.app.test_client()
        # Seed rows are cleared so the flow starts from a clean bank.
        repo = self.app.extensions["repo"]
        repo.conn.execute('DELETE FROM "TRANSACTION"')
        repo.conn.execute("DELETE FROM LOAN")
        repo.conn.execute("DELETE FROM SAVINGS_ACCOUNT")
        repo.conn.execute("DELETE FROM CUSTOMER")
        # Reset the autoincrement counters too, so the first
        # customer / loan in this test really get id 1.
        repo.conn.execute("DELETE FROM sqlite_sequence")
        repo.conn.commit()

    def tearDown(self):
        self.app.extensions["repo"].close()
        self.tmp.cleanup()

    def _login(self, password="staff123"):
        return self.client.post("/login",
                                data={"username": "staff",
                                      "password": password},
                                follow_redirects=True)

    def _login_admin(self, password="admin123"):
        # Phase 4: the admin login (admin / admin123 by default).
        return self.client.post("/login",
                                data={"username": "admin",
                                      "password": password},
                                follow_redirects=True)

    def test_healthz_needs_no_login(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})

    def test_login_required_and_wrong_password(self):
        self.assertEqual(self.client.get("/").status_code, 302)
        response = self._login("wrong")
        self.assertIn(b"Wrong username or password", response.data)

    def test_full_staff_flow(self):
        self.assertIn(b"Dashboard", self._login().data)

        # Create a customer.
        response = self.client.post(
            "/customers/new",
            data={"name": "Web Test", "village": "Web Village",
                  "phone": "09-999999999", "id_card": "WEB-001"},
            follow_redirects=True)
        self.assertIn(b"Web Test", response.data)

        # Search finds her; a miss finds nobody.
        self.assertIn(b"Web Test",
                      self.client.get("/?q=web+test").data)
        self.assertIn(b"No customers found",
                      self.client.get("/?q=nobody").data)

        # Customer detail page lists her (no account yet).
        self.assertIn(b"No savings account yet",
                      self.client.get("/customers/1").data)

        # Open an account, deposit, withdraw.
        response = self.client.post(
            "/accounts/new", data={"customer_id": "1",
                                   "rate_percent": "6.00"},
            follow_redirects=True)
        self.assertIn(b"SV-0001", response.data)
        self.client.post("/accounts/SV-0001",
                         data={"action": "deposit", "amount": "100000"},
                         follow_redirects=True)
        response = self.client.get("/accounts/SV-0001")
        # Phase 3 UI: money is shown as "100,000.00 Ks".
        self.assertIn(b"100,000.00 Ks", response.data)

        # Over-withdraw is blocked, balance unchanged.
        response = self.client.post(
            "/accounts/SV-0001",
            data={"action": "withdraw", "amount": "100001"},
            follow_redirects=True)
        self.assertIn(b"Not enough balance", response.data)
        self.assertIn(b"100,000.00 Ks",
                      self.client.get("/accounts/SV-0001").data)
        self.client.post("/accounts/SV-0001",
                         data={"action": "withdraw", "amount": "40000"},
                         follow_redirects=True)
        self.assertIn(b"60,000.00 Ks",
                      self.client.get("/accounts/SV-0001").data)

        # Interest for 90 days on 60,000 at 6% = 887.67.
        self.client.post("/accounts/SV-0001",
                         data={"action": "interest", "days": "90"},
                         follow_redirects=True)
        self.assertIn(b"60,887.67 Ks",
                      self.client.get("/accounts/SV-0001").data)

        # New loan: 120,000 at 0% for 12 months = 10,000/month,
        # and the money is disbursed into the account.
        response = self.client.post(
            "/loans/new",
            data={"customer_id": "1", "account_no": "SV-0001",
                  "principal": "120000", "rate_percent": "0",
                  "months": "12"},
            follow_redirects=True)
        self.assertIn(b"10,000.00 Ks", response.data)
        self.assertIn(b"Repayment Schedule", response.data)
        # Schedule rows: 12 months, last remaining 0.00.
        self.assertIn(b">12<", response.data)
        self.assertIn(b"0.00", response.data)

        # Repay one month; remaining due drops to 110,000.
        self.client.post("/loans/1", data={"amount": "10000"},
                         follow_redirects=True)
        response = self.client.get("/loans/1")
        self.assertIn(b"110,000.00 Ks", response.data)
        self.assertIn(b"LOAN_REPAY", response.data)

    def test_change_password(self):
        # Phase 4: change password is admin-only. The admin
        # changes the staff password; staff then logs in with it.
        self._login_admin()
        response = self.client.post(
            "/change-password",
            data={"current_password": "staff123",
                  "new_password": "newpass1",
                  "confirm_password": "newpass1"},
            follow_redirects=True)
        self.assertIn(b"Password changed", response.data)
        self.client.get("/logout")
        self.assertIn(b"Dashboard", self._login("newpass1").data)

        # Wrong current password is rejected.
        self._login_admin()
        response = self.client.post(
            "/change-password",
            data={"current_password": "nope",
                  "new_password": "otherpass",
                  "confirm_password": "otherpass"},
            follow_redirects=True)
        self.assertIn(b"Current password is wrong", response.data)


if __name__ == "__main__":
    unittest.main()
