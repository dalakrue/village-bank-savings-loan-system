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

---

# Validation — Phase 3 (December 10, 2026)

Honest results only. Every number below was actually run in
this VM. The UI was checked by rendering every page and by
the live gunicorn smoke test — no screenshots were taken.

## Environment

- Python 3.12.3, Flask 3.1.0, gunicorn 22.0.0 (fresh `.venv`
  from `requirements.txt`; the VM had been restarted since
  Phase 2 and Flask was not installed in the system Python)
- SQLite (Python built-in), no IBM i access from this VM

## Results

| # | Check | Result |
|---|---|---|
| 1 | `python -m py_compile` on all new/changed Python files | PASS |
| 2 | `python -m unittest discover -s tests` — 38 tests | PASS — 38/38 (was 23/23 in Phase 2; +15 new: 8 UI, 7 reports/format) |
| 3 | New tests: money format, loan due date, dashboard totals, monthly summary, overdue detection, statement (interest preview 7,397.26) | PASS |
| 4 | New tests: every staff page renders 200 logged in, redirects to login logged out; CSS/JS files served 200 | PASS |
| 5 | New tests: customer list village filter + edit (blank name rejected); close account blocked with balance, works at 0.00; transactions type filter; loans list OVERDUE badge | PASS |
| 6 | Old tests updated for the Phase 3 UI only: money now "100,000.00 Ks" (was "100000.00"), heading "Repayment Schedule" (was "Repayment schedule") — no rule or formula changed | PASS |
| 7 | Live gunicorn smoke test (`gunicorn wsgi:app`, 1 worker, 2 threads, production env, temp SQLite) | PASS — /healthz `{"status":"ok"}`, login 200, dashboard shows total 1,850,000.00 Ks, every page 200 (customers, loans, transactions, reports, account, statement, edit, change-password), search "mya" finds Mya Mya, deposit 50,000 into SV-0002 gives 300,000.00 Ks, over-withdraw blocked, 0 errors in the log |
| 8 | Secret scan (passwords / tokens / real personal data) | PASS — only the documented demo login `staff` / `staff123` in `.env.example` (marked change-before-use) and test-only passwords in `tests/`; supervisor phone 09-978408227 is a business contact from the GIC HR email; no supervisor email anywhere (none is known) |
| 9 | IBM i repository new methods (`update_customer`, `list_all_transactions`) | NOT run — no IBM i access from this VM; SQL was written to match the existing ibmi methods and the THET1 DDL, and must be checked on PUB400 |

## Bugs found by this validation — and fixed

1. **Old test expected the old money format.** The Phase 3
   templates show "100,000.00 Ks", but `test_web.py` still
   expected "100000.00". Updated the three money assertions
   (and the "Repayment Schedule" heading) in `test_web.py`
   to the new UI. No formula or rule changed.
2. **Transactions filter test checked the whole page.**
   The WITHDRAW filter shows an empty table, but the filter
   dropdown itself contains the word DEPOSIT, so
   `assertNotIn(b"DEPOSIT")` failed. Fixed the test to check
   the table ("No transactions yet", amount absent).

## NOT validated (honest gaps)

- **RPGLE does not compile here** (same as Phase 2). No IBM i
  access from this VM. Liam must compile the 4 RPGLE members
  on PUB400 with `CRTSQLRPGI` into `THET1/QRPGLESRC`.
- **IBM i DDL was not run** (same as Phase 2).
- **The new CSS/JS were not seen in a real browser** — pages
  were rendered and served by Flask/gunicorn and the HTML was
  checked, but no screenshot was taken in this VM. Liam must
  open the live Render site after it redeploys and look at the
  login page and dashboard.
- **Render redeploy is automatic but was not waited for.**
  The push triggers it (2–5 minutes); the site is updated
  only after Render shows "Deploy succeeded | Live".
- **Old `app/static/style.css` is unused now.** No template
  references it. It stays in the repo because the snapshot
  push cannot delete files; it is harmless and can be deleted
  from GitHub by hand later if wanted.

---

# Validation — Phase 4 (December 10, 2026)

Honest results only. Every number below was actually run in
this VM. Nothing was invented, and what could NOT be checked
is listed at the bottom.

## Environment

- Python 3.12.3, Flask 3.1.0, gunicorn 22.0.0 (existing `.venv`
  from `requirements.txt`)
- SQLite (Python built-in), no IBM i access from this VM
- COBOL unchanged in Phase 4 (the interest rule did not change)

## Results

