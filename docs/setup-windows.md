# Setup on Windows — step by step

All tools are free. No payment, no card. Laptop + internet only.

## 1. Python + Flask (web layer)

1. Install Python 3.12 from python.org. Tick **Add python.exe to PATH**.
2. In VS Code, open this project folder.
3. Open a terminal in VS Code (`Terminal > New Terminal`) and run:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env
   python run.py
   ```
4. Open http://127.0.0.1:5000 — demo login `staff` / `staff123`.
   Change the login in `.env` before any real use.
5. Local data is created automatically in `instance/village-bank.db`
   from `db/schema.sql` on first run. To create it on purpose
   (and check it), run `python scripts/seed.py` — safe to run
   twice, it never duplicates the sample data; add `--fresh`
   to delete the local DB and start fresh.

## 2. COBOL in VS Code (exact-money layer)

1. Install GnuCOBOL for Windows (free, from the GnuCOBOL project /
   the installer your teacher uses) and the COBOL extension in VS Code.
2. In VS Code, set the file association: `.cbl` and `.cpy` are COBOL.
3. Compile a program from a terminal:
   ```
   cobc -x -free -o SAVINT.exe src/cobol/SAVINT.cbl
   SAVINT.exe
   ```
   (On the teacher's OpenCobolIDE the same file compiles with the Run
   button; the source is free-format, so set the editor to Free format
   first — fixed-format column 7 will give an `Invalid indicator` error.)
4. `MONEY.cpy` is a copybook: it must sit in the same folder as the
   `.cbl` file that copies it, or on the `COBCPY` path.
5. IBM i COBOL differs in a few places (file handling, `ORGANIZATION
   IS INDEXED`); those differences are marked in comments in each
   program. The maths (the `COMPUTE` statements) is identical.

## 3. RPGLE on PUB400 via VS Code (IBM i layer)

This is the modern way. The teacher's way (ACS 5250 + SEU) still
works — see step 4 if this fails.

1. In VS Code, install the **Code for IBM i** extension (free).
   (Installing the **IBM i Development Pack** installs it for you.)
2. Click the IBM i icon on the left, click **Connect to an IBM i**,
   and type:
   - Name: `PUB400`
   - Host: `pub400.com`
   - Port: `2222` (not 22 — PUB400 uses 2222 for SSH)
   - Username: `THET`
   - Password: your PUB400 password (type it here only, never in a file)
3. In the Library List, add `THET1` and set it as the current library.
4. In the Object Browser, open `THET1 / QRPGLESRC`, open a member
   (`CUSTMAINT`, `SAVMAINT`, `LOANMAINT`, `CUSTLIST`), edit and save.
   Use the extension's Compile action — for these programs it
   must run `CRTSQLRPGI`, not `CRTBNDRPG`, because they use
   embedded SQL (see `src/rpgle/README.md`).
5. Run a program from a 5250 session or the extension terminal:
   ```
   CALL THET1/CUSTMAINT
   ```

## 4. RPG the teacher's way (fallback — ACS 5250 + SEU)

If SSH / Code for IBM i does not connect, use this. It is what the
class uses, and it works.

1. Open IBM i ACS, System `PUB400.COM`, open a 5250 Display Session.
2. Sign on as `THET` with your PUB400 password.
3. At the Main Menu, type `STRPDM`, Enter. Type `3`, Enter
   (Work with members).
4. File `QRPGLESRC`, Library `THET1`, Member `CUSTMAINT`,
   Source type `RPGLE`. Option `2` to edit, `14` to compile.
5. A compile with `00 highest severity` means success; the program
   is placed in library `THET1`.
6. To see compile errors: `WRKSPLF`, option `5` on the newest
   spooled file, Page Down to Message Summary.
7. Run it: `CALL THET1/CUSTMAINT`.

Your library is `THET1`, not `THET`. If a command says the file is
not found, first run `CHGCURLIB THET1`.

## 5. IBM i database files (live)

1. In ACS, open **Run SQL Scripts**, connect to `PUB400.COM`.
2. Open `db/ibmi-ddl.sql` and run it. It creates the files in
   library `THET1`: `CUSTOMER`, `SAVACCT`, `LOAN`, `TRANSACT`.
   (IBM i file names are at most 10 characters, so the SQL file
   uses the short names; the Flask ODBC repository maps them.)
3. Check with: `SELECT * FROM THET1.CUSTOMER;`

## 6. Flask talking to IBM i (ODBC)

1. Install IBM i Access Client Solutions (ACS) — it includes the
   free ODBC driver. In Windows, open **ODBC Data Sources (64-bit)**,
   add a System DSN named `PUB400`, driver **IBM i Access ODBC
   Driver**, System `PUB400.COM`.
2. In `.env` set:
   ```
   VB_DB=ibmi
   VB_ODBC_DSN=PUB400
   VB_ODBC_UID=THET
   VB_ODBC_PASSWORD=your-pub400-password
   ```
   `.env` is git-ignored — never commit it, never share it.
3. Install the driver package for Python:
   ```
   pip install pyodbc
   ```
   (It is in `requirements.txt` as an optional line — see the file.)
4. Run `python run.py`. The web now reads the same IBM i files the
   RPG programs use. Set `VB_DB=sqlite` to go back to local data.

## 7. Tests

```
.venv\Scripts\activate
python -m unittest discover -s tests -v
```

The interest tests are pure Python and need no database and no
Flask. The service tests use a temporary SQLite database.
