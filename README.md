# Myanmar Village Bank Savings & Loan System

A small, working savings and loan system for a village bank in Myanmar —
replacing paper books and hand-calculated interest with one shared record
used by COBOL, RPG on IBM i, and a Python Flask web application.

**BE Hons CSE Capstone Project — CSE 5000, I Semester 2026–2027 (20 credits)**

- **Student:** Thet Oo Maung — MIIT Roll No. `2021-miit-cse-077`
- **Organisation:** GIC Myanmar (Global Innovation Consulting Myanmar Co., Ltd.)
- **Company Supervisor:** Hnin Hmone Win, GIC Myanmar — Phone `09-978408227`
  (No supervisor email is known; do not invent one.)
- **Time frame:** 16 weeks, 1 December 2026 – 31 March 2027
  (main build about 3 months; March is final report + seminar only)
- **All tools are free.** No payment, no card — laptop + internet only.

## What it does

| Function | Who uses it |
|---|---|
| Open a savings account, deposit, withdraw | Village bank staff (Flask web) |
| Savings interest, calculated exactly in COBOL | System (COBOL) |
| Give a loan, monthly repayment schedule | Village bank staff (Flask web) |
| Loan interest + repayment, calculated exactly in COBOL | System (COBOL) |
| Customer, savings, loan and transaction records on IBM i | RPG programs (IBM i) |
| Printed customer list and loan report | RPG programs (IBM i) |
| Balance, history, staff login | Flask web |
| Search customers, customer detail page | Flask web (Phase 2) |
| Month-by-month repayment schedule | Flask web (Phase 2) |
| Change staff password | Flask web (Phase 2) |
| Health check for the host (`/healthz`) | Flask web (Phase 2) |
| Beautiful bank UI: sidebar, stat cards, badges, money as 1,500,000.00 Ks | Flask web (Phase 3) |
| Customer list with village filter, edit customer | Flask web (Phase 3) |
| Close a zero-balance account, printable account statement | Flask web (Phase 3) |
| Full transaction history with type / account / date filters | Flask web (Phase 3) |
| Loan list with remaining due and OVERDUE follow-up | Flask web (Phase 3) |
| Monthly reports (by type, new loans, interest earned), printable | Flask web (Phase 3) |
| Dashboard chart: deposits vs withdrawals, last 6 months | Flask web (Phase 3) |
| Audit log — every staff action with who/when/what | Flask web (Phase 4, admin only) |
| Loan eligibility check — Pass / Review / Reject with reasons | Flask web (Phase 4) |
| Monthly interest posting — all active accounts, once per month | Flask web (Phase 4, admin only) |
| CSV export (customers, loans, transactions) + printable passbook | Flask web (Phase 4) |
| Dashboard: overdue days, top savers, recent audit, loans-by-status chart | Flask web (Phase 4) |
| English / Myanmar toggle (navigation + dashboard cards) | Flask web (Phase 4) |
| Staff roles — staff (day-to-day) and admin (password / interest / audit) | Flask web (Phase 4) |
| Global search — customers by name/village/phone, accounts by number | Flask web (Phase 4) |

## Architecture (text diagram)

```
                    +------------------+
                    |  Flask web (staff)|
                    |  Python + SQLite |
                    |  or IBM i via ODBC|
                    +--------+---------+
                             |  same tables, same rules
              +--------------+--------------+
              |                             |
   +----------+----------+       +----------+----------+
   |  IBM i (PUB400)     |       |  COBOL (GnuCOBOL)   |
   |  Library THET1      |       |  exact-money maths  |
   |  RPGLE programs     |       |  SAVINT / LOANINT   |
   |  CUST / SAV / LOAN  |       |  PIC 9(7)V99        |
   +---------------------+       +---------------------+
```

