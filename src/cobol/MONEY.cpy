*> MONEY.cpy - shared money fields for the Village Bank system.
*> Copy with: COPY MONEY.  (Keep this file in the same folder
*> as the .cbl file, or on the COBCPY path.)
*> Money is ALWAYS PIC 9(7)V99 (exact, 2 decimal places).
*> Never use COMP-1 / float for money.
       01  WS-MONEY-FIELDS.
           05  WS-PRINCIPAL       PIC 9(7)V99 VALUE 0.
           05  WS-RATE            PIC 9(2)V99  VALUE 0.
           05  WS-INTEREST        PIC 9(7)V99  VALUE 0.
           05  WS-TOTAL           PIC 9(7)V99  VALUE 0.
           05  WS-PAYMENT         PIC 9(7)V99  VALUE 0.
*> Edited field for display: 500000.75 shows as "  500,000.75".
       01  WS-MONEY-EDITED      PIC ZZ,ZZZ,ZZ9.99.
