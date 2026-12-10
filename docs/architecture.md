# Architecture — Myanmar Village Bank Savings & Loan System

## Goal of this design

A foundation that is **strong and expandable**: a new screen, a new
report, a new account type, or a new database must be addable in one
place, without fixing the other layers. That is why the system is built
in layers, each with one job, and why every layer talks to the next
through a narrow, written-down interface.

## The three layers

```
 Layer 3 — Presentation
    Flask web (app/routes, app/templates)
    Staff screens: login, accounts, deposit, withdraw, loan,
    balance, history. No SQL here, no interest maths here.
            |
            v  (calls services, never the database directly)
 Layer 2 — Business rules
    app/services/          (Python, Decimal only)
    src/cobol/             (COBOL, PIC 9(7)V99)
    Savings interest, loan interest, monthly repayment,
    deposit/withdraw/loan validation. Same formulas in
    both languages; Python is the web path, COBOL is the
    batch / exact-money path. See "One money rule" below.
            |
            v  (calls a repository interface, never SQL strings)
 Layer 1 — Data
    app/repositories/      (one interface, two implementations)
      sqlite_repo.py       local / dev, file village-bank.db
      ibmi_odbc_repo.py    live, IBM i DB2 via ODBC, library THET1
    db/schema.sql          SQLite DDL (dev)
    db/ibmi-ddl.sql        DB2 DDL (live, THET1)
    RPGLE programs         (src/rpgle/) maintain the same files
                           on IBM i and print the reports
```

## Why each layer exists

| Layer | Exists because | If it did not exist |
|---|---|---|
| Presentation (Flask) | Staff need screens; a web app is the easiest to learn and demo | Staff would type SQL / use green-screen only |
| Business rules (services + COBOL) | Interest maths must be identical everywhere and testable alone | Interest would be copied into every screen and drift apart |
| Data (repositories + DB) | The system must run locally (SQLite) and live (IBM i) without rewriting the web | Changing database would mean rewriting the whole web app |
| RPGLE on IBM i | The course teaches RPG/IBM i; the live record lives on IBM i | No IBM i part, and the capstone would not use the GIC classes |

## One money rule

Money is exact, everywhere:

- Database: `DECIMAL(13,2)` (SQLite and DB2).
- COBOL: `PIC 9(7)V99` (7 integer digits, 2 decimal digits).
- Python: `decimal.Decimal`, rounded `ROUND_HALF_UP` to 2 places.
- **Never `float` / `REAL` for money.** Floats round 0.1 + 0.2 to
  0.30000000000000004; a bank cannot do that.

Formulas (identical in `app/services/interest.py` and `src/cobol/`):

- **Savings interest (simple, per period):**
  `interest = principal x annual_rate_percent x days / 36500`
  Example: 500,000 MMK at 6% for 90 days = 500,000 x 6 x 90 / 36500
  = 7,397.26 MMK.
- **Loan monthly repayment (reducing balance):**
  `r = annual_rate_percent / 1200` (monthly rate),
  `payment = P x r x (1+r)^n / ((1+r)^n - 1)`,
  where `P` = loan amount, `n` = months.
  Example: 1,000,000 MMK at 12% for 12 months = 88,848.79 MMK/month.
  If `r = 0`, `payment = P / n`.

