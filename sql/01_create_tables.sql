-- ============================================================================
-- 01_create_tables.sql
-- Personal Expense Tracker and Budget Dashboard (Oracle SQL 19c / 21c / 23ai)
-- Purpose: DDL script to create normalized (3NF) tables, primary keys,
--          foreign keys, check constraints, unique constraints, and indexes.
-- ============================================================================

-- Optional cleanup (uncomment when re-running from scratch)
-- DROP VIEW  vw_powerbi_transactions;
-- DROP VIEW  vw_budget_vs_actual;
-- DROP VIEW  vw_category_expense_summary;
-- DROP VIEW  vw_monthly_financial_summary;
-- DROP TABLE MONTHLY_BUDGET PURGE;
-- DROP TABLE TRANSACTIONS   PURGE;
-- DROP TABLE CATEGORIES     PURGE;
-- DROP TABLE USERS          PURGE;

-- ----------------------------------------------------------------------------
-- 1. USERS Table
-- Stores registered users/students/individuals tracking their finances.
-- ----------------------------------------------------------------------------
CREATE TABLE USERS (
    user_id               VARCHAR2(10)   NOT NULL,
    full_name             VARCHAR2(100)  NOT NULL,
    email                 VARCHAR2(120)  NOT NULL,
    occupation            VARCHAR2(80),
    city                  VARCHAR2(60),
    monthly_income_target NUMBER(12, 2)  DEFAULT 0 NOT NULL,
    currency_code         CHAR(3)        DEFAULT 'INR' NOT NULL,
    created_date          DATE           DEFAULT SYSDATE NOT NULL,

    CONSTRAINT pk_users PRIMARY KEY (user_id),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT ck_users_income_target CHECK (monthly_income_target >= 0),
    CONSTRAINT ck_users_currency CHECK (currency_code IN ('INR', 'USD', 'EUR', 'GBP'))
);

-- ----------------------------------------------------------------------------
-- 2. CATEGORIES Table
-- Master lookup of standardized income and expense categories.
-- ----------------------------------------------------------------------------
CREATE TABLE CATEGORIES (
    category_id      VARCHAR2(10)   NOT NULL,
    category_name    VARCHAR2(50)   NOT NULL,
    transaction_type VARCHAR2(10)   NOT NULL,
    description      VARCHAR2(200),
    is_essential     CHAR(1)        DEFAULT 'Y' NOT NULL,

    CONSTRAINT pk_categories PRIMARY KEY (category_id),
    CONSTRAINT uq_categories_name UNIQUE (category_name),
    CONSTRAINT ck_categories_type CHECK (transaction_type IN ('Income', 'Expense')),
    CONSTRAINT ck_categories_essential CHECK (is_essential IN ('Y', 'N'))
);

-- ----------------------------------------------------------------------------
-- 3. TRANSACTIONS Table
-- Daily ledger of verified income and expense transactions.
-- ----------------------------------------------------------------------------
CREATE TABLE TRANSACTIONS (
    transaction_id   VARCHAR2(12)   NOT NULL,
    user_id          VARCHAR2(10)   NOT NULL,
    category_id      VARCHAR2(10)   NOT NULL,
    transaction_date DATE           NOT NULL,
    description      VARCHAR2(200)  NOT NULL,
    transaction_type VARCHAR2(10)   NOT NULL,
    amount           NUMBER(12, 2)  NOT NULL,
    payment_method   VARCHAR2(25)   NOT NULL,
    created_at       TIMESTAMP      DEFAULT CURRENT_TIMESTAMP NOT NULL,

    CONSTRAINT pk_transactions PRIMARY KEY (transaction_id),
    CONSTRAINT fk_txn_user FOREIGN KEY (user_id)
        REFERENCES USERS (user_id),
    CONSTRAINT fk_txn_category FOREIGN KEY (category_id)
        REFERENCES CATEGORIES (category_id),
    CONSTRAINT ck_txn_type CHECK (transaction_type IN ('Income', 'Expense')),
    CONSTRAINT ck_txn_amount_pos CHECK (amount > 0 AND amount <= 500000),
    CONSTRAINT ck_txn_payment CHECK (
        payment_method IN ('UPI', 'Credit Card', 'Debit Card', 'Net Banking', 'Cash')
    )
);

-- ----------------------------------------------------------------------------
-- 4. MONTHLY_BUDGET Table
-- Category-level monthly spending limits per user.
-- ----------------------------------------------------------------------------
CREATE TABLE MONTHLY_BUDGET (
    budget_id     VARCHAR2(12)   NOT NULL,
    user_id       VARCHAR2(10)   NOT NULL,
    category_id   VARCHAR2(10)   NOT NULL,
    budget_year   NUMBER(4)      NOT NULL,
    budget_month  NUMBER(2)      NOT NULL,
    year_month    CHAR(7)        NOT NULL,
    budget_amount NUMBER(12, 2)  NOT NULL,
    notes         VARCHAR2(200),

    CONSTRAINT pk_monthly_budget PRIMARY KEY (budget_id),
    CONSTRAINT fk_budget_user FOREIGN KEY (user_id)
        REFERENCES USERS (user_id),
    CONSTRAINT fk_budget_category FOREIGN KEY (category_id)
        REFERENCES CATEGORIES (category_id),
    CONSTRAINT uq_budget_user_cat_month UNIQUE (user_id, category_id, budget_year, budget_month),
    CONSTRAINT ck_budget_year CHECK (budget_year BETWEEN 2000 AND 2100),
    CONSTRAINT ck_budget_month CHECK (budget_month BETWEEN 1 AND 12),
    CONSTRAINT ck_budget_amount_pos CHECK (budget_amount > 0)
);

-- ----------------------------------------------------------------------------
-- Performance Indexes (Speeds up aggregations, joins, and Power BI imports)
-- ----------------------------------------------------------------------------
CREATE INDEX idx_txn_date          ON TRANSACTIONS (transaction_date);
CREATE INDEX idx_txn_user_type     ON TRANSACTIONS (user_id, transaction_type);
CREATE INDEX idx_txn_category      ON TRANSACTIONS (category_id);
CREATE INDEX idx_budget_year_month ON MONTHLY_BUDGET (year_month);
CREATE INDEX idx_budget_user_cat   ON MONTHLY_BUDGET (user_id, category_id);

-- ----------------------------------------------------------------------------
-- Data Integrity Trigger: Enforce transaction_type matches CATEGORIES table
-- ----------------------------------------------------------------------------
CREATE OR REPLACE TRIGGER trg_txn_validate_cat_type
BEFORE INSERT OR UPDATE ON TRANSACTIONS
FOR EACH ROW
DECLARE
    v_cat_type CATEGORIES.transaction_type%TYPE;
BEGIN
    SELECT transaction_type
      INTO v_cat_type
      FROM CATEGORIES
     WHERE category_id = :NEW.category_id;

    IF v_cat_type <> :NEW.transaction_type THEN
        RAISE_APPLICATION_ERROR(
            -20001,
            'Transaction type (' || :NEW.transaction_type ||
            ') does not match category type (' || v_cat_type || ').'
        );
    END IF;
END;
/

-- Documentation Comments
COMMENT ON TABLE USERS          IS 'Master table storing user profiles and income targets.';
COMMENT ON TABLE CATEGORIES     IS 'Standardized Income and Expense categories with essential flag.';
COMMENT ON TABLE TRANSACTIONS   IS 'Verified daily income and expense transactions (INR).';
COMMENT ON TABLE MONTHLY_BUDGET IS 'Monthly budget allocations per user and expense category.';
