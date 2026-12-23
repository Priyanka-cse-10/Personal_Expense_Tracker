-- ============================================================================
-- 03_analysis_queries.sql
-- Personal Expense Tracker and Budget Dashboard (Oracle SQL)
-- Purpose: 18 analytical SQL queries demonstrating aggregations, CTEs, joins,
--          CASE logic, date functions, and window functions for KPI reporting.
-- ============================================================================

-- Q1: Total Income across the entire dataset
SELECT
    ROUND(SUM(amount), 2) AS total_income_inr,
    COUNT(*)              AS income_transaction_count
FROM TRANSACTIONS
WHERE transaction_type = 'Income';

-- Q2: Total Expenses across the entire dataset
SELECT
    ROUND(SUM(amount), 2) AS total_expenses_inr,
    COUNT(*)              AS expense_transaction_count
FROM TRANSACTIONS
WHERE transaction_type = 'Expense';

-- Q3: Overall Income, Expenses, Net Savings, and Savings Percentage
SELECT
    ROUND(SUM(CASE WHEN transaction_type = 'Income'  THEN amount ELSE 0 END), 2) AS total_income,
    ROUND(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 2) AS total_expenses,
    ROUND(
        SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE -amount END), 2
    ) AS total_savings,
    ROUND(
        (SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE -amount END)
         / NULLIF(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 0)) * 100,
        2
    ) AS savings_percentage
FROM TRANSACTIONS;

-- Q4: Monthly Savings & Monthly Savings Percentage (Income vs Expense Comparison)
SELECT
    TO_CHAR(transaction_date, 'YYYY-MM') AS year_month,
    TO_CHAR(transaction_date, 'Mon YYYY') AS month_label,
    ROUND(SUM(CASE WHEN transaction_type = 'Income'  THEN amount ELSE 0 END), 2) AS total_income,
    ROUND(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 2) AS total_expenses,
    ROUND(SUM(CASE WHEN transaction_type = 'Income'  THEN amount ELSE -amount END), 2) AS monthly_savings,
    ROUND(
        (SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE -amount END)
         / NULLIF(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 0)) * 100,
        2
    ) AS savings_pct
FROM TRANSACTIONS
GROUP BY TO_CHAR(transaction_date, 'YYYY-MM'), TO_CHAR(transaction_date, 'Mon YYYY')
ORDER BY year_month;

-- Q5: Highest Spending Category (overall)
SELECT
    c.category_name,
    c.is_essential,
    COUNT(t.transaction_id) AS txn_count,
    ROUND(SUM(t.amount), 2) AS total_spent
FROM TRANSACTIONS t
JOIN CATEGORIES c ON t.category_id = c.category_id
WHERE t.transaction_type = 'Expense'
GROUP BY c.category_name, c.is_essential
ORDER BY total_spent DESC
FETCH FIRST 1 ROW ONLY;

-- Q6: Category-wise Expenses with Percentage Share of Total Spending
SELECT
    c.category_name,
    CASE WHEN c.is_essential = 'Y' THEN 'Essential' ELSE 'Discretionary' END AS spend_type,
    COUNT(t.transaction_id) AS txn_count,
    ROUND(SUM(t.amount), 2) AS total_spent,
    ROUND(AVG(t.amount), 2) AS avg_transaction,
    ROUND(
        (SUM(t.amount) / SUM(SUM(t.amount)) OVER ()) * 100,
        2
    ) AS pct_of_total_expenses
FROM TRANSACTIONS t
JOIN CATEGORIES c ON t.category_id = c.category_id
WHERE t.transaction_type = 'Expense'
GROUP BY c.category_name, c.is_essential
ORDER BY total_spent DESC;

-- Q7: Top 5 Expense Categories
SELECT
    c.category_name,
    ROUND(SUM(t.amount), 2) AS total_spent,
    RANK() OVER (ORDER BY SUM(t.amount) DESC) AS spending_rank
FROM TRANSACTIONS t
JOIN CATEGORIES c ON t.category_id = c.category_id
WHERE t.transaction_type = 'Expense'
GROUP BY c.category_name
ORDER BY total_spent DESC
FETCH FIRST 5 ROWS ONLY;

