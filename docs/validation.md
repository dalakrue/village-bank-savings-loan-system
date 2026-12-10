# Validation — Phase 2 (December 10, 2026)

Honest results only. Every number below was actually run in
this VM. Nothing was invented, and what could NOT be checked
is listed at the bottom.

## Environment

- Python 3.12.3, Flask 3.1.0, gunicorn 22.0.0 (venv, installed
  from `requirements.txt`)
- GnuCOBOL 3.1.2 — reinstalled with `apt` for this validation
  (the VM had been restarted since Phase 1 and the apt install
  did not survive; the apt mirror was slow and was switched to
  `archive.ubuntu.com` first)
- SQLite (Python built-in), no IBM i access from this VM

## Results

| # | Check | Result |
|---|---|---|
| 1 | `python -m py_compile` on all Python files (app, tests, scripts, run.py, wsgi.py) | PASS |
| 2 | `python -m unittest discover -s tests` — 23 tests | PASS — 23/23 (was 13/13 in Phase 1; +10 new) |
| 3 | Interest tests (8) — savings + loan formulas | PASS |
| 4 | Service tests (5) — deposit/withdraw/interest/loan/repay, over-withdraw blocked | PASS |
| 5 | Migration tests (6) — seed idempotent, search, schedule sums, 0% schedule | PASS |
| 6 | Web tests (4) — login required, wrong password, full staff flow, change password | PASS |
| 7 | `python scripts/seed.py` twice, same DB | PASS — 3 customers, 3 accounts, 1 loan both times, no duplicates |
| 8 | `python scripts/seed.py --fresh` | PASS — DB deleted and re-seeded: 3 / 3 / 1 |
| 9 | COBOL compile `cobc -x -free` SAVINT + LOANINT | PASS |
| 10 | COBOL run SAVINT 500000/6%/90d | PASS — interest 7,397.26, total 507,397.26 |
| 11 | COBOL run SAVINT 100000/6%/365d | PASS — interest 6,000.00 |
| 12 | COBOL run LOANINT 1000000/12%/12mo | PASS — payment 88,848.79, total interest 66,185.45, total to repay 1,066,185.45 |
| 13 | COBOL run LOANINT 120000/0%/12mo | PASS — payment 10,000.00, interest 0.00 |
| 14 | COBOL vs Python agreement (all 4 cases) | PASS — identical numbers |
| 15 | Live gunicorn smoke test (`gunicorn wsgi:app`, 1 worker, 2 threads, production env) | PASS — /healthz `{"status":"ok"}`, login 200, dashboard shows Aung Kyaw, search "mya" finds Mya Mya, loan page shows Repayment schedule, customer page shows Savings Accounts, deposit 50,000 into SV-0002 gives 300,000.00, 0 errors in the log |
| 16 | Production guard: `VB_ENV=production` + default secret key | PASS — app refuses to start with a clear error |
| 17 | Production guard: `VB_ENV=production` + default staff password `staff123` | PASS — app refuses to start with a clear error |
| 18 | `render.yaml` parses as YAML | PASS |
| 19 | Secret scan (passwords / tokens / real personal data) | PASS — only the documented demo login `staff` / `staff123` in `.env.example` (marked change-before-use) and test-only passwords in `tests/`; supervisor phone 09-978408227 is a business contact from the GIC HR email; no supervisor email anywhere (none is known) |

## Bugs found by this validation — and fixed

1. **Loan total interest was 0.03 off.** `loan_total_interest`
   used payment x months (66,185.48), but the month-by-month
   schedule sums to 66,185.45, because the final month is
   adjusted so the balance ends at 0.00. Fixed in Python
   (`interest.py` now sums the schedule) and in COBOL
   (`LOANINT.cbl` now walks the schedule loop). Both now print
   66,185.45. Tests `test_total_interest` and the service
   remaining-due expectation were updated to the schedule
   total, with the reason written in the code comments.
2. **Thread crash on gunicorn.** The first live smoke test
   crashed with `sqlite3.ProgrammingError: SQLite objects
   created in a thread can only be used in that same thread`,
   because the repository held one connection while gunicorn
   served requests on 2 threads. Fixed in `sqlite_repo.py`:
   `check_same_thread=False` plus one `threading.RLock`
   guarding every statement and commit. Re-ran the live
   smoke test: 0 errors.
3. **COBOL would not compile after the schedule change.**
   My new comment lines used `*` instead of `*>` (free
   format needs `*>`). The compile failed silently at first
   because the error output was hidden — the old binary ran
   and printed the old total. Fixed the comments, removed
   the old binary, recompiled from scratch, and re-ran all
   4 cases. Lesson recorded here: never hide compiler output.
4. **Production accepted the default staff password.**
   The secret-key guard existed, but `staff/staff123` would
   still have worked on Render if the password variable was
   left unset. Added the same guard for the staff password.

## NOT validated (honest gaps)

- **RPGLE does not compile here.** There is no IBM i access
  from this VM. The 4 RPGLE members were checked by eye
  against the DDL only. Liam must compile them on PUB400
  with `CRTSQLRPGI` into `THET1/QRPGLESRC` and run
  `CALL THET1/CUSTMAINT`.
- **IBM i DDL was not run.** `db/ibmi-ddl.sql` (including the
  new idempotent `WHERE NOT EXISTS` seed rows) was not
  executed on PUB400. Liam must run it in ACS Run SQL Scripts.
- **Render / PythonAnywhere were not deployed.** The config
  (`render.yaml`, `Procfile`, `wsgi.py`, `/healthz`) is
  prepared and the local gunicorn run works, but no Render or
  PythonAnywhere account was created for Liam — he must do
  the account steps in `docs/deploy.md` himself. The site
  is **not live** until then.
- **Multi-user concurrency is limited.** The SQLite lock
  makes each statement atomic, not a whole deposit/withdraw
  flow. Fine for one staff member at a time (the capstone
  demo); not a production bank. The IBM i path has the same
  per-statement behaviour. See `docs/architecture.md`.