| # | Check | Result |
|---|---|---|
| 1 | `python -m py_compile` on all new/changed Python files | PASS |
| 2 | `python -m unittest discover -s tests` — 58 tests | PASS — 58/58 (was 38/38 in Phase 3; +20 new in `tests/test_phase4.py`) |
| 3 | Audit log: deposit/withdraw/loan/repay write audit rows with actor, action, detail | PASS |
| 4 | Audit log: customer edit writes CUSTOMER_UPDATED with actor admin | PASS |
| 5 | Audit page: staff redirected with "Admin only", admin sees the log + action filter | PASS |
| 6 | Eligibility: PASS (500,000 savings, 1,000,000 loan, payment 88,848.79), REJECT below 10% savings, REVIEW with 1 active loan, REJECT with 2 active loans | PASS |
| 7 | Eligibility: REJECT blocks loan creation on the new-loan form (0 loans created) | PASS |
| 8 | Monthly interest posting: Dec 2026, 31 days, 500,000 at 6% = 2,547.95 Ks; second post returns already-posted, balance unchanged at 502,547.95 | PASS — idempotent |
| 9 | Interest page: staff blocked, admin posts, re-post refused with "nothing was posted again" | PASS |
| 10 | CSV exports: customers/loans/transactions return `text/csv` with headers + real rows | PASS |
| 11 | Passbook page renders with holder, balance, entries, Print button; linked from the account page | PASS |
| 12 | Dashboard: Days Overdue column, Top Savers, second chart (Loans by Status, canvas `loans-by-status-chart`), existing monthly chart kept | PASS |
| 13 | Dashboard: Recent Audit Activity card visible to admin only, hidden for staff | PASS |
| 14 | Language toggle: `/lang/my` shows Myanmar nav + stat cards (ဖောက်သည်များ, စုစုပေါင်းစုငွေ), `/lang/en` restores English | PASS |
| 15 | Roles: admin login shows "Admin" + Audit Log / Post Interest links; staff cannot open /audit, /interest, /change-password | PASS |
| 16 | Global search: finds "Mya Mya" by name and SV-0001 by account number; no match shows "No customers match" / "No accounts match" | PASS |
| 17 | Production guard: `VB_ENV=production` + default admin password `admin123` | PASS — app refuses to start with a clear error (verified live); real passwords start fine |
| 18 | Live gunicorn smoke test (`gunicorn wsgi:app`, 1 worker, 2 threads, production env, temp SQLite) — 33 checks | PASS — all 33: healthz, staff login, every staff page 200, all 3 CSV exports, staff blocked from admin pages, REJECT blocks a 6,000,000 loan, PASS creates a loan, deposit 50,000 into SV-0002, audit log shows the deposit, post interest 2026-12 then re-post refused, Myanmar toggle on/off, admin change-password page, 0 errors in the gunicorn log |
| 19 | Secret scan (passwords / tokens / real personal data) | PASS — only the documented demo logins `staff` / `staff123` and `admin` / `admin123` in `.env.example`, config defaults, the login-page note, README/docs and test-only passwords in `tests/`; supervisor phone 09-978408227 is a business contact from the GIC HR email; no supervisor email anywhere (none is known) |

## Intentional changes to older tests (not bugs)

1. **Change password is now admin-only.** `test_web.py`
   `test_change_password` now logs in as admin, changes the
   staff password, and then logs in as staff with the new
   password. The rule changed on purpose (Phase 4 roles).
2. **`/change-password` left the staff page list.**
   `test_ui.py` `test_every_staff_page_renders_when_logged_in`
   no longer includes `/change-password`, because staff are
   now redirected from it. Admin access to that page is
   covered by the Phase 4 tests.

## Bugs found by this validation — and fixed

1. **Smoke script expected the wrong balance.** The first
   smoke run failed 5 checks: 4 were script bugs (urllib
   follows redirects, so "blocked" pages returned 200;
   `jsonify` adds a newline to `/healthz`), and 1 was a
   wrong expectation (the audit detail said 800,000.00 Ks,
   not 300,000.00 Ks, because the loan disbursement of
   500,000 Ks happened before the 50,000 Ks deposit). The
   app was correct in all 5 cases; the script was fixed and
   re-run from a fresh database — all 33 checks passed.

## NOT validated (honest gaps)

- **IBM i repository new methods not run.** `add_audit`,
  `list_audit`, `get/save/list_interest_posting` and
  `search_accounts` in `ibmi_odbc_repo.py`, and the new
  `AUDITLOG` / `INTPOST` tables in `db/ibmi-ddl.sql`, were
  not executed on PUB400 — no IBM i access from this VM.
  The SQL was written to match the existing ibmi methods
  and the THET1 DDL. Liam must run the new DDL in ACS Run
  SQL Scripts before switching `VB_DB=ibmi`.
- **RPGLE does not compile here** (same as Phases 2–3).
  The 4 RPGLE members were not changed in Phase 4.
- **COBOL not re-run in Phase 4.** The interest rule did
  not change, so no COBOL change was made and the Phase 2
  COBOL/Python agreement (66,185.45) still stands; the
  COBOL programs were not re-compiled in this phase.
- **The new CSS/JS were not seen in a real browser** —
  pages were rendered and served by Flask/gunicorn and the
  HTML was checked, but no screenshot was taken in this VM.
  Liam must open the live Render site after it redeploys
  and look at the dashboard (second chart, top savers),
  the audit log and the Myanmar toggle.
- **Render redeploy is automatic but was not waited for.**
  The push triggers it (2–5 minutes); the site is updated
  only after Render shows "Deploy succeeded | Live".
- **Old `app/static/style.css` is unused** (same as Phase 3).
  No template references it. It stays in the repo because
  the snapshot push cannot delete files.
