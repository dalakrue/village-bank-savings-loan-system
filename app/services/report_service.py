"""Reports for the Village Bank system.

Every number here is computed from the real repository data —
nothing is hard-coded and nothing is invented. Uses only the
repository interface and the existing loan maths, so the same
report works on SQLite and on IBM i. Money is Decimal.
"""

from datetime import date
from decimal import Decimal

from app.services.interest import loan_total_interest, to_money
from app.services.loan_service import LoanService
from app.utils.format import loan_due_date, months_overdue


class ReportService:
    def __init__(self, repo):
        self.repo = repo
        self.loans = LoanService(repo)

    # --- Dashboard ---
    def dashboard_summary(self):
        """Totals for the dashboard stat cards + recent activity."""
        customers = self.repo.list_customers()
        accounts = self.repo.list_accounts()
        loans = self.repo.list_loans()
        transactions = self.repo.list_all_transactions(limit=8)
        total_balance = sum((a.balance for a in accounts), Decimal("0.00"))
        active_loans = [loan for loan in loans if loan.status == "ACTIVE"]
        outstanding = sum(
            (self.loans.remaining_due(loan.loan_id) for loan in active_loans),
            Decimal("0.00"))
        overdue = self.overdue_loans(loans)
        interest_earned = sum(
            (t.amount for t in self.repo.list_all_transactions(limit=500)
             if t.txn_type == "INTEREST"),
            Decimal("0.00"))
        return {
            "customers": len(customers),
            "accounts": len(accounts),
            "total_balance": to_money(total_balance),
            "active_loans": len(active_loans),
            "total_loans": len(loans),
            "outstanding": to_money(outstanding),
            "overdue_count": len(overdue),
            "overdue": overdue,
            "interest_earned": to_money(interest_earned),
            "recent_transactions": transactions,
            "monthly_series": self.monthly_series(months=6),
        }

    def overdue_loans(self, loans=None):
        """ACTIVE loans whose due date has passed with money still
        owed. Each entry carries the customer, due date, remaining
        due and how many months overdue — the bank's follow-up list."""
        loans = loans if loans is not None else self.repo.list_loans()
        today = date.today()
        overdue = []
        for loan in loans:
            if loan.status != "ACTIVE":
                continue
            due = loan_due_date(loan.start_date, loan.months)
            if due is None or due >= today:
                continue
            remaining = self.loans.remaining_due(loan.loan_id)
            if remaining <= 0:
                continue
            overdue.append({
                "loan": loan,
                "customer": self.repo.get_customer(loan.customer_id),
                "due_date": due,
                "remaining": remaining,
                "months_overdue": months_overdue(
                    loan.start_date, loan.months, today),
            })
        overdue.sort(key=lambda item: item["due_date"])
        return overdue

    # --- Monthly reports ---
    def monthly_series(self, months=6):
        """Deposits vs withdrawals for the last `months` calendar
        months (oldest first), for the dashboard bar chart. A month
        with no transactions still appears, with 0.00."""
        today = date.today()
        labels = []
        year, month = today.year, today.month
        for _ in range(months):
            labels.append((year, month))
            month -= 1
            if month == 0:
                month, year = 12, year - 1
        labels.reverse()
        transactions = self.repo.list_all_transactions(limit=2000)
        series = []
        for year, month in labels:
            prefix = f"{year:04d}-{month:02d}"
            deposits = sum(
                (t.amount for t in transactions
                 if t.txn_type == "DEPOSIT"
                 and str(t.txn_at or "")[:7] == prefix),
                Decimal("0.00"))
            withdrawals = sum(
                (t.amount for t in transactions
                 if t.txn_type == "WITHDRAW"
                 and str(t.txn_at or "")[:7] == prefix),
                Decimal("0.00"))
            series.append({
                "label": f"{year:04d}-{month:02d}",
                "deposits": to_money(deposits),
                "withdrawals": to_money(withdrawals),
            })
        return series

    def monthly_summary(self, year, month):
        """One month, in full: every transaction type totalled,
        new loans in the month, interest earned, and the running
        totals at the end of the month. `year`/`month` are ints."""
        prefix = f"{int(year):04d}-{int(month):02d}"
        transactions = self.repo.list_all_transactions(limit=2000)
        month_txns = [t for t in transactions
                      if str(t.txn_at or "")[:7] == prefix]
        by_type = {}
        for txn in month_txns:
            by_type[txn.txn_type] = to_money(
                by_type.get(txn.txn_type, Decimal("0.00")) + txn.amount)
        loans = [loan for loan in self.repo.list_loans()
                 if str(loan.start_date or "")[:7] == prefix]
        accounts = self.repo.list_accounts()
        return {
            "year": int(year),
            "month": int(month),
            "label": prefix,
            "transactions": month_txns,
            "by_type": by_type,
            "transaction_count": len(month_txns),
            "new_loans": loans,
            "new_loans_total": to_money(
                sum((loan.principal for loan in loans), Decimal("0.00"))),
            "total_balance": to_money(
                sum((a.balance for a in accounts), Decimal("0.00"))),
            "interest_earned": by_type.get("INTEREST", Decimal("0.00")),
        }

    def loan_overview(self):
        """Every loan with its customer, repaid, remaining and
        overdue state — the page the staff use to follow up loans."""
        rows = []
        for loan in self.repo.list_loans():
            repaid = self.repo.total_repaid(loan.loan_id)
            total_due = to_money(loan.principal + loan_total_interest(
                loan.principal, loan.rate_percent, loan.months))
            due = loan_due_date(loan.start_date, loan.months)
            rows.append({
                "loan": loan,
                "customer": self.repo.get_customer(loan.customer_id),
                "repaid": repaid,
                "remaining": to_money(total_due - repaid),
                "total_due": total_due,
                "due_date": due,
                "is_overdue": (loan.status == "ACTIVE" and due is not None
                               and due < date.today()
                               and total_due - repaid > 0),
            })
        return rows
