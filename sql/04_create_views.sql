-- ============================================================================
-- 04_create_views.sql
-- Personal Expense Tracker and Budget Dashboard (Oracle SQL)
-- Purpose: Reusable analytical SQL views designed for reporting & direct
--          Power BI Desktop ingestion (Get Data -> Oracle Database).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- View 1: vw_powerbi_transactions
-- Denormalized fact view joining TRANSACTIONS with USERS and CATEGORIES plus
-- derived calendar columns for easy Power BI hierarchies & slicers.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_powerbi_transactions AS
SELECT
    t.transaction_id,
    t.user_id,
    u.full_name,
    u.occupation,
    u.city,
    t.transaction_date,
    EXTRACT(YEAR  FROM t.transaction_date)          AS year,
    'Q' || TO_CHAR(t.transaction_date, 'Q')         AS quarter,
    EXTRACT(MONTH FROM t.transaction_date)          AS month_num,
    TO_CHAR(t.transaction_date, 'Mon')              AS month_name,
    TO_CHAR(t.transaction_date, 'YYYY-MM')          AS year_month,
    t.description,
    t.category_id,
    c.category_name,
    c.is_essential,
    CASE WHEN c.is_essential = 'Y' THEN 'Essential' ELSE 'Discretionary' END AS spend_classification,
    t.transaction_type,
    t.amount,
    CASE WHEN t.transaction_type = 'Income' THEN t.amount ELSE -t.amount END AS signed_amount,
    t.payment_method
FROM TRANSACTIONS t
JOIN USERS u      ON t.user_id = u.user_id
JOIN CATEGORIES c ON t.category_id = c.category_id;

-- ----------------------------------------------------------------------------
-- View 2: vw_monthly_financial_summary
-- Monthly rollup per user showing Income, Expenses, Savings, Savings %,
-- Budget Allocation, Remaining Budget, and Budget Utilization %.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_monthly_financial_summary AS
WITH txn_monthly AS (
    SELECT
        user_id,
        TO_CHAR(transaction_date, 'YYYY-MM') AS year_month,
        SUM(CASE WHEN transaction_type = 'Income'  THEN amount ELSE 0 END) AS total_income,
        SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END) AS total_expenses
    FROM TRANSACTIONS
    GROUP BY user_id, TO_CHAR(transaction_date, 'YYYY-MM')
),
budget_monthly AS (
    SELECT
        user_id,
        year_month,
        SUM(budget_amount) AS total_budget
    FROM MONTHLY_BUDGET
    GROUP BY user_id, year_month
)
SELECT
    u.user_id,
    u.full_name,
    COALESCE(b.year_month, t.year_month)                         AS year_month,
    ROUND(NVL(t.total_income, 0), 2)                             AS total_income,
    ROUND(NVL(t.total_expenses, 0), 2)                           AS total_expenses,
    ROUND(NVL(t.total_income, 0) - NVL(t.total_expenses, 0), 2)  AS total_savings,
    ROUND(
        ((NVL(t.total_income, 0) - NVL(t.total_expenses, 0))
         / NULLIF(NVL(t.total_income, 0), 0)) * 100,
        2
    ) AS savings_pct,
    ROUND(NVL(b.total_budget, 0), 2)                             AS total_budget,
    ROUND(NVL(b.total_budget, 0) - NVL(t.total_expenses, 0), 2)  AS remaining_budget,
    ROUND(
        (NVL(t.total_expenses, 0) / NULLIF(NVL(b.total_budget, 0), 0)) * 100,
        2
    ) AS budget_utilization_pct
FROM budget_monthly b
FULL OUTER JOIN txn_monthly t
    ON b.user_id = t.user_id AND b.year_month = t.year_month
JOIN USERS u
    ON u.user_id = COALESCE(b.user_id, t.user_id);

-- ----------------------------------------------------------------------------
-- View 3: vw_category_expense_summary
-- Expense totals, transaction counts, and averages by category & user.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_category_expense_summary AS
SELECT
    t.user_id,
    u.full_name,
    TO_CHAR(t.transaction_date, 'YYYY-MM') AS year_month,
    c.category_id,
    c.category_name,
    c.is_essential,
    COUNT(t.transaction_id)                AS transaction_count,
    ROUND(SUM(t.amount), 2)                AS total_spent,
    ROUND(AVG(t.amount), 2)                AS avg_transaction_amount,
    ROUND(MAX(t.amount), 2)                AS max_transaction_amount
FROM TRANSACTIONS t
JOIN USERS u      ON t.user_id = u.user_id
JOIN CATEGORIES c ON t.category_id = c.category_id
WHERE t.transaction_type = 'Expense'
GROUP BY
    t.user_id,
    u.full_name,
    TO_CHAR(t.transaction_date, 'YYYY-MM'),
    c.category_id,
    c.category_name,
    c.is_essential;

-- ----------------------------------------------------------------------------
-- View 4: vw_budget_vs_actual
-- Granular Budget vs Actual view at (User × Category × Month) grain with
-- variance and overspending alert flag for Power BI Page 3.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_budget_vs_actual AS
WITH actual_by_cat AS (
    SELECT
        user_id,
        category_id,
        TO_CHAR(transaction_date, 'YYYY-MM') AS year_month,
        SUM(amount) AS actual_spent
    FROM TRANSACTIONS
    WHERE transaction_type = 'Expense'
    GROUP BY user_id, category_id, TO_CHAR(transaction_date, 'YYYY-MM')
)
SELECT
    b.budget_id,
    b.user_id,
    u.full_name,
    b.category_id,
    c.category_name,
    c.is_essential,
    b.budget_year,
    b.budget_month,
    b.year_month,
    ROUND(b.budget_amount, 2)                                     AS budget_amount,
    ROUND(NVL(a.actual_spent, 0), 2)                              AS actual_spent,
    ROUND(b.budget_amount - NVL(a.actual_spent, 0), 2)            AS remaining_budget,
    ROUND((NVL(a.actual_spent, 0) / NULLIF(b.budget_amount, 0)) * 100, 2) AS utilization_pct,
    CASE
        WHEN NVL(a.actual_spent, 0) > b.budget_amount THEN 'Over Budget'
        WHEN NVL(a.actual_spent, 0) >= b.budget_amount * 0.85 THEN 'Near Limit'
        ELSE 'Within Budget'
    END AS budget_status
FROM MONTHLY_BUDGET b
JOIN USERS u      ON b.user_id = u.user_id
JOIN CATEGORIES c ON b.category_id = c.category_id
LEFT JOIN actual_by_cat a
    ON b.user_id = a.user_id
   AND b.category_id = a.category_id
   AND b.year_month = a.year_month;