The rule that keeps the foundation strong: **one shared record, one set
of money rules.** The Flask web, the RPG programs and the COBOL programs
all read and write the same tables (`CUSTOMER`, `SAVINGS_ACCOUNT`,
`LOAN`, `TRANSACTION`), and all interest maths follows the same
formulas, in `app/services/interest.py` (Python) and in `src/cobol/`
(COBOL). A new screen, a new report, or a new account type is added in
one layer only — the other layers do not change. See
[`docs/architecture.md`](docs/architecture.md).

## Tech stack — all free

| Layer | Technology | Cost |
|---|---|---|
| Exact-money calculation | GnuCOBOL (OpenCobolIDE / VS Code) | Free |
| Files, transactions, reports | RPGLE on IBM i 7.5, PUB400 (free IBM i) | Free |
| Web application | Python 3.12 + Flask | Free |
| Local / dev database | SQLite (built into Python) | Free |
| Live database | IBM i DB2 via ODBC (ACS driver, free with ACS) | Free |
| Editor | VS Code + Code for IBM i extension | Free |
| Version control | Git + GitHub | Free |

## Folder structure

```
village-bank-savings-loan-system/
├── README.md                 Project overview (this file)
├── LICENSE                   MIT licence
├── .gitignore
├── .env.example              Copy to .env; never commit real passwords
├── requirements.txt          Flask + gunicorn (production server)
├── run.py                    Start the Flask web app (local)
├── wsgi.py                   Production entry point (gunicorn wsgi:app)
├── Procfile                  Render start command
├── render.yaml               Render free-tier service definition
├── docs/
│   ├── architecture.md       Layered design and why it expands safely
│   ├── setup-windows.md      Setup on Windows, step by step
│   ├── deploy.md             Free deployment, click by click (Render first)
│   └── validation.md         Validation results, Phase 2 (honest numbers)
├── db/
│   ├── schema.sql            SQLite schema + seed data
│   └── ibmi-ddl.sql          DB2 schema for IBM i, library THET1
├── scripts/
│   └── seed.py               Create / seed the local DB, idempotent
├── src/
│   ├── cobol/                SAVINT, LOANINT, MONEY copybook
│   └── rpgle/                CUSTMAINT, SAVMAINT, LOANMAINT, CUSTLIST
├── app/
│   ├── __init__.py           App factory (create_app) + /healthz
│   ├── config.py             Env-based config, SQLite default
│   ├── models.py             Dataclasses for the 4 tables
│   ├── services/             Interest + savings/loan business rules
│   ├── repositories/         SQLite repo + IBM i ODBC repo, same interface
│   ├── routes/               Blueprints: login, accounts, loans
│   ├── templates/            Staff screens (Jinja2)
│   └── static/               style.css
└── tests/
    ├── test_interest.py      Savings + loan interest (pure Python)
    ├── test_services.py      Savings/loan services on a temp SQLite DB
    ├── test_migration.py     Seed idempotency, search, repayment schedule
    └── test_web.py           Full staff flow in the Flask test client
```

## Quick start (local, no IBM i needed)

```bat
REM Windows, in the project folder:
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python scripts/seed.py
python run.py
```

Then open http://127.0.0.1:5000 — demo logins `staff` / `staff123`
(day-to-day work) and `admin` / `admin123` (also: change password,
post monthly interest, view the audit log). Change both in `.env`
before any real use.

## Staff roles (Phase 4)

Two demo logins, from the environment (`.env` / Render dashboard):

| Login | Role | Can do |
|---|---|---|
| `staff` / `VB_STAFF_PASSWORD` | staff | Everything day-to-day: customers, accounts, deposits, withdrawals, loans, repayments, reports, exports, search |
| `admin` / `VB_ADMIN_PASSWORD` | admin | Everything staff can do, **plus**: change the staff password, post monthly interest, view the audit log |

Set `VB_ADMIN_USER` / `VB_ADMIN_PASSWORD` in `.env` (see
`.env.example`). In production a real admin password is required —
the app refuses to start with the demo `admin123`, just as it
refuses the demo staff password. The role is stored in the login
session and shown in the sidebar; admin-only pages are guarded
by `admin_required` in `app/routes/auth.py`.

