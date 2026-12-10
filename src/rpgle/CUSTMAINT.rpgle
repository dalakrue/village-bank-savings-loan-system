**FREE
// CUSTMAINT.rpgle - Customer maintenance, Village Bank.
// BE Hons CSE capstone (CSE 5000). RPGLE free-format, embedded SQL.
// Library THET1, source file QRPGLESRC, source type RPGLE.
// Compile: CRTSQLRPGI OBJ(THET1/CUSTMAINT) SRCFILE(THET1/QRPGLESRC)
//          (SQL programs use CRTSQLRPGI, not CRTBNDRPG.)
// Run:     CALL THET1/CUSTMAINT
// Uses the same THET1/CUSTOMER file as the Flask web (ODBC), so a
// customer added here appears on the web, and vice versa.
// DSPLY is used for input/output here, as in the class examples
// (PNAME). A display file can replace it later - see README.
ctl-opt dftactgrp(*no) actgrp(*new) option(*srcstmt : *nodebugio);

exec sql set option commit = *none, naming = *sql;

dcl-s Choice char(1) inz(' ');
dcl-s Done ind inz(*off);
dcl-s CustId packed(9 : 0) inz(0);
dcl-s CustName char(100) inz(' ');
dcl-s Village char(100) inz(' ');
dcl-s Phone char(20) inz(' ');
dcl-s IdCard char(30) inz(' ');

dow not Done;
  dsply '--- Village Bank: Customer Maintenance ---';
  dsply '1=Add customer  2=Show customer  3=End';
  dsply Choice;

  select;
    when Choice = '1';
      exsr AddCustomer;
    when Choice = '2';
      exsr ShowCustomer;
    when Choice = '3';
      Done = *on;
    other;
      dsply 'Unknown choice. Type 1, 2 or 3.';
  endsl;
enddo;

*inlr = *on;
return;

begsr AddCustomer;
  dsply 'Customer name: ';
  dsply CustName;
  dsply 'Village: ';
  dsply Village;
  dsply 'Phone: ';
  dsply Phone;
  dsply 'ID card: ';
  dsply IdCard;
  // CUSTOMER_ID and CREATED_AT are given by the table (identity
  // column and default), so they are not in the INSERT list.
  exec sql
    insert into THET1.CUSTOMER (NAME, VILLAGE, PHONE, ID_CARD)
    values (:CustName, :Village, :Phone, :IdCard);
  if sqlcode = 0;
    dsply 'Customer saved.';
  else;
    dsply 'Save failed. Check the ID card is not already used.';
  endif;
endsr;

begsr ShowCustomer;
  dsply 'Customer ID to show: ';
  dsply CustId;
  exec sql
    select NAME, VILLAGE, PHONE
      into :CustName, :Village, :Phone
      from THET1.CUSTOMER
     where CUSTOMER_ID = :CustId;
  if sqlcode = 0;
    dsply CustName;
    dsply Village;
    dsply Phone;
  elseif sqlcode = 100;
    dsply 'Customer not found.';
  else;
    dsply 'Read failed.';
  endif;
endsr;
