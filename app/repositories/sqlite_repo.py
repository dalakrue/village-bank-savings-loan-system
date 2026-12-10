"""SQLite repository (local / dev).

Implements app.repositories.base.Repository with Python's built-in
sqlite3. The database file is created from db/schema.sql on first
use (init_db). No server, no password, no extra install.
"""

import sqlite3
import threading
from decimal import Decimal
from pathlib import Path

from app.models import AuditLog, Customer, InterestPosting, Loan, \
    SavingsAccount, Transaction
from app.repositories.base import Repository

SCHEMA_PATH = Path(__file__).resolve().parent.parent.parent / "db" / "schema.sql"


def _dec(value) -> Decimal:
    if value is None:
        return Decimal("0.00")
    return Decimal(str(value)).quantize(Decimal("0.01"))


class SqliteRepository(Repository):
    def __init__(self, db_path: str):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        # One shared connection, used by every request thread
        # (gunicorn --threads). check_same_thread=False allows
        # that, and self._lock makes every statement atomic —
        # without the lock, two threads could interleave a
        # deposit and a withdrawal and corrupt the balance.
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._lock = threading.RLock()
        self.conn.row_factory = sqlite3.Row
        self._exec("PRAGMA foreign_keys = ON")

    def init_db(self):
        # Idempotent: db/schema.sql uses CREATE TABLE IF NOT EXISTS
        # and INSERT OR IGNORE, so running this twice (every app
        # start, or scripts/seed.py) never duplicates seed data.
        with self._lock:
            self.conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
            self._commit()

    def close(self):
        with self._lock:
            self.conn.close()

    def _exec(self, sql, params=()):
        """Run one statement under the lock; returns the cursor."""
        with self._lock:
            return self.conn.execute(sql, params)

    def _commit(self):
        """Commit under the same lock, so a commit can never land
        between another thread's statement and its own commit."""
        with self._lock:
            self.conn.commit()

    # --- Customers ---
    def list_customers(self):
        rows = self._exec(
            "SELECT * FROM CUSTOMER ORDER BY customer_id"
        ).fetchall()
        return [self._customer(r) for r in rows]

    def get_customer(self, customer_id):
        row = self._exec(
            "SELECT * FROM CUSTOMER WHERE customer_id = ?", (customer_id,)
        ).fetchone()
        return self._customer(row) if row else None

    def search_customers(self, query):
        query = (query or "").strip()
        if not query:
            return self.list_customers()
        like = f"%{query}%"
        rows = self._exec(
            "SELECT * FROM CUSTOMER WHERE name LIKE ? COLLATE NOCASE"
            " OR village LIKE ? COLLATE NOCASE OR phone LIKE ?"
            " ORDER BY customer_id LIMIT 50",
            (like, like, like),
        ).fetchall()
        return [self._customer(r) for r in rows]

    def save_customer(self, customer: Customer) -> Customer:
        cur = self._exec(
            "INSERT INTO CUSTOMER (name, village, phone, id_card)"
            " VALUES (?, ?, ?, ?)",
            (customer.name, customer.village, customer.phone, customer.id_card),
        )
        self._commit()
        customer.customer_id = cur.lastrowid
        return customer

    def update_customer(self, customer: Customer) -> Customer:
        self._exec(
            "UPDATE CUSTOMER SET name = ?, village = ?, phone = ?,"
            " id_card = ? WHERE customer_id = ?",
            (customer.name, customer.village, customer.phone,
             customer.id_card, customer.customer_id),
        )
        self._commit()
        return customer

    # --- Savings accounts ---
    def list_accounts(self):
        rows = self._exec(
            "SELECT * FROM SAVINGS_ACCOUNT ORDER BY account_no"
        ).fetchall()
        return [self._account(r) for r in rows]

    def get_account(self, account_no):
        row = self._exec(
            "SELECT * FROM SAVINGS_ACCOUNT WHERE account_no = ?", (account_no,)
        ).fetchone()
        return self._account(row) if row else None

    def save_account(self, account: SavingsAccount) -> SavingsAccount:
        existing = self.get_account(account.account_no)
        if existing is None:
            self._exec(
                "INSERT INTO SAVINGS_ACCOUNT"
                " (account_no, customer_id, balance, rate_percent, status)"
                " VALUES (?, ?, ?, ?, ?)",
                (account.account_no, account.customer_id, str(account.balance),
                 str(account.rate_percent), account.status),
            )
        else:
            self._exec(
                "UPDATE SAVINGS_ACCOUNT SET balance = ?, rate_percent = ?,"
                " status = ? WHERE account_no = ?",
                (str(account.balance), str(account.rate_percent),
                 account.status, account.account_no),
            )
        self._commit()
        return account

    def next_account_no(self) -> str:
        row = self._exec(
            "SELECT MAX(account_no) AS m FROM SAVINGS_ACCOUNT"
        ).fetchone()
        last = row["m"] if row and row["m"] else "SV-0000"
        number = int(last.split("-")[1]) + 1
        return f"SV-{number:04d}"

    # --- Loans ---
    def list_loans(self):
        rows = self._exec(
            "SELECT * FROM LOAN ORDER BY loan_id"
        ).fetchall()
        return [self._loan(r) for r in rows]

    def get_loan(self, loan_id):
        row = self._exec(
            "SELECT * FROM LOAN WHERE loan_id = ?", (loan_id,)
        ).fetchone()
        return self._loan(row) if row else None

    def save_loan(self, loan: Loan) -> Loan:
        if loan.loan_id is None:
            cur = self._exec(
                "INSERT INTO LOAN (customer_id, account_no, principal,"
                " rate_percent, months, monthly_payment, status)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (loan.customer_id, loan.account_no, str(loan.principal),
                 str(loan.rate_percent), loan.months,
                 str(loan.monthly_payment), loan.status),
            )
            self._commit()
            loan.loan_id = cur.lastrowid
        else:
            self._exec(
                "UPDATE LOAN SET status = ? WHERE loan_id = ?",
                (loan.status, loan.loan_id),
            )
            self._commit()
        return loan

    # --- Transactions ---
    def add_transaction(self, txn: Transaction) -> Transaction:
        cur = self._exec(
            'INSERT INTO "TRANSACTION"'
            " (account_no, loan_id, txn_type, amount, balance_after, note)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (txn.account_no, txn.loan_id, txn.txn_type, str(txn.amount),
             str(txn.balance_after), txn.note),
        )
        self._commit()
        txn.txn_id = cur.lastrowid
        return txn

    def list_transactions(self, account_no, limit=50):
        rows = self._exec(
            'SELECT * FROM "TRANSACTION" WHERE account_no = ?'
            " ORDER BY txn_id DESC LIMIT ?",
            (account_no, limit),
        ).fetchall()
        return [self._transaction(r) for r in rows]

    def list_all_transactions(self, limit=100, txn_type=None,
                              account_no=None, date_from=None,
                              date_to=None):
        sql = 'SELECT * FROM "TRANSACTION" WHERE 1 = 1'
        params = []
        if txn_type:
            sql += " AND txn_type = ?"
            params.append(txn_type)
        if account_no:
            sql += " AND account_no = ?"
            params.append(account_no)
        if date_from:
            sql += " AND date(txn_at) >= date(?)"
            params.append(date_from)
        if date_to:
            sql += " AND date(txn_at) <= date(?)"
            params.append(date_to)
        sql += " ORDER BY txn_id DESC LIMIT ?"
        params.append(int(limit))
        rows = self._exec(sql, tuple(params)).fetchall()
        return [self._transaction(r) for r in rows]

    def total_repaid(self, loan_id):
        row = self._exec(
            'SELECT COALESCE(SUM(amount), 0) AS total FROM "TRANSACTION"'
            " WHERE loan_id = ? AND txn_type = 'LOAN_REPAY'",
            (loan_id,),
        ).fetchone()
        return _dec(row["total"])

    # --- Audit log (Phase 4) ---
    def add_audit(self, entry: AuditLog) -> AuditLog:
        cur = self._exec(
            "INSERT INTO AUDIT_LOG"
            " (actor, action, entity_type, entity_id, detail)"
            " VALUES (?, ?, ?, ?, ?)",
            (entry.actor, entry.action, entry.entity_type,
             entry.entity_id, entry.detail),
        )
        self._commit()
        entry.audit_id = cur.lastrowid
        return entry

    def list_audit(self, limit=100, action=None, actor=None,
                   date_from=None, date_to=None):
        sql = "SELECT * FROM AUDIT_LOG WHERE 1 = 1"
        params = []
        if action:
            sql += " AND action = ?"
            params.append(action)
        if actor:
            sql += " AND actor = ?"
            params.append(actor)
        if date_from:
            sql += " AND date(created_at) >= date(?)"
            params.append(date_from)
        if date_to:
            sql += " AND date(created_at) <= date(?)"
            params.append(date_to)
        sql += " ORDER BY audit_id DESC LIMIT ?"
        params.append(int(limit))
        rows = self._exec(sql, tuple(params)).fetchall()
        return [self._audit(r) for r in rows]

    # --- Monthly interest postings (Phase 4) ---
    def get_interest_posting(self, month):
        row = self._exec(
            "SELECT * FROM INTEREST_POSTING WHERE month = ?", (month,)
        ).fetchone()
        return self._posting(row) if row else None

    def save_interest_posting(self, posting: InterestPosting) \
            -> InterestPosting:
        if self.get_interest_posting(posting.month) is not None:
            raise ValueError(
                f"Interest for {posting.month} was already posted.")
        self._exec(
            "INSERT INTO INTEREST_POSTING"
            " (month, days, accounts_count, total_interest, posted_by)"
            " VALUES (?, ?, ?, ?, ?)",
            (posting.month, posting.days, posting.accounts_count,
             str(posting.total_interest), posting.posted_by),
        )
        self._commit()
        return self.get_interest_posting(posting.month)

    def list_interest_postings(self):
        rows = self._exec(
            "SELECT * FROM INTEREST_POSTING ORDER BY month DESC"
        ).fetchall()
        return [self._posting(r) for r in rows]

    # --- Global search (Phase 4) ---
    def search_accounts(self, query):
        query = (query or "").strip()
        if not query:
            return self.list_accounts()
        like = f"%{query}%"
        rows = self._exec(
            "SELECT * FROM SAVINGS_ACCOUNT WHERE account_no LIKE ?"
            " ORDER BY account_no LIMIT 50",
            (like,),
        ).fetchall()
        return [self._account(r) for r in rows]

    # --- Row mapping ---
    @staticmethod
    def _audit(r) -> AuditLog:
        return AuditLog(audit_id=r["audit_id"], actor=r["actor"],
                        action=r["action"], entity_type=r["entity_type"],
                        entity_id=r["entity_id"] or "",
                        detail=r["detail"] or "",
                        created_at=r["created_at"])

    @staticmethod
    def _posting(r) -> InterestPosting:
        return InterestPosting(month=r["month"], days=r["days"],
                               accounts_count=r["accounts_count"],
                               total_interest=_dec(r["total_interest"]),
                               posted_by=r["posted_by"],
                               posted_at=r["posted_at"])
    @staticmethod
    def _customer(r) -> Customer:
        return Customer(customer_id=r["customer_id"], name=r["name"],
                        village=r["village"], phone=r["phone"] or "",
                        id_card=r["id_card"] or "",
                        created_at=r["created_at"])

    @staticmethod
    def _account(r) -> SavingsAccount:
        return SavingsAccount(account_no=r["account_no"],
                              customer_id=r["customer_id"],
                              balance=_dec(r["balance"]),
                              rate_percent=_dec(r["rate_percent"]),
                              opened_at=r["opened_at"], status=r["status"])

    @staticmethod
    def _loan(r) -> Loan:
        return Loan(loan_id=r["loan_id"], customer_id=r["customer_id"],
                    account_no=r["account_no"], principal=_dec(r["principal"]),
                    rate_percent=_dec(r["rate_percent"]), months=r["months"],
                    monthly_payment=_dec(r["monthly_payment"]),
                    start_date=r["start_date"], status=r["status"])

    @staticmethod
    def _transaction(r) -> Transaction:
        return Transaction(txn_id=r["txn_id"], account_no=r["account_no"],
                           loan_id=r["loan_id"], txn_type=r["txn_type"],
                           amount=_dec(r["amount"]),
                           balance_after=_dec(r["balance_after"]),
                           txn_at=r["txn_at"], note=r["note"] or "")