Local data lives in `instance/village-bank.db`, created by
`scripts/seed.py` (safe to run twice — it never duplicates
the sample data). Delete that file, or run
`python scripts/seed.py --fresh`, to start fresh.

## Free website (Render)

The app is ready to deploy on Render's free tier — no card.
You create the free account yourself; the exact steps are in
[`docs/deploy.md`](docs/deploy.md). The Render site is the
free demo / seminar site (it sleeps when idle, and its SQLite
file resets on redeploy); the permanent record is IBM i.
A PythonAnywhere free fallback is in the same document.

## Quick start (with IBM i / PUB400)

1. Set up PUB400 and ACS as in [`docs/setup-windows.md`](docs/setup-windows.md).
2. Create the files on IBM i: run `db/ibmi-ddl.sql` in ACS Run SQL Scripts,
   or `RUNSQLSTM` — library `THET1`.
3. In `.env` set `VB_DB=ibmi` and `VB_ODBC_DSN=PUB400`, `VB_ODBC_UID=THET`
   (password is asked for / stored only in your own `.env`, never in git).
4. Compile the RPGLE members in `src/rpgle/` into `THET1/QRPGLESRC`
   (source type `RPGLE`) and the COBOL programs with GnuCOBOL.
5. Run `python run.py` — the web now reads the same IBM i files.

## 16-week plan

| Weeks | Work |
|---|---|
| 1–4, Dec 2026 | COBOL + RPG core; database design; this project outline |
| 5–8, Jan 2027 | Flask web + SQLite, then ODBC to IBM i; mid-term report + seminar |
| 9–12, Feb 2027 | Integration, login security, validation, testing, RPG reports |
| 13–16, Mar 2027 | Final report, slides, live demo, final seminar — no new building |

## Rules of this foundation

- **Exact money only.** Money is `DECIMAL(13,2)` in the database,
  `PIC 9(7)V99` in COBOL, `Decimal` in Python. Never `float` for money.
- **No passwords in git.** Passwords live only in `.env` (ignored by git).
  The PUB400 password is never written in this repo.
- **One interface, two databases.** `repositories/` has one interface;
  SQLite and IBM i ODBC both implement it, so the web works with either.
- **RPGLE, not RPG III, for the capstone core.** RPG III (`PNAME`) is a
  learning example only and is not part of this system.
- **Seed data is invented sample data only** — 3 sample village customers,
  no real personal data.

## Status

Phase 4 (this repo, Dec 10, 2026): audit log, loan eligibility
check, monthly interest posting (idempotent per month), CSV
export + printable passbook, dashboard improvements (overdue
days, top savers, recent audit, loans-by-status chart),
English/Myanmar toggle, staff/admin roles, and global search.
Validation results: see [`docs/validation.md`](docs/validation.md)
— 38 tests from Phase 3 plus the new Phase 4 tests, COBOL and
Python agree exactly (loan total interest 66,185.45 on the
1,000,000 / 12% / 12-month example).

Phase 3 (Dec 10, 2026): beautiful bank UI, customer list with
village filter, edit customer, close a zero-balance account,
printable account statement, full transaction history with
filters, loan list with remaining due and OVERDUE follow-up,
monthly reports, dashboard chart.

Phase 2 (Dec 10, 2026): everything in the foundation, plus
customer search, customer detail page, month-by-month
repayment schedule, change-password page, health check
(`/healthz`), an idempotent seed/migration script
(`scripts/seed.py`), a thread-safe SQLite repository (the live
gunicorn test found and fixed a thread crash), production
guards (no default secret key in production, debug off), and
free deployment config for Render (`render.yaml`, `Procfile`,
`wsgi.py`) with click-by-click steps in `docs/deploy.md`.

To be done by the student: create the free Render account
and deploy (steps in `docs/deploy.md`); run it on PUB400
(`db/ibmi-ddl.sql`, compile the RPGLE members with
`CRTSQLRPGI`); get teacher approval of the proposal.