If a rate changes, change it in one place per language (the service /
the COBOL program's rate field) and in the tests — never in a template.

## Database abstraction — how SQLite and IBM i share the system

`app/repositories/base.py` defines one interface every repository must
implement: `get_customer`, `list_customers`, `save_customer`,
`get_account`, `list_accounts`, `save_account`, `get_loan`,
`list_loans`, `save_loan`, `add_transaction`, `list_transactions`,
plus `init_db` (create tables) and `close`.

- `sqlite_repo.py` implements it with Python's built-in `sqlite3`.
- `ibmi_odbc_repo.py` implements it with `pyodbc` and the ACS ODBC
  driver (`DSN=PUB400`, `UID=THET`, library `THET1`).
- `app/config.py` chooses which one from the environment variable
  `VB_DB` (`sqlite` by default, `ibmi` when configured).
- Routes and services only ever use the interface. They do not know
  which database is behind it. Switching database = changing one
  setting, not rewriting the app.

Tables (same in both databases, see `db/schema.sql` / `db/ibmi-ddl.sql`):

```
CUSTOMER (customer_id PK, name, village, phone, id_card, created_at)
    1 ──< SAVINGS_ACCOUNT (account_no PK, customer_id FK,
    |                     balance DECIMAL(13,2), rate_percent,
    |                     opened_at, status)
    |
    +──< LOAN (loan_id PK, customer_id FK, account_no FK,
    |          principal, rate_percent, months, monthly_payment,
    |          start_date, status)
    |
    +──< TRANSACTION (txn_id PK, account_no FK, loan_id FK NULL,
                      txn_type, amount, balance_after, txn_at, note)
```

- `TRANSACTION.txn_type`: `DEPOSIT`, `WITHDRAW`, `INTEREST`,
  `LOAN_DISBURSE`, `LOAN_REPAY`.
- `TRANSACTION` is a reserved word in SQLite, so the SQLite schema
  creates it quoted (`"TRANSACTION"`); on IBM i the table is named
  `TRANSACT` (see `db/ibmi-ddl.sql`).
- Every deposit / withdrawal / repayment writes a `TRANSACTION` row
  with `balance_after`, so the balance can always be rebuilt and
  checked by hand — this is the audit trail.
- Seed data (3 sample customers) is invented sample data only, no
  real personal data.

## RPGLE on IBM i — what it owns

Library `THET1`, source file `QRPGLESRC` (source type `RPGLE`):

| Member | Job |
|---|---|
| `CUSTMAINT` | Customer maintenance: add / change / display a customer |
| `SAVMAINT` | Savings account maintenance: open, deposit, withdraw |
| `LOANMAINT` | Loan maintenance: new loan, repayment |
| `CUSTLIST` | Printed report: customer list with savings balances |

RPGLE programs use the same `THET1` files as the Flask ODBC path, so
a record added in RPG appears on the web, and a deposit made on the
web appears in the RPG report. RPG III (`PNAME`) is a learning
example only and is **not** part of this system — the capstone core
is RPGLE free-format.

COBOL (`src/cobol/`) is the exact-money batch path: `SAVINT`
(savings interest for a period) and `LOANINT` (loan interest +
monthly repayment). On IBM i, COBOL reads the same `THET1` files;
locally, GnuCOBOL compiles the same source with test values.
Differences between GnuCOBOL and IBM i COBOL are marked in comments
in each program — read them before compiling on IBM i.

## How to expand this foundation (without fixing it)

| Future need | Where to change — and only there |
|---|---|
| New staff screen | Add a blueprint in `app/routes/` + a template; services unchanged |
| New report | Add an RPGLE member in `src/rpgle/` or a Flask route; tables unchanged |
| New account type | Add a `status` / type value and a service rule; other layers unchanged |
| New database | Add one repository implementing `base.py`; routes/services unchanged |
| New interest rule | Change the formula in `services/interest.py` + `src/cobol/`, update `tests/` |
| More security | Add roles in `app/routes/auth.py`; services unchanged |
| Mobile / API later | Add a JSON blueprint reusing the same services; no new business logic |

Rule of thumb: **if a change touches two layers, the interface between
them is wrong — fix the interface, not both layers.**

## Migration and seeding (Phase 2)

- **Local (SQLite):** `python scripts/seed.py` creates the tables
  and the 3 sample customers. It calls `init_db()` twice on
  purpose — the second run must add nothing. It is safe to run
  the script again any time; `db/schema.sql` uses
  `CREATE TABLE IF NOT EXISTS` and `INSERT OR IGNORE`.
  `python scripts/seed.py --fresh` deletes the local DB first.
- **Live (IBM i):** `db/ibmi-ddl.sql` creates the same tables in
  `THET1`. Its seed rows are guarded with `WHERE NOT EXISTS`,
  so running the file twice adds nothing. There is no automatic
  migration on IBM i — the student runs the SQL file once in
  ACS Run SQL Scripts (see `docs/setup-windows.md`).
- **One money rule, one schedule:** the loan total interest is
  the sum of the month-by-month schedule interest
  (`repayment_schedule()` in Python, the PERFORM loop in
  `LOANINT.cbl`), not payment x months. The final month is
  adjusted so the balance ends at exactly 0.00. On the
  1,000,000 / 12% / 12-month example the schedule total is
  66,185.45; payment x months would give 66,185.48. The
  schedule is what the customer actually pays, so it is the
  honest total — and `remaining_due()` uses it, so it always
  matches the schedule on the loan screen. Phase 2 caught this
  0.03 difference in testing and fixed COBOL to match Python.
- **Thread safety (Phase 2):** the SQLite repository holds one
  shared connection. Gunicorn serves requests on several
  threads, and SQLite rejects a connection used from another
  thread — the live gunicorn smoke test crashed on this.
  The fix, in `sqlite_repo.py`: `check_same_thread=False`
  plus one `threading.RLock` guarding every statement and
  commit (`_exec` / `_commit`). Honest limit: the lock makes
  each *statement* atomic, not a whole multi-statement flow
  (deposit = save + audit row). That is acceptable for a
  one-staff demo; the IBM i path uses autocommit per statement
  in the same way.

## Security notes

- Staff login is a simple username/password check in
  `app/routes/auth.py` for the demo. Passwords are checked against
  environment variables (`VB_STAFF_USER`, `VB_STAFF_PASSWORD`), never
  stored in git. Before real use, replace this with hashed passwords
  in the database — the login blueprint is the one place to change.
- `.env` is git-ignored. Never commit it, never commit the PUB400
  password, never commit tokens.
- The ODBC repository never builds SQL by string-concatenating user
  input; it uses parameterised queries (`?` placeholders).

## What is deliberately not in the foundation

- No real customer data, no real money, no live trading.
- No payment gateway, no SMS, no mobile app — those are future
  expansions, not the capstone core.
- No RPG III in the core, no trailing / time-based exits, no
  StockSystem rules — those belong to a different project.

## Phase 3 — UI/UX and full bank functions (Dec 10, 2026)

- Design system in `app/static/css/` (main / components / login /
  dashboard / print) and `app/static/js/` (main / dashboard / forms /
  search). No external fonts, images or frameworks — the site works
  offline and on Render. `app/templates/base.html` is the one layout
  (sidebar + top bar); every screen extends it. Shared pieces live
  in `app/templates/components/` (macros, transaction table).
  The old `app/static/style.css` is no longer used by any template.
- New blueprints reuse the old services/repositories, nothing was
  duplicated: `routes/customers.py` (list + edit, via
  `services/customer_service.py`), `routes/transactions.py`
  (full history, via `Repository.list_all_transactions`),
  `routes/reports.py` (monthly report, via
  `services/report_service.py`), plus a loan list in
  `routes/loans.py` and a printable statement in
  `routes/accounts.py` (via `services/statement_service.py`).
- Money formatting is one helper: `app/utils/format.py`
  (`format_kyat` → "1,500,000.00 Ks"), exposed to templates as
  the `| money` / `| kyat` Jinja filters in `app/__init__.py`.
- Overdue = ACTIVE loan whose due date (start date + months)
  has passed with money still owed (`app/utils/format.py`:
  `loan_due_date`, `months_overdue`).
