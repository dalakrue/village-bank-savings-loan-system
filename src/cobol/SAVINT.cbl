*> SAVINT.cbl - Savings interest, Myanmar Village Bank.
*> BE Hons CSE capstone (CSE 5000). GnuCOBOL, FREE format.
*> Compile: cobc -x -free -o SAVINT.exe SAVINT.cbl
*> Run and type 3 lines: principal, annual rate %, days.
*> Example: 500000 / 6 / 90  -> interest 7397.26 MMK.
*> Formula (same as app/services/interest.py):
*> interest = principal * rate * days / 36500
*> IBM i note: on IBM i COBOL the maths is identical; only the
*> file handling differs (see the comment at the end of the file).
       >>SOURCE FORMAT FREE
       IDENTIFICATION DIVISION.
       PROGRAM-ID. SAVINT.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       COPY MONEY.
       01  WS-DAYS            PIC 9(4)     VALUE 0.
       PROCEDURE DIVISION.
       MAIN-PARA.
           DISPLAY "Savings interest - enter principal (MMK): "
               WITH NO ADVANCING
           ACCEPT WS-PRINCIPAL
           DISPLAY "Annual rate % (example 6): "
               WITH NO ADVANCING
           ACCEPT WS-RATE
           DISPLAY "Days: " WITH NO ADVANCING
           ACCEPT WS-DAYS
           COMPUTE WS-INTEREST ROUNDED =
               WS-PRINCIPAL * WS-RATE * WS-DAYS / 36500
           COMPUTE WS-TOTAL = WS-PRINCIPAL + WS-INTEREST
           MOVE WS-INTEREST TO WS-MONEY-EDITED
           DISPLAY "Interest: " WS-MONEY-EDITED " MMK"
           MOVE WS-TOTAL TO WS-MONEY-EDITED
           DISPLAY "Total:    " WS-MONEY-EDITED " MMK"
           STOP RUN.
       END PROGRAM SAVINT.
*> IBM i note: to run this on IBM i, replace the ACCEPT/DISPLAY
*> test input with a READ of the THET1/SAVACCT file and a WRITE
*> of a TRANSACTION row (type INTEREST). The COMPUTE line above
*> does not change.
