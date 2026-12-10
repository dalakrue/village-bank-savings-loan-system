"""Repository interface for the Village Bank system.

Every database implements this interface: SQLite (local/dev) and
IBM i DB2 via ODBC (live, library THET1). Routes and services only
ever use this interface, so switching database means changing one
setting (VB_DB), not rewriting the app.

To add a new database, write one class implementing these methods.
"""

from app.models import Customer, Loan, SavingsAccount, Transaction


class Repository:
    """One interface, two databases. Methods raise NotImplementedError
    here; see sqlite_repo.py and ibmi_odbc_repo.py."""

    def init_db(self):
        raise NotImplementedError

    def close(self):
        raise NotImplementedError

    # --- Customers ---
    def list_customers(self):
        raise NotImplementedError

    def get_customer(self, customer_id) -> Customer | None:
        raise NotImplementedError

    def search_customers(self, query):
        """Customers whose name, village or phone contains `query`
        (case-insensitive, at most 50 rows). Empty query lists all."""
        raise NotImplementedError

    def save_customer(self, customer: Customer) -> Customer:
        raise NotImplementedError

    def update_customer(self, customer: Customer) -> Customer:
        """Update name / village / phone / id_card of an existing
        customer (customer_id must be set)."""
        raise NotImplementedError

    # --- Savings accounts ---
    def list_accounts(self):
        raise NotImplementedError

    def get_account(self, account_no) -> SavingsAccount | None:
        raise NotImplementedError

    def save_account(self, account: SavingsAccount) -> SavingsAccount:
        raise NotImplementedError

    def next_account_no(self) -> str:
        """Return a new unused account number, e.g. SV-0004."""
        raise NotImplementedError

    # --- Loans ---
    def list_loans(self):
        raise NotImplementedError

    def get_loan(self, loan_id) -> Loan | None:
        raise NotImplementedError

    def save_loan(self, loan: Loan) -> Loan:
        raise NotImplementedError

    # --- Transactions (audit trail) ---
    def add_transaction(self, txn: Transaction) -> Transaction:
        raise NotImplementedError

    def list_transactions(self, account_no, limit=50):
        raise NotImplementedError

    def list_all_transactions(self, limit=100, txn_type=None,
                              account_no=None, date_from=None,
                              date_to=None):
        """Every transaction, newest first, with optional filters.
        date_from / date_to are 'YYYY-MM-DD' strings (inclusive)."""
        raise NotImplementedError

    def total_repaid(self, loan_id) -> object:
        """Total LOAN_REPAY amount recorded for one loan (Decimal)."""
        raise NotImplementedError
