*> LOANINT.cbl - Loan interest + monthly repayment, Village Bank.
*> BE Hons CSE capstone (CSE 5000). GnuCOBOL, FREE format.
*> Compile: cobc -x -free -o LOANINT.exe LOANINT.cbl
*> Run and type 3 lines: principal, annual rate %, months.
*> Example: 1000000 / 12 / 12 -> payment 88848.79 MMK/month.
*> Formula (same as app/services/interest.py), reducing balance:
*> monthly rate r = annual rate / 1200
*> payment = P * r * (1+r)^n / ((1+r)^n - 1)
*> if r = 0, payment = P / n
*> Total interest is the SUM of the month-by-month interest
*> (same as repayment_schedule() in Python): each month's
*> interest is rounded to 2 places, and the final month's
*> principal part is the exact remaining balance, so the loan
*> ends at 0.00. That total is 66,185.45 on the example above
*> (payment x months would give 66,185.48) - the schedule is
*> what the customer actually pays, so it is the honest total.
       >>SOURCE FORMAT FREE
       IDENTIFICATION DIVISION.
       PROGRAM-ID. LOANINT.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       COPY MONEY.
       01  WS-MONTHS          PIC 9(3)     VALUE 0.
       01  WS-MONTHLY-RATE    PIC 9V9(8)   VALUE 0.
       01  WS-FACTOR          PIC 9(3)V9(8) VALUE 0.
       01  WS-REMAINING       PIC 9(7)V99  VALUE 0.
       01  WS-MONTH-INT       PIC 9(7)V99  VALUE 0.
       01  WS-PRIN-PART       PIC 9(7)V99  VALUE 0.
       01  WS-THIS-PAY        PIC 9(7)V99  VALUE 0.
       01  WS-MONTH-COUNT     PIC 9(3)     VALUE 0.
       PROCEDURE DIVISION.
       MAIN-PARA.
           DISPLAY "Loan - enter principal (MMK): "
               WITH NO ADVANCING
           ACCEPT WS-PRINCIPAL
           DISPLAY "Annual rate % (example 12): "
               WITH NO ADVANCING
           ACCEPT WS-RATE
           DISPLAY "Months: " WITH NO ADVANCING
           ACCEPT WS-MONTHS
           COMPUTE WS-MONTHLY-RATE = WS-RATE / 1200
           IF WS-MONTHLY-RATE = 0
               COMPUTE WS-PAYMENT ROUNDED =
                   WS-PRINCIPAL / WS-MONTHS
           ELSE
               COMPUTE WS-FACTOR =
                   (1 + WS-MONTHLY-RATE) ** WS-MONTHS
               COMPUTE WS-PAYMENT ROUNDED =
                   WS-PRINCIPAL * WS-MONTHLY-RATE * WS-FACTOR
                   / (WS-FACTOR - 1)
           END-IF
*> Walk the schedule month by month, as Python does, and
*> add up the interest. The final month pays off the exact
*> remaining balance, so nothing is left over.
           MOVE WS-PRINCIPAL TO WS-REMAINING
           MOVE 0 TO WS-INTEREST
           PERFORM VARYING WS-MONTH-COUNT FROM 1 BY 1
               UNTIL WS-MONTH-COUNT > WS-MONTHS
               COMPUTE WS-MONTH-INT ROUNDED =
                   WS-REMAINING * WS-MONTHLY-RATE
               IF WS-MONTH-COUNT = WS-MONTHS
                   MOVE WS-REMAINING TO WS-PRIN-PART
                   COMPUTE WS-THIS-PAY =
                       WS-PRIN-PART + WS-MONTH-INT
               ELSE
                   COMPUTE WS-PRIN-PART ROUNDED =
                       WS-PAYMENT - WS-MONTH-INT
                   MOVE WS-PAYMENT TO WS-THIS-PAY
               END-IF
               ADD WS-MONTH-INT TO WS-INTEREST
               SUBTRACT WS-PRIN-PART FROM WS-REMAINING
           END-PERFORM
           COMPUTE WS-TOTAL = WS-PRINCIPAL + WS-INTEREST
           MOVE WS-PAYMENT TO WS-MONEY-EDITED
           DISPLAY "Monthly payment: " WS-MONEY-EDITED " MMK"
           MOVE WS-TOTAL TO WS-MONEY-EDITED
           DISPLAY "Total to repay:  " WS-MONEY-EDITED " MMK"
           MOVE WS-INTEREST TO WS-MONEY-EDITED
           DISPLAY "Total interest:  " WS-MONEY-EDITED " MMK"
           STOP RUN.
       END PROGRAM LOANINT.
*> IBM i note: to run this on IBM i, replace the ACCEPT/DISPLAY
*> test input with a READ of the THET1/LOAN file and store
*> WS-PAYMENT back into the loan record. The COMPUTE lines
*> above do not change.
