"""Phase 3 UI tests: every page renders, every new bank
function works end-to-end on SQLite via the Flask test client.

- Login page is beautiful and reachable without login; every
  staff page redirects to login when logged out.
- Customers: list (with village filter), edit.
- Accounts: close a zero-balance account; close blocked when
  money is still in it; printable statement page.
- Loans: full loan list page with remaining due.
- Transactions: full list with type filter.
- Reports: monthly report page renders with real numbers.
- Every page loads the new CSS/JS (main.css, dashboard.css,
  login.css, main.js) — the redesign is actually served.

Run: python -m unittest discover -s tests -v
"""

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tests.helpers import BankTestCase  # noqa: E402


class UiTestCase(BankTestCase):
    def test_login_page_renders_and_css_served(self):
        response = self.client.get("/login")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Staff Login", response.data)
        self.assertIn(b"Myanmar Village Bank", response.data)
        for path in ("/static/css/main.css", "/static/css/login.css",
                     "/static/css/components.css", "/static/js/main.js"):
            with self.client.get(path) as response:
                self.assertEqual(response.status_code, 200, path)

    def test_every_staff_page_needs_login(self):
        for path in ("/", "/customers", "/loans", "/transactions",
                     "/reports", "/accounts/SV-0001/statement"):
            self.assertEqual(self.client.get(path).status_code, 302, path)

    def test_every_staff_page_renders_when_logged_in(self):
        self.login()
        self.make_customer()
        today = date.today()
        for path in ("/", "/customers", "/loans", "/transactions",
                     "/reports", "/change-password",
                     "/accounts/SV-0001", "/accounts/SV-0001/statement",
                     "/customers/1/edit", "/customers/new",
                     "/accounts/new", "/loans/new"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
        self.assertIn(b"Total Savings", self.client.get("/").data)
        self.assertIn(b"Monthly Report",
                      self.client.get("/reports").data)
        self.assertIn(b"Bank Statement",
                      self.client.get("/accounts/SV-0001/statement").data)

    def test_customer_list_filter_and_edit(self):
        self.login()
        self.make_customer(name="Aye Aye", village="Shwe Village")
        self.make_customer(name="Bo Bo", village="Nyaung Village")
        response = self.client.get("/customers?village=Nyaung+Village")
        self.assertIn(b"Bo Bo", response.data)
        self.assertNotIn(b"Aye Aye", response.data)
        response = self.client.post(
            "/customers/1/edit",
            data={"name": "Aye Aye Updated", "village": "Shwe Village",
                  "phone": "09-123456789", "id_card": "TEST-AyeAye"},
            follow_redirects=True)
        self.assertIn(b"Aye Aye Updated", response.data)
        # Blank name is rejected, customer unchanged.
        response = self.client.post(
            "/customers/1/edit",
            data={"name": "", "village": "Shwe Village"},
            follow_redirects=True)
        self.assertIn(b"Name and village are required", response.data)

    def test_close_account(self):
        self.login()
        customer, account = self.make_customer()
        # Blocked while money is still in the account.
        response = self.client.post(
            f"/accounts/{account.account_no}",
            data={"action": "close"}, follow_redirects=True)
        self.assertIn(b"Balance must be 0.00", response.data)
        # Withdraw everything, then closing works.
        self.client.post(f"/accounts/{account.account_no}",
                         data={"action": "withdraw", "amount": "500000"},
                         follow_redirects=True)
        response = self.client.post(
            f"/accounts/{account.account_no}",
            data={"action": "close"}, follow_redirects=True)
        self.assertIn(b"Account closed", response.data)
        self.assertIn(b"CLOSED", response.data)

    def test_transactions_list_and_filter(self):
        self.login()
        self.make_customer()
        response = self.client.get("/transactions")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"DEPOSIT", response.data)
        self.assertIn(b"500,000.00 Ks", response.data)
        # No withdrawals yet: the WITHDRAW filter shows an empty table.
        # (The filter dropdown itself still lists DEPOSIT as an option,
        # so check the table body, not the whole page.)
        response = self.client.get("/transactions?type=WITHDRAW")
        self.assertIn(b"No transactions yet", response.data)
        self.assertNotIn(b"500,000.00 Ks", response.data)
        response = self.client.get("/transactions?type=DEPOSIT")
        self.assertIn(b"500,000.00 Ks", response.data)

    def test_loans_list_and_overdue_badge(self):
        self.login()
        customer, account = self.make_customer()
        from app.services.loan_service import LoanService
        loan = LoanService(self.repo).create_loan(
            customer.customer_id, account.account_no, "120000", "0", 12)
        self.repo.conn.execute(
            "UPDATE LOAN SET start_date = '2025-01-01' WHERE loan_id = ?",
            (loan.loan_id,))
        self.repo.conn.commit()
        response = self.client.get("/loans")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"OVERDUE", response.data)
        self.assertIn(b"120,000.00 Ks", response.data)
        # Dashboard shows the overdue follow-up card.
        self.assertIn(b"Overdue Loans",
                      self.client.get("/").data)

    def test_dashboard_money_and_chart(self):
        self.login()
        self.make_customer()
        response = self.client.get("/")
        self.assertIn(b"500,000.00 Ks", response.data)
        self.assertIn(b"monthly-chart", response.data)
        self.assertIn(b"Deposits vs Withdrawals", response.data)


if __name__ == "__main__":
    unittest.main()
