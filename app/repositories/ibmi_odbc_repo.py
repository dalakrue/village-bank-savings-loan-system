"""IBM i DB2 repository (live, via ODBC).

Implements the same interface as sqlite_repo.py, against the IBM i
files created by db/ibmi-ddl.sql in library THET1 on PUB400.

IBM i file names are at most 10 characters, so the tables are:
  CUSTOMER -> THET1.CUSTOMER
  SAVINGS_ACCOUNT -> THET1.SAVACCT
  LOAN -> THET1.LOAN
  TRANSACTION -> THET1.TRANSACT

Setup (see docs/setup-windows.md):
  1. Install ACS (free) - it includes the IBM i ODBC driver.
  2. Create a System DSN named PUB400 (ODBC Data Sources, 64-bit).
  3. In .env set VB_DB=ibmi, VB_ODBC_DSN=PUB400, VB_ODBC_UID=THET,
     VB_ODBC_PASSWORD=<your PUB400 password - never in git>.
  4. pip install pyodbc

pyodbc is imported lazily, so the app still runs on SQLite
without it installed.
"""

from decimal import Decimal

from app.models import AuditLog, Customer, InterestPosting, Loan, \
    SavingsAccount, Transaction
from app.repositories.base import Repository


def _dec(value) -> Decimal:
    if value is None:
        return Decimal("0.00")
    return Decimal(str(value)).quantize(Decimal("0.01"))


