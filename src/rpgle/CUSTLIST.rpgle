**FREE
// CUSTLIST.rpgle - Customer list report, Village Bank.
// BE Hons CSE capstone (CSE 5000). RPGLE free-format, embedded SQL.
// Library THET1, source file QRPGLESRC, source type RPGLE.
// Compile: CRTSQLRPGI OBJ(THET1/CUSTLIST) SRCFILE(THET1/QRPGLESRC)
// Run:     CALL THET1/CUSTLIST
// Reads every customer and their savings balance from THET1 and
// lists them, one per screen line. This is the screen version of
// the printed report: to send it to a real printer, replace the
// DSPLY lines with a printer file (*PRTF) - see README in this
// folder. The data read here is identical either way.
ctl-opt dftactgrp(*no) actgrp(*new) option(*srcstmt : *nodebugio);

exec sql set option commit = *none, naming = *sql;

dcl-s CustId packed(9 : 0) inz(0);
dcl-s CustName char(100) inz(' ');
dcl-s Village char(100) inz(' ');
dcl-s AcctNo char(10) inz(' ');
dcl-s Balance packed(13 : 2) inz(0);
dcl-s Count packed(5 : 0) inz(0);

dsply '--- Village Bank: Customer List ---';

exec sql
  declare C1 cursor for
    select C.CUSTOMER_ID, C.NAME, C.VILLAGE,
           coalesce(S.ACCOUNT_NO, ' '), coalesce(S.BALANCE, 0)
      from THET1.CUSTOMER C
      left join THET1.SAVACCT S
        on S.CUSTOMER_ID = C.CUSTOMER_ID
     order by C.CUSTOMER_ID;

exec sql open C1;

dow sqlcode = 0;
  exec sql fetch C1 into :CustId, :CustName, :Village,
                          :AcctNo, :Balance;
  if sqlcode = 0;
    Count += 1;
    dsply CustId;
    dsply CustName;
    dsply Village;
    dsply AcctNo;
    dsply Balance;
  endif;
enddo;

exec sql close C1;

if Count = 0;
  dsply 'No customers found.';
else;
  dsply 'End of list.';
endif;

*inlr = *on;
return;