-- Q8: Monthly Spending Trend with Month-over-Month (MoM) Change & % Growth
WITH monthly_exp AS (
    SELECT
        TO_CHAR(transaction_date, 'YYYY-MM') AS year_month,
        ROUND(SUM(amount), 2)                AS total_expenses
    FROM TRANSACTIONS
    WHERE transaction_type = 'Expense'
    GROUP BY TO_CHAR(transaction_date, 'YYYY-MM')
)
SELECT
    year_month,
    total_expenses,
    LAG(total_expenses) OVER (ORDER BY year_month) AS prev_month_expenses,
    ROUND(total_expenses - LAG(total_expenses) OVER (ORDER BY year_month), 2) AS mom_change,
    ROUND(
        ((total_expenses - LAG(total_expenses) OVER (ORDER BY year_month))
         / NULLIF(LAG(total_expenses) OVER (ORDER BY year_month), 0)) * 100,
        2
    ) AS mom_growth_pct
FROM monthly_exp
ORDER BY year_month;

-- Q9: Average Daily Expenses (Overall Calendar Days vs Active Spending Days)
SELECT
    ROUND(SUM(amount) / 365, 2)                          AS avg_daily_expense_calendar_yr,
    ROUND(SUM(amount) / COUNT(DISTINCT transaction_date), 2) AS avg_expense_per_active_day,
    COUNT(DISTINCT transaction_date)                     AS active_spending_days
FROM TRANSACTIONS
WHERE transaction_type = 'Expense';

-- Q10: Monthly Budget vs Actual Expenses & Utilization Status
WITH monthly_budget_cte AS (
    SELECT year_month, ROUND(SUM(budget_amount), 2) AS total_budget
    FROM MONTHLY_BUDGET
    GROUP BY year_month
),
monthly_actual_cte AS (
    SELECT TO_CHAR(transaction_date, 'YYYY-MM') AS year_month,
           ROUND(SUM(amount), 2)                AS actual_expenses
    FROM TRANSACTIONS
    WHERE transaction_type = 'Expense'
    GROUP BY TO_CHAR(transaction_date, 'YYYY-MM')
)
SELECT
    b.year_month,
    b.total_budget,
    NVL(a.actual_expenses, 0)                                     AS actual_expenses,
    ROUND(b.total_budget - NVL(a.actual_expenses, 0), 2)          AS remaining_budget,
    ROUND((NVL(a.actual_expenses, 0) / b.total_budget) * 100, 2)  AS budget_utilization_pct,
    CASE
        WHEN NVL(a.actual_expenses, 0) > b.total_budget THEN 'OVER BUDGET'
        WHEN NVL(a.actual_expenses, 0) >= b.total_budget * 0.90 THEN 'NEAR LIMIT'
        ELSE 'WITHIN BUDGET'
    END AS budget_status
FROM monthly_budget_cte b
LEFT JOIN monthly_actual_cte a ON b.year_month = a.year_month
ORDER BY b.year_month;

-- Q11: Category-Level Budget vs Actual (Identify Overspent Categories)
WITH cat_budget AS (
    SELECT category_id, ROUND(SUM(budget_amount), 2) AS annual_budget
    FROM MONTHLY_BUDGET
    GROUP BY category_id
),
cat_actual AS (
    SELECT category_id, ROUND(SUM(amount), 2) AS annual_spent
    FROM TRANSACTIONS
    WHERE transaction_type = 'Expense'
    GROUP BY category_id
)
SELECT
    c.category_name,
    b.annual_budget,
    NVL(a.annual_spent, 0) AS annual_spent,
    ROUND(b.annual_budget - NVL(a.annual_spent, 0), 2) AS variance_inr,
    ROUND((NVL(a.annual_spent, 0) / b.annual_budget) * 100, 2) AS utilization_pct,
    CASE WHEN NVL(a.annual_spent, 0) > b.annual_budget THEN 'OVER BUDGET' ELSE 'WITHIN BUDGET' END AS status
FROM cat_budget b
JOIN CATEGORIES c ON b.category_id = c.category_id
LEFT JOIN cat_actual a ON b.category_id = a.category_id
ORDER BY utilization_pct DESC;

-- Q12: Highest Single Expense Transaction (with User & Category Details)
SELECT
    t.transaction_id,
    u.full_name,
    t.transaction_date,
    c.category_name,
    t.description,
    t.payment_method,
    t.amount
FROM TRANSACTIONS t
JOIN USERS u      ON t.user_id = u.user_id
JOIN CATEGORIES c ON t.category_id = c.category_id
WHERE t.transaction_type = 'Expense'
ORDER BY t.amount DESC
FETCH FIRST 5 ROWS ONLY;

