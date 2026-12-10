"""Phase 4 tests: audit log, loan eligibility, monthly interest
posting (idempotency), CSV export + passbook, dashboard
improvements, Myanmar language toggle, staff roles, global
search. All on a temporary SQLite DB via the Flask test client
and the services — no IBM i, no real server.

Run: python -m unittest discover -s tests -v
"""

import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.audit_service import AuditService  # noqa: E402
from app.services.interest_posting import (  # noqa: E402
    days_in_month, post_monthly_interest)
from app.services.loan_eligibility import check_eligibility  # noqa: E402
from app.services.loan_service import LoanService  # noqa: E402
from app.services.report_service import ReportService  # noqa: E402
from app.services.savings_service import SavingsService  # noqa: E402
from tests.helpers import BankTestCase  # noqa: E402


class Phase4TestCase(BankTestCase):
    def login_admin(self, password="admin123"):
        return self.client.post(
            "/login", data={"username": "admin", "password": password},
            follow_redirects=True)

    # --- 1. Audit log ---
    def test_deposit_and_loan_write_audit_rows(self):
        customer, account = self.make_customer()
        SavingsService(self.repo).withdraw(
            account.account_no, "100000", actor="staff")
        loan = LoanService(self.repo).create_loan(
            customer.customer_id, account.account_no,
            "120000", "0", 12, actor="staff")
        LoanService(self.repo).record_repayment(
            loan.loan_id, "10000", actor="staff")
        entries = AuditService(self.repo).recent(limit=50)
        actions = [e.action for e in entries]
        # make_customer deposited 500,000 first.
        self.assertIn("DEPOSIT", actions)
        self.assertIn("WITHDRAW", actions)
        self.assertIn("LOAN_CREATED", actions)
        self.assertIn("LOAN_REPAY", actions)
        self.assertTrue(all(e.actor == "staff" for e in entries))
        self.assertTrue(all(e.created_at for e in entries))
        self.assertTrue(all(e.detail for e in entries))

    def test_customer_edit_is_audited(self):
        customer, _account = self.make_customer()
        from app.services.customer_service import CustomerService
        CustomerService(self.repo).update_customer(
            customer.customer_id, "New Name", "New Village",
            actor="admin")
        entries = AuditService(self.repo).recent(
            limit=10, action="CUSTOMER_UPDATED")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].actor, "admin")
        self.assertIn("New Name", entries[0].detail)

    def test_audit_page_is_admin_only(self):
        self.make_customer()
        self.login()
        # Staff is sent back to the dashboard with an explanation,
        # and sees no audit link or content there.
        response = self.client.get("/audit", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Admin only", response.data)
        self.assertNotIn(b"Audit Log", response.data)
        # Admin sees the page and the deposit from make_customer.
        self.login_admin()
        response = self.client.get("/audit")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Audit Log", response.data)
        self.assertIn(b"DEPOSIT", response.data)
        # The action filter works.
        response = self.client.get("/audit?action=WITHDRAW")
        self.assertNotIn(b"DEPOSIT", response.data.split(b"<tbody>")[1])

    # --- 2. Loan eligibility ---
    def test_eligibility_pass(self):
        customer, account = self.make_customer()  # 500,000 savings
        result = check_eligibility(
            self.repo, customer.customer_id, account.account_no,
            "1000000", "12.00", 12)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["savings_balance"], Decimal("500000.00"))
        self.assertEqual(result["active_loans"], 0)
        self.assertEqual(result["monthly_payment"], Decimal("88848.79"))

    def test_eligibility_reject_small_savings(self):
        customer, account = self.make_customer()
        # 10% of 6,000,000 is 600,000 > 500,000 savings.
        result = check_eligibility(
            self.repo, customer.customer_id, account.account_no,
            "6000000", "12.00", 12)
        self.assertEqual(result["verdict"], "REJECT")
        self.assertIn("below 10%", result["reasons"][0])

    def test_eligibility_review_with_one_active_loan(self):
        customer, account = self.make_customer()
        LoanService(self.repo).create_loan(
            customer.customer_id, account.account_no, "120000", "0", 12)
        result = check_eligibility(
            self.repo, customer.customer_id, account.account_no,
            "1000000", "12.00", 12)
        self.assertEqual(result["verdict"], "REVIEW")
        self.assertEqual(result["active_loans"], 1)

    def test_eligibility_reject_two_active_loans(self):
        customer, account = self.make_customer()
        loans = LoanService(self.repo)
        loans.create_loan(customer.customer_id, account.account_no,
                          "120000", "0", 12)
        loans.create_loan(customer.customer_id, account.account_no,
                          "120000", "0", 12)
        result = check_eligibility(
            self.repo, customer.customer_id, account.account_no,
            "1000000", "12.00", 12)
        self.assertEqual(result["verdict"], "REJECT")
        self.assertEqual(result["active_loans"], 2)

    def test_rejected_loan_is_blocked_on_the_new_loan_form(self):
        self.login()
        customer, account = self.make_customer()
        response = self.client.post(
            "/loans/new",
            data={"customer_id": str(customer.customer_id),
                  "account_no": account.account_no,
                  "principal": "6000000", "rate_percent": "12.00",
                  "months": "12"},
            follow_redirects=True)
        self.assertIn(b"Eligibility REJECT", response.data)
        self.assertEqual(len(self.repo.list_loans()), 0)

    def test_eligibility_page_and_loan_detail_show_the_check(self):
        self.login()
        customer, account = self.make_customer()
        response = self.client.get(
            "/loans/eligibility?check=1&customer_id="
            f"{customer.customer_id}&account_no={account.account_no}"
            "&principal=1000000&rate_percent=12.00&months=12")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"PASS", response.data)
        self.assertIn(b"88,848.79 Ks", response.data)
        loan = LoanService(self.repo).create_loan(
            customer.customer_id, account.account_no, "120000", "0", 12)
        response = self.client.get(f"/loans/{loan.loan_id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Eligibility Check", response.data)

    # --- 3. Monthly interest posting ---
    def test_days_in_month(self):
        self.assertEqual(days_in_month(2026, 12), 31)
        self.assertEqual(days_in_month(2026, 2), 28)
        self.assertEqual(days_in_month(2024, 2), 29)

    def test_monthly_interest_posting_is_idempotent(self):
        customer, account = self.make_customer()  # 500,000 at 6%
        # December has 31 days: 500000 * 6 * 31 / 36500 = 2,547.95.
        first = post_monthly_interest(self.repo, 2026, 12, actor="admin")
        self.assertTrue(first["posted"])
        self.assertEqual(first["month"], "2026-12")
        self.assertEqual(first["days"], 31)
        self.assertEqual(first["accounts_count"], 1)
        self.assertEqual(first["total_interest"], Decimal("2547.95"))
        self.assertEqual(self.repo.get_account(account.account_no).balance,
                         Decimal("502547.95"))
        # Posting the same month again changes nothing.
        second = post_monthly_interest(self.repo, 2026, 12, actor="admin")
        self.assertFalse(second["posted"])
        self.assertEqual(second["total_interest"], Decimal("2547.95"))
        self.assertEqual(self.repo.get_account(account.account_no).balance,
                         Decimal("502547.95"))
        self.assertEqual(len(self.repo.list_all_transactions(
            limit=100, txn_type="INTEREST")), 1)
        # The posting record and the audit row exist.
        self.assertIsNotNone(self.repo.get_interest_posting("2026-12"))
        audit = AuditService(self.repo).recent(
            limit=10, action="INTEREST_POSTED")
        self.assertEqual(len(audit), 1)
        self.assertEqual(audit[0].actor, "admin")

    def test_interest_page_is_admin_only_and_posts(self):
        self.make_customer()
        self.login()
        response = self.client.get("/interest", follow_redirects=True)
        self.assertIn(b"Admin only", response.data)
        self.login_admin()
        response = self.client.get("/interest")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Post Monthly Interest", response.data)
        response = self.client.post(
            "/interest", data={"year": "2026", "month": "12"},
            follow_redirects=True)
        self.assertIn(b"Interest posted for 2026-12", response.data)
        self.assertIn(b"2,547.95 Ks", response.data)
        # Second post: already posted, nothing changes.
        response = self.client.post(
            "/interest", data={"year": "2026", "month": "12"},
            follow_redirects=True)
        self.assertIn(b"already posted", response.data)
        self.assertIn(b"nothing was posted again", response.data)

    # --- 4. Export + passbook ---
    def test_csv_exports(self):
        self.login()
        customer, account = self.make_customer()
        LoanService(self.repo).create_loan(
            customer.customer_id, account.account_no, "120000", "0", 12)
        for path, header in (
                ("/export/customers.csv", b"customer_id,name,village"),
                ("/export/loans.csv", b"loan_id,customer_id,customer_name"),
                ("/export/transactions.csv", b"txn_id,account_no,loan_id")):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertIn("text/csv", response.content_type)
            self.assertIn(header, response.data)
        self.assertIn(b"Test User", self.client.get(
            "/export/customers.csv").data)
        self.assertIn(b"120000.00", self.client.get(
            "/export/loans.csv").data)
        self.assertIn(b"DEPOSIT", self.client.get(
            "/export/transactions.csv").data)

    def test_passbook_page(self):
        self.login()
        customer, account = self.make_customer()
        response = self.client.get(
            f"/accounts/{account.account_no}/passbook")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Passbook", response.data)
        self.assertIn(b"Test User", response.data)
        self.assertIn(b"500,000.00 Ks", response.data)
        self.assertIn(b"Print Passbook", response.data)
        # The account page links to the passbook.
        self.assertIn(b"Passbook", self.client.get(
            f"/accounts/{account.account_no}").data)

    # --- 5. Dashboard improvements ---
    def test_dashboard_new_sections(self):
        self.login()
        customer, account = self.make_customer()
        loan = LoanService(self.repo).create_loan(
            customer.customer_id, account.account_no, "120000", "0", 12)
        self.repo.conn.execute(
            "UPDATE LOAN SET start_date = '2025-01-01' WHERE loan_id = ?",
            (loan.loan_id,))
        self.repo.conn.commit()
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        # Overdue list now shows days overdue.
        self.assertIn(b"Days Overdue", response.data)
        # Top savers card.
        self.assertIn(b"Top Savers", response.data)
        self.assertIn(b"SV-0001", response.data)
        # Second chart (loans by status) next to the existing one.
        self.assertIn(b"monthly-chart", response.data)
        self.assertIn(b"loans-by-status-chart", response.data)
        self.assertIn(b"Loans by Status", response.data)
        # Staff does not see the audit card; admin does.
        self.assertNotIn(b"Recent Audit Activity", response.data)
        self.login_admin()
        response = self.client.get("/")
        self.assertIn(b"Recent Audit Activity", response.data)
        self.assertIn(b"DEPOSIT", response.data)

    def test_dashboard_summary_new_keys(self):
        customer, account = self.make_customer()
        loan = LoanService(self.repo).create_loan(
            customer.customer_id, account.account_no, "120000", "0", 12)
        self.repo.conn.execute(
            "UPDATE LOAN SET start_date = '2025-01-01' WHERE loan_id = ?",
            (loan.loan_id,))
        self.repo.conn.commit()
        summary = ReportService(self.repo).dashboard_summary()
        self.assertEqual(len(summary["top_savers"]), 1)
        self.assertEqual(summary["top_savers"][0]["account"].account_no,
                         "SV-0001")
        self.assertEqual(summary["loans_by_status"],
                         [{"status": "ACTIVE", "count": 1},
                          {"status": "PAID", "count": 0},
                          {"status": "DEFAULTED", "count": 0}])
        self.assertGreater(summary["overdue"][0]["days_overdue"], 0)
        self.assertEqual(summary["recent_audit"][0].action, "LOAN_CREATED")

    # --- 6. Myanmar language toggle ---
    def test_language_toggle(self):
        self.login()
        response = self.client.get("/lang/my", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        # Dashboard stat cards in Myanmar.
        self.assertIn("ဖောက်သည်များ".encode("utf-8"), response.data)
        self.assertIn("စုစုပေါင်းစုငွေ".encode("utf-8"), response.data)
        # Navigation in Myanmar.
        self.assertIn("ချေးငွေများ".encode("utf-8"), response.data)
        # Back to English.
        response = self.client.get("/lang/en", follow_redirects=True)
        self.assertIn(b"Total Savings", response.data)
        self.assertNotIn("ဖောက်သည်များ".encode("utf-8"), response.data)

    # --- 7. Staff roles ---
    def test_admin_login_and_role_shown(self):
        response = self.login_admin()
        self.assertIn(b"Dashboard", response.data)
        self.assertIn(b"Admin", response.data)
        self.assertIn(b"Audit Log", response.data)
        self.assertIn(b"Post Interest", response.data)

    def test_staff_cannot_change_password_or_post_interest(self):
        self.login()
        for path in ("/change-password", "/interest", "/audit"):
            response = self.client.get(path, follow_redirects=True)
            self.assertIn(b"Admin only", response.data, path)
        # Staff sees no admin links in the sidebar.
        self.assertNotIn(b"Audit Log", self.client.get("/").data)

    # --- 8. Global search ---
    def test_global_search(self):
        self.login()
        customer, account = self.make_customer(
            name="Search Me", village="Search Village")
        response = self.client.get("/search?q=search+me")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Search Me", response.data)
        response = self.client.get("/search?q=SV-0001")
        self.assertIn(b"SV-0001", response.data)
        self.assertIn(b"500,000.00 Ks", response.data)
        response = self.client.get("/search?q=nobodyhere")
        self.assertIn(b"No customers match", response.data)
        self.assertIn(b"No accounts match", response.data)
        # Empty search renders the page, no crash.
        self.assertEqual(self.client.get("/search").status_code, 200)
        # Login is still required.
        self.client.get("/logout")
        self.assertEqual(self.client.get("/search?q=x").status_code, 302)


if __name__ == "__main__":
    unittest.main()
