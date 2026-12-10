# RPGLE — IBM i layer

All programs are **RPGLE free-format with embedded SQL**.
Library `THET1`, source file `QRPGLESRC`, source type `RPGLE`.

| Member | Job | Files used |
|---|---|---|
| `CUSTMAINT` | Add / show a customer | `THET1/CUSTOMER` |
| `SAVMAINT` | Deposit / withdraw / show balance | `THET1/SAVACCT`, `THET1/TRANSACT` |
| `LOANMAINT` | New loan / record repayment / show loan | `THET1/LOAN`, `THET1/SAVACCT`, `THET1/TRANSACT` |
| `CUSTLIST` | Customer list report (screen version) | `THET1/CUSTOMER`, `THET1/SAVACCT` |

## Compile

SQL programs use **CRTSQLRPGI, not CRTBNDRPG**:

```
CRTSQLRPGI OBJ(THET1/CUSTMAINT) SRCFILE(THET1/QRPGLESRC)
CRTSQLRPGI OBJ(THET1/SAVMAINT) SRCFILE(THET1/QRPGLESRC)
CRTSQLRPGI OBJ(THET1/LOANMAINT) SRCFILE(THET1/QRPGLESRC)
CRTSQLRPGI OBJ(THET1/CUSTLIST) SRCFILE(THET1/QRPGLESRC)
```

Run with, for example: `CALL THET1/CUSTMAINT`

In VS Code, use the Code for IBM i extension's compile action and
choose the SQL compile, or run the commands above in a 5250 session.
In SEU / PDM, option `14` compiles with the default command — check
it runs `CRTSQLRPGI` for these members (change it with option `14`
prompt, `F4`, if it shows `CRTBNDRPG`).

## Why embedded SQL

The tables are created by SQL (`db/ibmi-ddl.sql`), with identity
columns, defaults and nullable foreign keys. Native RPG record I/O
(`WRITE` / `CHAIN`) sends every field, so it would send blanks
instead of the defaults and `0` instead of `NULL` for the loan
column — and the insert would fail. Embedded SQL `INSERT` lists
only the columns being set, so DB2 applies the defaults and the
`NULL`s correctly. `COMMIT = *NONE` is set because the tables are
not journaled on PUB400.

## Rules

- Money is `PACKED(13 : 2)` — the RPG equivalent of
  `DECIMAL(13,2)` / COBOL `PIC 9(7)V99`. Never float for money.
- `DSPLY` is used for input/output, as in the class examples
  (`PNAME`). It is simple and works in a 5250 session. A display
  file (`*DSPF`) can replace it later without changing the SQL.
- `CUSTLIST` is the screen version of the printed report. To print
  it, replace the `DSPLY` lines with a printer file (`*PRTF`);
  the SQL cursor that reads the data does not change.
- RPG III (`PNAME`, fixed columns, source file `QRPGSRC`) is a
  **learning example only** and is not part of this system.
- The monthly payment is calculated by COBOL `LOANINT` (same
  formula as `app/services/interest.py`) and typed into
  `LOANMAINT` — RPG does not re-calculate interest.
