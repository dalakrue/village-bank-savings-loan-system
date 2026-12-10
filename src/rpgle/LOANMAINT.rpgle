**FREE
// LOANMAINT.rpgle - Loan maintenance, Village Bank.
// BE Hons CSE capstone (CSE 5000). RPGLE free-format, embedded SQL.
// Library THET1, source file QRPGLESRC, source type RPGLE.
// Compile: CRTSQLRPGI OBJ(THET1/LOANMAINT) SRCFILE(THET1/QRPGLESRC)
// Run:     CALL THET1/LOANMAINT
// Files: THET1/LOAN, THET1/SAVACCT and THET1/TRANSACT (audit trail).
// The monthly payment is calculated by the COBOL program LOANINT
// (same formula as app/services/interest.py). This program records
// the loan and its repayments; it does not re-calculate interest.
ctl-opt dftactgrp(*no) actgrp(*new) option(*srcstmt : *nodebugio);

exec sql set option commit = *none, naming = *sql;

dcl-s Choice char(1) inz(' ');
dcl-s LoanId packed(9 : 0) inz(0);
dcl-s CustId packed(9 : 0) inz(0);
dcl-s AcctNo char(10) inz(' ');
dcl-s Principal packed(13 : 2) inz(0);
dcl-s Rate packed(5 : 2) inz(0);
dcl-s Months packed(3 : 0) inz(0);
dcl-s Payment packed(13 : 2) inz(0);
dcl-s Amount packed(13 : 2) inz(0);
dcl-s Balance packed(13 : 2) inz(0);
dcl-s Status char(10) inz(' ');
dcl-s Done ind inz(*off);

dow not Done;
  dsply '--- Village Bank: Loans ---';
  dsply '1=New loan  2=Record repayment  3=Show loan  4=End';
  dsply Choice;

  select;
    when Choice = '1';
      exsr NewLoan;
    when Choice = '2';
      exsr Repay;
    when Choice = '3';
      exsr ShowLoan;
    when Choice = '4';
      Done = *on;
    other;
      dsply 'Unknown choice. Type 1, 2, 3 or 4.';
  endsl;
enddo;

*inlr = *on;
return;

begsr NewLoan;
  dsply 'Customer ID: ';
  dsply CustId;
  dsply 'Account number (example SV-0001): ';
  dsply AcctNo;
  dsply 'Principal (MMK): ';
  dsply Principal;
  dsply 'Annual rate % (example 12): ';
  dsply Rate;
  dsply 'Months: ';
  dsply Months;
  dsply 'Monthly payment (from COBOL LOANINT): ';
  dsply Payment;
  // LOAN_ID, START_DATE and STATUS are given by the table
  // (identity column and defaults), so they are not in the list.
  exec sql
    insert into THET1.LOAN
      (CUSTOMER_ID, ACCOUNT_NO, PRINCIPAL, RATE_PERCENT,
       MONTHS, MONTHLY_PAYMENT)
    values (:CustId, :AcctNo, :Principal, :Rate, :Months, :Payment);
  if sqlcode = 0;
    dsply 'Loan saved.';
  else;
    dsply 'Save failed. Check the customer and account exist.';
  endif;
endsr;

begsr Repay;
  dsply 'Loan ID: ';
  dsply LoanId;
  exec sql
    select ACCOUNT_NO into :AcctNo
      from THET1.LOAN
     where LOAN_ID = :LoanId;
  if sqlcode = 100;
    dsply 'Loan not found.';
  elseif sqlcode <> 0;
    dsply 'Read failed.';
  else;
    dsply 'Repayment amount: ';
    dsply Amount;
    if Amount <= 0;
      dsply 'Amount must be more than 0.';
    else;
      exec sql
        select BALANCE into :Balance
          from THET1.SAVACCT
         where ACCOUNT_NO = :AcctNo;
      // The repayment is recorded in the audit trail. The loan
      // balance itself is tracked in the web app; when the total
      // repaid reaches principal + interest, set STATUS = 'PAID'
      // there, or with: UPDATE THET1.LOAN SET STATUS='PAID'
      // WHERE LOAN_ID = :LoanId
      exec sql
        insert into THET1.TRANSACT
          (ACCOUNT_NO, LOAN_ID, TXN_TYPE, AMOUNT, BALANCE_AFTER)
        values (:AcctNo, :LoanId, 'LOAN_REPAY', :Amount, :Balance);
      if sqlcode = 0;
        dsply 'Repayment recorded.';
      else;
        dsply 'Repayment failed to save.';
      endif;
    endif;
  endif;
endsr;

begsr ShowLoan;
  dsply 'Loan ID: ';
  dsply LoanId;
  exec sql
    select PRINCIPAL, MONTHLY_PAYMENT, STATUS
      into :Principal, :Payment, :Status
      from THET1.LOAN
     where LOAN_ID = :LoanId;
  if sqlcode = 0;
    dsply Principal;
    dsply Payment;
    dsply Status;
  elseif sqlcode = 100;
    dsply 'Loan not found.';
  else;
    dsply 'Read failed.';
  endif;
endsr;
