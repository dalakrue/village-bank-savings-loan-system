# COBOL — exact-money layer

| Program | Job | Input (typed, one per line) | Output |
|---|---|---|---|
| `SAVINT.cbl` | Savings interest for a period | principal, annual rate %, days | interest + total |
| `LOANINT.cbl` | Loan monthly repayment + total interest | principal, annual rate %, months | monthly payment, total to repay, total interest |
| `MONEY.cpy` | Shared money fields (`PIC 9(7)V99`) | — | — |

## Compile and run (GnuCOBOL, free format)

```bat
cobc -x -free -o SAVINT.exe SAVINT.cbl
echo 500000^& echo 6^& echo 90 | SAVINT.exe
```

Expected: interest `7,397.26` MMK, total `507,397.26` MMK.

```bat
cobc -x -free -o LOANINT.exe LOANINT.cbl
echo 1000000^& echo 12^& echo 12 | LOANINT.exe
```

Expected: monthly payment `88,848.79` MMK.

In OpenCobolIDE, set the editor to **Free format** first (fixed
format gives `Invalid indicator` at column 7), then Run.

## Rules

- Money is `PIC 9(7)V99` only. Never `COMP-1` / float for money.
- The `COMPUTE` formulas are identical to `app/services/interest.py`.
  Change a formula in both places, and in `tests/test_interest.py`.
- On IBM i, the ACCEPT/DISPLAY test input is replaced by reading the
  `THET1` files — the maths does not change. See the comments at the
  end of each program.
