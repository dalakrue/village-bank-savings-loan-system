**FREE
// SAVMAINT.rpgle - Savings account maintenance, Village Bank.
// BE Hons CSE capstone (CSE 5000). RPGLE free-format, embedded SQL.
// Library THET1, source file QRPGLESRC, source type RPGLE.
// Compile: CRTSQLRPGI OBJ(THET1/SAVMAINT) SRCFILE(THET1/QRPGLESRC)
// Run:     CALL THET1/SAVMAINT
// Files: THET1/SAVACCT (balance) and THET1/TRANSACT (audit trail).
// Every deposit / withdrawal writes a TRANSACTION row with the
// balance after the change, so the balance can be checked by hand.
// Money is PACKED(13 : 2) here - the RPG equivalent of
// DECIMAL(13,2) / COBOL PIC 9(7)V99. Never float for money.
ctl-opt dftactgrp(*no) actgrp(*new) option(*srcstmt : *nodebugio);

exec sql set option commit = *none, naming = *sql;

dcl-s Choice char(1) inz(' ');
dcl-s AcctNo char(10) inz(' ');
dcl-s Balance packed(13 : 2) inz(0);
dcl-s Amount packed(13 : 2) inz(0);
dcl-s TxnType char(15) inz(' ');
dcl-s Found ind inz(*off);
dcl-s Done ind inz(*off);

dow not Done;
  dsply '--- Village Bank: Savings Account ---';
  dsply '1=Deposit  2=Withdraw  3=Show balance  4=End';
  dsply Choice;

  select;
    when Choice = '1';
      exsr Deposit;
    when Choice = '2';
      exsr Withdraw;
    when Choice = '3';
      exsr ShowBalance;
    when Choice = '4';
      Done = *on;
    other;
      dsply 'Unknown choice. Type 1, 2, 3 or 4.';
  endsl;
enddo;

*inlr = *on;
return;

begsr LoadAccount;
  dsply 'Account number (example SV-0001): ';
  dsply AcctNo;
  exec sql
    select BALANCE into :Balance
      from THET1.SAVACCT
     where ACCOUNT_NO = :AcctNo;
  if sqlcode = 0;
    Found = *on;
  elseif sqlcode = 100;
    Found = *off;
    dsply 'Account not found.';
  else;
    Found = *off;
    dsply 'Read failed.';
  endif;
endsr;

begsr WriteTxn;
  // Caller sets TxnType and Amount; Balance holds the new balance.
  // TXN_ID and TXN_AT are given by the table, LOAN_ID stays NULL.
  exec sql
    insert into THET1.TRANSACT
      (ACCOUNT_NO, TXN_TYPE, AMOUNT, BALANCE_AFTER)
    values (:AcctNo, :TxnType, :Amount, :Balance);
  if sqlcode <> 0;
    dsply 'Audit row failed to save.';
  endif;
endsr;

begsr Deposit;
  exsr LoadAccount;
  if Found;
    dsply 'Deposit amount: ';
    dsply Amount;
    if Amount > 0;
      Balance += Amount;
      exec sql
        update THET1.SAVACCT set BALANCE = :Balance
         where ACCOUNT_NO = :AcctNo;
      TxnType = 'DEPOSIT';
      exsr WriteTxn;
      dsply 'Deposit saved.';
    else;
      dsply 'Amount must be more than 0.';
    endif;
  endif;
endsr;

begsr Withdraw;
  exsr LoadAccount;
  if Found;
    dsply 'Withdraw amount: ';
    dsply Amount;
    if Amount <= 0;
      dsply 'Amount must be more than 0.';
    elseif Amount > Balance;
      dsply 'Not enough balance.';
    else;
      Balance -= Amount;
      exec sql
        update THET1.SAVACCT set BALANCE = :Balance
         where ACCOUNT_NO = :AcctNo;
      TxnType = 'WITHDRAW';
      exsr WriteTxn;
      dsply 'Withdrawal saved.';
    endif;
  endif;
endsr;

begsr ShowBalance;
  exsr LoadAccount;
  if Found;
    dsply Balance;
  endif;
endsr;
