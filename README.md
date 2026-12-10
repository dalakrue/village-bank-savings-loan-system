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
├── requirements.txt          Flask only
├── run.py                    Start the Flask web app
├── docs/
│   ├── architecture.md       Layered design and why it expands safely
│   └── setup-windows.md      Setup on Windows, step by step
├── db/
│   ├── schema.sql            SQLite schema + seed data
│   └── ibmi-ddl.sql          DB2 schema for IBM i, library THET1
├── src/
│   ├── cobol/                SAVINT, LOANINT, MONEY copybook
│   └── rpgle/                CUSTMAINT, SAVMAINT, LOANMAINT, CUSTLIST
├── app/
│   ├── __init__.py           App factory (create_app)
│   ├── config.py             Env-based config, SQLite default
│   ├── models.py             Dataclasses for the 4 tables
│   ├── services/             Interest + savings/loan business rules
│   ├── repositories/         SQLite repo + IBM i ODBC repo, same interface
│   ├── routes/               Blueprints: login, accounts, loans
│   ├── templates/            Staff screens (Jinja2)
│   └── static/               style.css
└── tests/
    ├── test_interest.py      Savings + loan interest (pure Python)
    └── test_services.py      Savings/loan services on a temp SQLite DB
```

## Quick start (local, no IBM i needed)

```bat
REM Windows, in the project folder:
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python run.py
```

Then open http://127.0.0.1:5000 — demo login `staff` / `staff123`
(change this in `.env` before any real use).

Local data lives in `instance/village-bank.db`, created automatically
from `db/schema.sql` on first run.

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

Foundation (this repo): database, COBOL interest programs, RPGLE
maintenance + report programs, Flask web with login/accounts/loans,
and tests for the interest maths. To be done by the student:
run it on PUB400, compile the RPGLE members, test end-to-end,
get teacher approval of the proposal.