class IbmiOdbcRepository(Repository):
    def __init__(self, dsn: str, uid: str, password: str):
        import pyodbc  # lazy: only needed for the IBM i path

        if not password:
            raise ValueError(
                "VB_ODBC_PASSWORD is not set. Put your PUB400 password "
                "in .env (never in git) or use VB_DB=sqlite."
            )
        conn_str = f"DSN={dsn};UID={uid};PWD={password}"
        self.conn = pyodbc.connect(conn_str, autocommit=True)
        self.conn.setdecoding(pyodbc.SQL_CHAR, encoding="utf-8")
        self.conn.setdecoding(pyodbc.SQL_WCHAR, encoding="utf-8")

    def init_db(self):
        # Tables are created by db/ibmi-ddl.sql in ACS Run SQL Scripts.
        # This method only checks the connection can read them.
        self.conn.execute("SELECT COUNT(*) FROM THET1.CUSTOMER")

    def close(self):
        self.conn.close()

    def _one(self, sql, params=()):
        cur = self.conn.execute(sql, params)
        row = cur.fetchone()
        return row

    def _all(self, sql, params=()):
        cur = self.conn.execute(sql, params)
        return cur.fetchall()

    # --- Customers ---
    def list_customers(self):
        rows = self._all(
            "SELECT CUSTOMER_ID, NAME, VILLAGE, PHONE, ID_CARD, CREATED_AT"
            " FROM THET1.CUSTOMER ORDER BY CUSTOMER_ID"
        )
        return [self._customer(r) for r in rows]

    def get_customer(self, customer_id):
        row = self._one(
            "SELECT CUSTOMER_ID, NAME, VILLAGE, PHONE, ID_CARD, CREATED_AT"
            " FROM THET1.CUSTOMER WHERE CUSTOMER_ID = ?",
            (customer_id,),
        )
        return self._customer(row) if row else None

    def search_customers(self, query):
        query = (query or "").strip()
        if not query:
            return self.list_customers()
        like = f"%{query.upper()}%"
        rows = self._all(
            "SELECT CUSTOMER_ID, NAME, VILLAGE, PHONE, ID_CARD, CREATED_AT"
            " FROM THET1.CUSTOMER"
            " WHERE UPPER(NAME) LIKE ? OR UPPER(VILLAGE) LIKE ?"
            " OR PHONE LIKE ? ORDER BY CUSTOMER_ID"
            " FETCH FIRST 50 ROWS ONLY",
            (like, like, f"%{query}%"),
        )
        return [self._customer(r) for r in rows]

    def save_customer(self, customer: Customer) -> Customer:
        cur = self.conn.execute(
            "INSERT INTO THET1.CUSTOMER (NAME, VILLAGE, PHONE, ID_CARD)"
            " VALUES (?, ?, ?, ?)",
            (customer.name, customer.village, customer.phone, customer.id_card),
        )
        cur.execute("SELECT IDENTITY_VAL_LOCAL() FROM SYSIBM.SYSDUMMY1")
        customer.customer_id = int(cur.fetchone()[0])
        return customer

    def update_customer(self, customer: Customer) -> Customer:
        self.conn.execute(
            "UPDATE THET1.CUSTOMER SET NAME = ?, VILLAGE = ?,"
            " PHONE = ?, ID_CARD = ? WHERE CUSTOMER_ID = ?",
            (customer.name, customer.village, customer.phone,
             customer.id_card, customer.customer_id),
        )
        return customer

    # --- Savings accounts ---
    def list_accounts(self):
        rows = self._all(
            "SELECT ACCOUNT_NO, CUSTOMER_ID, BALANCE, RATE_PERCENT,"
            " OPENED_AT, STATUS FROM THET1.SAVACCT ORDER BY ACCOUNT_NO"
        )
        return [self._account(r) for r in rows]

    def get_account(self, account_no):
        row = self._one(
            "SELECT ACCOUNT_NO, CUSTOMER_ID, BALANCE, RATE_PERCENT,"
            " OPENED_AT, STATUS FROM THET1.SAVACCT WHERE ACCOUNT_NO = ?",
            (account_no,),
        )
        return self._account(row) if row else None

    def save_account(self, account: SavingsAccount) -> SavingsAccount:
        existing = self.get_account(account.account_no)
        if existing is None:
            self.conn.execute(
                "INSERT INTO THET1.SAVACCT"
                " (ACCOUNT_NO, CUSTOMER_ID, BALANCE, RATE_PERCENT, STATUS)"
                " VALUES (?, ?, ?, ?, ?)",
                (account.account_no, account.customer_id,
                 str(account.balance), str(account.rate_percent),
                 account.status),
            )
        else:
            self.conn.execute(
                "UPDATE THET1.SAVACCT SET BALANCE = ?, RATE_PERCENT = ?,"
                " STATUS = ? WHERE ACCOUNT_NO = ?",
                (str(account.balance), str(account.rate_percent),
                 account.status, account.account_no),
            )
        return account

    def next_account_no(self) -> str:
        row = self._one(
            "SELECT MAX(ACCOUNT_NO) FROM THET1.SAVACCT"
        )
        last = row[0].strip() if row and row[0] else "SV-0000"
        number = int(last.split("-")[1]) + 1
        return f"SV-{number:04d}"

    # --- Loans ---
    def list_loans(self):
        rows = self._all(
            "SELECT LOAN_ID, CUSTOMER_ID, ACCOUNT_NO, PRINCIPAL,"
            " RATE_PERCENT, MONTHS, MONTHLY_PAYMENT, START_DATE, STATUS"
            " FROM THET1.LOAN ORDER BY LOAN_ID"
        )
        return [self._loan(r) for r in rows]

    def get_loan(self, loan_id):
        row = self._one(
            "SELECT LOAN_ID, CUSTOMER_ID, ACCOUNT_NO, PRINCIPAL,"
            " RATE_PERCENT, MONTHS, MONTHLY_PAYMENT, START_DATE, STATUS"
            " FROM THET1.LOAN WHERE LOAN_ID = ?",
            (loan_id,),
        )
        return self._loan(row) if row else None

    def save_loan(self, loan: Loan) -> Loan:
        if loan.loan_id is None:
            cur = self.conn.execute(
                "INSERT INTO THET1.LOAN (CUSTOMER_ID, ACCOUNT_NO, PRINCIPAL,"
                " RATE_PERCENT, MONTHS, MONTHLY_PAYMENT, STATUS)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (loan.customer_id, loan.account_no, str(loan.principal),
                 str(loan.rate_percent), loan.months,
                 str(loan.monthly_payment), loan.status),
            )
            cur.execute("SELECT IDENTITY_VAL_LOCAL() FROM SYSIBM.SYSDUMMY1")
            loan.loan_id = int(cur.fetchone()[0])
        else:
            self.conn.execute(
                "UPDATE THET1.LOAN SET STATUS = ? WHERE LOAN_ID = ?",
                (loan.status, loan.loan_id),
            )
        return loan

    # --- Transactions ---
    def add_transaction(self, txn: Transaction) -> Transaction:
        cur = self.conn.execute(
            "INSERT INTO THET1.TRANSACT"
            " (ACCOUNT_NO, LOAN_ID, TXN_TYPE, AMOUNT, BALANCE_AFTER, NOTE)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (txn.account_no, txn.loan_id, txn.txn_type, str(txn.amount),
             str(txn.balance_after), txn.note),
        )
        cur.execute("SELECT IDENTITY_VAL_LOCAL() FROM SYSIBM.SYSDUMMY1")
        txn.txn_id = int(cur.fetchone()[0])
        return txn

    def list_transactions(self, account_no, limit=50):
        rows = self._all(
            "SELECT TXN_ID, ACCOUNT_NO, LOAN_ID, TXN_TYPE, AMOUNT,"
            " BALANCE_AFTER, TXN_AT, NOTE FROM THET1.TRANSACT"
            " WHERE ACCOUNT_NO = ? ORDER BY TXN_ID DESC"
            " FETCH FIRST ? ROWS ONLY",
            (account_no, limit),
        )
        return [self._transaction(r) for r in rows]

    def list_all_transactions(self, limit=100, txn_type=None,
                              account_no=None, date_from=None,
                              date_to=None):
        # DB2: TXN_AT is a TIMESTAMP; DATE() takes its date part.
        sql = ("SELECT TXN_ID, ACCOUNT_NO, LOAN_ID, TXN_TYPE, AMOUNT,"
               " BALANCE_AFTER, TXN_AT, NOTE FROM THET1.TRANSACT"
               " WHERE 1 = 1")
        params = []
        if txn_type:
            sql += " AND TXN_TYPE = ?"
            params.append(txn_type)
        if account_no:
            sql += " AND ACCOUNT_NO = ?"
            params.append(account_no)
        if date_from:
            sql += " AND DATE(TXN_AT) >= DATE(?)"
            params.append(date_from)
        if date_to:
            sql += " AND DATE(TXN_AT) <= DATE(?)"
            params.append(date_to)
        sql += (" ORDER BY TXN_ID DESC"
                " FETCH FIRST ? ROWS ONLY")
        params.append(int(limit))
        rows = self._all(sql, tuple(params))
        return [self._transaction(r) for r in rows]

    def total_repaid(self, loan_id):
        row = self._one(
            "SELECT COALESCE(SUM(AMOUNT), 0) FROM THET1.TRANSACT"
            " WHERE LOAN_ID = ? AND TXN_TYPE = 'LOAN_REPAY'",
            (loan_id,),
        )
        return _dec(row[0])

    # --- Audit log (Phase 4) ---
    def add_audit(self, entry: AuditLog) -> AuditLog:
        cur = self.conn.execute(
            "INSERT INTO THET1.AUDITLOG"
            " (ACTOR, ACTION, ENTITY_TYPE, ENTITY_ID, DETAIL)"
            " VALUES (?, ?, ?, ?, ?)",
            (entry.actor, entry.action, entry.entity_type,
             entry.entity_id, entry.detail),
        )
        cur.execute("SELECT IDENTITY_VAL_LOCAL() FROM SYSIBM.SYSDUMMY1")
        entry.audit_id = int(cur.fetchone()[0])
        return entry

    def list_audit(self, limit=100, action=None, actor=None,
                   date_from=None, date_to=None):
        sql = ("SELECT AUDIT_ID, ACTOR, ACTION, ENTITY_TYPE,"
               " ENTITY_ID, DETAIL, CREATED_AT FROM THET1.AUDITLOG"
               " WHERE 1 = 1")
        params = []
        if action:
            sql += " AND ACTION = ?"
            params.append(action)
        if actor:
            sql += " AND ACTOR = ?"
            params.append(actor)
        if date_from:
            sql += " AND DATE(CREATED_AT) >= DATE(?)"
            params.append(date_from)
        if date_to:
            sql += " AND DATE(CREATED_AT) <= DATE(?)"
            params.append(date_to)
        sql += (" ORDER BY AUDIT_ID DESC"
                " FETCH FIRST ? ROWS ONLY")
        params.append(int(limit))
        rows = self._all(sql, tuple(params))
        return [self._audit(r) for r in rows]

    # --- Monthly interest postings (Phase 4) ---
    def get_interest_posting(self, month):
        row = self._one(
            "SELECT MONTH, DAYS, ACCOUNTS_COUNT, TOTAL_INTEREST,"
            " POSTED_BY, POSTED_AT FROM THET1.INTPOST WHERE MONTH = ?",
            (month,),
        )
        return self._posting(row) if row else None

    def save_interest_posting(self, posting: InterestPosting) \
            -> InterestPosting:
        if self.get_interest_posting(posting.month) is not None:
            raise ValueError(
                f"Interest for {posting.month} was already posted.")
        self.conn.execute(
            "INSERT INTO THET1.INTPOST"
            " (MONTH, DAYS, ACCOUNTS_COUNT, TOTAL_INTEREST, POSTED_BY)"
            " VALUES (?, ?, ?, ?, ?)",
            (posting.month, posting.days, posting.accounts_count,
             str(posting.total_interest), posting.posted_by),
        )
        return self.get_interest_posting(posting.month)

    def list_interest_postings(self):
        rows = self._all(
            "SELECT MONTH, DAYS, ACCOUNTS_COUNT, TOTAL_INTEREST,"
            " POSTED_BY, POSTED_AT FROM THET1.INTPOST ORDER BY MONTH DESC"
        )
        return [self._posting(r) for r in rows]

    # --- Global search (Phase 4) ---
    def search_accounts(self, query):
        query = (query or "").strip()
        if not query:
            return self.list_accounts()
        rows = self._all(
            "SELECT ACCOUNT_NO, CUSTOMER_ID, BALANCE, RATE_PERCENT,"
            " OPENED_AT, STATUS FROM THET1.SAVACCT"
            " WHERE ACCOUNT_NO LIKE ? ORDER BY ACCOUNT_NO"
            " FETCH FIRST 50 ROWS ONLY",
            (f"%{query}%",),
        )
        return [self._account(r) for r in rows]

    # --- Row mapping (pyodbc returns tuples, in SELECT order) ---
    @staticmethod
    def _audit(r) -> AuditLog:
        return AuditLog(audit_id=int(r[0]), actor=r[1].strip(),
                        action=r[2].strip(), entity_type=r[3].strip(),
                        entity_id=(r[4] or "").strip(),
                        detail=(r[5] or "").strip(),
                        created_at=str(r[6]) if r[6] else None)

    @staticmethod
    def _posting(r) -> InterestPosting:
        return InterestPosting(month=r[0].strip(), days=int(r[1]),
                               accounts_count=int(r[2]),
                               total_interest=_dec(r[3]),
                               posted_by=r[4].strip(),
                               posted_at=str(r[5]) if r[5] else None)
    @staticmethod
    def _customer(r) -> Customer:
        return Customer(customer_id=int(r[0]), name=r[1].strip(),
                        village=r[2].strip(), phone=(r[3] or "").strip(),
                        id_card=(r[4] or "").strip(),
                        created_at=str(r[5]) if r[5] else None)

    @staticmethod
    def _account(r) -> SavingsAccount:
        return SavingsAccount(account_no=r[0].strip(),
                              customer_id=int(r[1]), balance=_dec(r[2]),
                              rate_percent=_dec(r[3]),
                              opened_at=str(r[4]) if r[4] else None,
                              status=r[5].strip())

    @staticmethod
    def _loan(r) -> Loan:
        return Loan(loan_id=int(r[0]), customer_id=int(r[1]),
                    account_no=r[2].strip(), principal=_dec(r[3]),
                    rate_percent=_dec(r[4]), months=int(r[5]),
                    monthly_payment=_dec(r[6]),
                    start_date=str(r[7]) if r[7] else None,
                    status=r[8].strip())

    @staticmethod
    def _transaction(r) -> Transaction:
        return Transaction(txn_id=int(r[0]), account_no=r[1].strip(),
                           loan_id=int(r[2]) if r[2] is not None else None,
                           txn_type=r[3].strip(), amount=_dec(r[4]),
                           balance_after=_dec(r[5]),
                           txn_at=str(r[6]) if r[6] else None,
                           note=(r[7] or "").strip())
