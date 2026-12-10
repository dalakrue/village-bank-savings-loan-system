-- Myanmar Village Bank Savings & Loan System
-- SQLite schema (local / dev). Run: sqlite3 village-bank.db < db/schema.sql
-- The IBM i version is db/ibmi-ddl.sql (same tables, DB2 syntax).
-- Money is DECIMAL(13,2) everywhere. Never use REAL/float for money.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS CUSTOMER (
    customer_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    village       TEXT    NOT NULL,
    phone         TEXT,
    id_card       TEXT    UNIQUE,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS SAVINGS_ACCOUNT (
    account_no    TEXT    PRIMARY KEY,
    customer_id   INTEGER NOT NULL REFERENCES CUSTOMER(customer_id),
    balance       DECIMAL(13,2) NOT NULL DEFAULT 0.00 CHECK (balance >= 0),
    rate_percent  DECIMAL(5,2)  NOT NULL DEFAULT 6.00,
    opened_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    status        TEXT    NOT NULL DEFAULT 'ACTIVE'
                    CHECK (status IN ('ACTIVE', 'CLOSED'))
);

CREATE TABLE IF NOT EXISTS LOAN (
    loan_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id     INTEGER NOT NULL REFERENCES CUSTOMER(customer_id),
    account_no      TEXT    NOT NULL REFERENCES SAVINGS_ACCOUNT(account_no),
    principal       DECIMAL(13,2) NOT NULL CHECK (principal > 0),
    rate_percent    DECIMAL(5,2)  NOT NULL DEFAULT 12.00,
    months          INTEGER NOT NULL CHECK (months > 0),
    monthly_payment DECIMAL(13,2) NOT NULL CHECK (monthly_payment > 0),
    start_date      TEXT    NOT NULL DEFAULT (date('now')),
    status          TEXT    NOT NULL DEFAULT 'ACTIVE'
                    CHECK (status IN ('ACTIVE', 'PAID', 'DEFAULTED'))
);

CREATE TABLE IF NOT EXISTS "TRANSACTION" (
    txn_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    account_no    TEXT    NOT NULL REFERENCES SAVINGS_ACCOUNT(account_no),
    loan_id       INTEGER REFERENCES LOAN(loan_id),
    txn_type      TEXT    NOT NULL
                  CHECK (txn_type IN ('DEPOSIT','WITHDRAW','INTEREST',
                                      'LOAN_DISBURSE','LOAN_REPAY')),
    amount        DECIMAL(13,2) NOT NULL CHECK (amount > 0),
    balance_after DECIMAL(13,2) NOT NULL,
    txn_at        TEXT    NOT NULL DEFAULT (datetime('now')),
    note          TEXT
);

CREATE INDEX IF NOT EXISTS idx_savings_customer
    ON SAVINGS_ACCOUNT(customer_id);
CREATE INDEX IF NOT EXISTS idx_loan_customer
    ON LOAN(customer_id);
CREATE INDEX IF NOT EXISTS idx_txn_account
    ON "TRANSACTION"(account_no, txn_at);

-- Seed data: invented SAMPLE data only. No real personal data.
INSERT OR IGNORE INTO CUSTOMER (customer_id, name, village, phone, id_card)
VALUES
    (1, 'Aung Kyaw',  'Shwe Village',  '09-111111111', 'SAMPLE-001'),
    (2, 'Mya Mya',    'Shwe Village',  '09-222222222', 'SAMPLE-002'),
    (3, 'Ko Ko',      'Nyaung Village','09-333333333', 'SAMPLE-003');

INSERT OR IGNORE INTO SAVINGS_ACCOUNT (account_no, customer_id, balance, rate_percent)
VALUES
    ('SV-0001', 1, 1500000.00, 6.00),
    ('SV-0002', 2, 250000.00, 6.00),
    ('SV-0003', 3, 100000.00, 6.00);

INSERT OR IGNORE INTO LOAN
    (loan_id, customer_id, account_no, principal, rate_percent, months, monthly_payment)
VALUES
    (1, 1, 'SV-0001', 1000000.00, 12.00, 12, 88848.79);

INSERT OR IGNORE INTO "TRANSACTION"
    (txn_id, account_no, loan_id, txn_type, amount, balance_after, note)
VALUES
    (1, 'SV-0001', NULL, 'DEPOSIT',      500000.00,  500000.00, 'Sample opening deposit'),
    (2, 'SV-0001', 1,    'LOAN_DISBURSE', 1000000.00, 1500000.00, 'Sample loan disbursed');