-- Q13: Essential vs Discretionary (Potentially Unnecessary) Spending Split
SELECT
    CASE WHEN c.is_essential = 'Y' THEN 'Essential Needs' ELSE 'Discretionary Wants' END AS spending_group,
    COUNT(t.transaction_id) AS txn_count,
    ROUND(SUM(t.amount), 2) AS total_spent,
    ROUND((SUM(t.amount) / SUM(SUM(t.amount)) OVER ()) * 100, 2) AS share_pct
FROM TRANSACTIONS t
JOIN CATEGORIES c ON t.category_id = c.category_id
WHERE t.transaction_type = 'Expense'
GROUP BY c.is_essential
ORDER BY total_spent DESC;

-- Q14: User-Wise Financial Performance Summary
SELECT
    u.user_id,
    u.full_name,
    u.occupation,
    ROUND(SUM(CASE WHEN t.transaction_type = 'Income'  THEN t.amount ELSE 0 END), 2) AS total_income,
    ROUND(SUM(CASE WHEN t.transaction_type = 'Expense' THEN t.amount ELSE 0 END), 2) AS total_expenses,
    ROUND(SUM(CASE WHEN t.transaction_type = 'Income'  THEN t.amount ELSE -t.amount END), 2) AS total_savings,
    ROUND(
        (SUM(CASE WHEN t.transaction_type = 'Income' THEN t.amount ELSE -t.amount END)
         / NULLIF(SUM(CASE WHEN t.transaction_type = 'Income' THEN t.amount ELSE 0 END), 0)) * 100,
        2
    ) AS savings_pct
FROM USERS u
LEFT JOIN TRANSACTIONS t ON u.user_id = t.user_id
GROUP BY u.user_id, u.full_name, u.occupation
ORDER BY total_savings DESC;

-- Q15: Expense Distribution by Payment Method
SELECT
    payment_method,
    COUNT(*)                AS txn_count,
    ROUND(SUM(amount), 2)   AS total_amount,
    ROUND(AVG(amount), 2)   AS avg_ticket_size,
    ROUND((SUM(amount) / SUM(SUM(amount)) OVER ()) * 100, 2) AS share_pct
FROM TRANSACTIONS
WHERE transaction_type = 'Expense'
GROUP BY payment_method
ORDER BY total_amount DESC;

-- Q16: Income Sources Breakdown
SELECT
    c.category_name AS income_source,
    COUNT(t.transaction_id) AS txn_count,
    ROUND(SUM(t.amount), 2) AS total_income,
    ROUND((SUM(t.amount) / SUM(SUM(t.amount)) OVER ()) * 100, 2) AS share_pct
FROM TRANSACTIONS t
JOIN CATEGORIES c ON t.category_id = c.category_id
WHERE t.transaction_type = 'Income'
GROUP BY c.category_name
ORDER BY total_income DESC;

-- Q17: Quarterly Financial Rollup (Supports Year -> Quarter -> Month Drill-Down)
SELECT
    EXTRACT(YEAR FROM transaction_date) AS txn_year,
    'Q' || TO_CHAR(transaction_date, 'Q') AS quarter_label,
    ROUND(SUM(CASE WHEN transaction_type = 'Income'  THEN amount ELSE 0 END), 2) AS total_income,
    ROUND(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 2) AS total_expenses,
    ROUND(SUM(CASE WHEN transaction_type = 'Income'  THEN amount ELSE -amount END), 2) AS net_savings
FROM TRANSACTIONS
GROUP BY EXTRACT(YEAR FROM transaction_date), TO_CHAR(transaction_date, 'Q')
ORDER BY txn_year, quarter_label;

-- Q18: Cumulative (Running) Annual Savings Month by Month
WITH monthly_net AS (
    SELECT
        TO_CHAR(transaction_date, 'YYYY-MM') AS year_month,
        ROUND(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE -amount END), 2) AS monthly_savings
    FROM TRANSACTIONS
    GROUP BY TO_CHAR(transaction_date, 'YYYY-MM')
)
SELECT
    year_month,
    monthly_savings,
    ROUND(SUM(monthly_savings) OVER (ORDER BY year_month), 2) AS cumulative_savings
FROM monthly_net
ORDER BY year_month;
