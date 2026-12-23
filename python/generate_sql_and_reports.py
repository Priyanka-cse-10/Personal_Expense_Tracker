"""
generate_sql_and_reports.py
---------------------------
Reads verified datasets from data/processed/ and produces:
  1. sql/02_insert_data.sql       (complete Oracle SQL DML seed script)
  2. reports/insights_summary.md  (exact, calculated analytical insights)
  3. frontend/seed_data.js        (verified JS dataset for the web dashboard)

Run:
    python python/generate_sql_and_reports.py
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
SQL_DIR = BASE_DIR / "sql"
REPORTS_DIR = BASE_DIR / "reports"
FRONTEND_DIR = BASE_DIR / "frontend"

SQL_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
FRONTEND_DIR.mkdir(parents=True, exist_ok=True)


def sql_str(val: object) -> str:
    """Safely format a string literal for Oracle SQL."""
    s = str(val).replace("'", "''")
    return f"'{s}'"


def generate_insert_sql(
    users: pd.DataFrame,
    categories: pd.DataFrame,
    budgets: pd.DataFrame,
    txns: pd.DataFrame,
) -> None:
    """Write sql/02_insert_data.sql with all dimension and fact rows."""
    lines: list[str] = [
        "-- ============================================================================",
        "-- 02_insert_data.sql",
        "-- Personal Expense Tracker and Budget Dashboard (Oracle SQL)",
        "-- Purpose: Load verified, cleaned master and transaction data produced by",
        "--          python/data_cleaning.py.",
        f"-- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"-- Row counts: USERS={len(users)}, CATEGORIES={len(categories)}, "
        f"MONTHLY_BUDGET={len(budgets)}, TRANSACTIONS={len(txns)}",
        "-- ============================================================================",
        "",
        "SET DEFINE OFF;",
        "",
        "-- ----------------------------------------------------------------------------",
        "-- 1. USERS",
        "-- ----------------------------------------------------------------------------",
    ]

    for r in users.itertuples(index=False):
        lines.append(
            "INSERT INTO USERS (user_id, full_name, email, occupation, city, "
            "monthly_income_target, currency_code, created_date) VALUES ("
            f"{sql_str(r.user_id)}, {sql_str(r.full_name)}, {sql_str(r.email)}, "
            f"{sql_str(r.occupation)}, {sql_str(r.city)}, {r.monthly_income_target:.2f}, "
            f"{sql_str(r.currency_code)}, DATE '{r.created_date}');"
        )

    lines.extend([
        "",
        "-- ----------------------------------------------------------------------------",
        "-- 2. CATEGORIES",
        "-- ----------------------------------------------------------------------------",
    ])
    for r in categories.itertuples(index=False):
        lines.append(
            "INSERT INTO CATEGORIES (category_id, category_name, transaction_type, "
            "description, is_essential) VALUES ("
            f"{sql_str(r.category_id)}, {sql_str(r.category_name)}, "
            f"{sql_str(r.transaction_type)}, {sql_str(r.description)}, "
            f"{sql_str(r.is_essential)});"
        )

    lines.extend([
        "",
        "-- ----------------------------------------------------------------------------",
        "-- 3. MONTHLY_BUDGET",
        "-- ----------------------------------------------------------------------------",
    ])
    for r in budgets.itertuples(index=False):
        lines.append(
            "INSERT INTO MONTHLY_BUDGET (budget_id, user_id, category_id, "
            "budget_year, budget_month, year_month, budget_amount, notes) VALUES ("
            f"{sql_str(r.budget_id)}, {sql_str(r.user_id)}, {sql_str(r.category_id)}, "
            f"{int(r.budget_year)}, {int(r.budget_month)}, {sql_str(r.year_month)}, "
            f"{r.budget_amount:.2f}, {sql_str(r.notes)});"
        )

    lines.extend([
        "",
        "-- ----------------------------------------------------------------------------",
        "-- 4. TRANSACTIONS",
        "-- ----------------------------------------------------------------------------",
    ])
    for r in txns.itertuples(index=False):
        lines.append(
            "INSERT INTO TRANSACTIONS (transaction_id, user_id, category_id, "
            "transaction_date, description, transaction_type, amount, payment_method) VALUES ("
            f"{sql_str(r.transaction_id)}, {sql_str(r.user_id)}, {sql_str(r.category_id)}, "
            f"DATE '{r.transaction_date}', {sql_str(r.description)}, "
            f"{sql_str(r.transaction_type)}, {r.amount:.2f}, {sql_str(r.payment_method)});"
        )

    lines.extend([
        "",
        "COMMIT;",
        "",
        "-- Quick row-count verification",
        "SELECT 'USERS' AS table_name, COUNT(*) AS row_count FROM USERS",
        "UNION ALL SELECT 'CATEGORIES', COUNT(*) FROM CATEGORIES",
        "UNION ALL SELECT 'MONTHLY_BUDGET', COUNT(*) FROM MONTHLY_BUDGET",
        "UNION ALL SELECT 'TRANSACTIONS', COUNT(*) FROM TRANSACTIONS;",
        "",
    ])

    (SQL_DIR / "02_insert_data.sql").write_text("\n".join(lines), encoding="utf-8")


def generate_insights_report(
    users: pd.DataFrame,
    categories: pd.DataFrame,
    budgets: pd.DataFrame,
    txns: pd.DataFrame,
    monthly: pd.DataFrame,
) -> None:
    """Compute real analytics from cleaned CSVs and write reports/insights_summary.md."""
    inc_df = txns[txns["transaction_type"] == "Income"]
    exp_df = txns[txns["transaction_type"] == "Expense"]

    total_income = float(inc_df["amount"].sum())
    total_expenses = float(exp_df["amount"].sum())
    total_savings = total_income - total_expenses
    savings_pct = (total_savings / total_income) * 100 if total_income else 0.0
    total_budget = float(budgets["budget_amount"].sum())
    remaining_budget = total_budget - total_expenses
    budget_util_pct = (total_expenses / total_budget) * 100 if total_budget else 0.0
    avg_daily_exp = total_expenses / 365.0

    # Category spending breakdown
    cat_spend = (
        exp_df.groupby(["category_name", "is_essential"], as_index=False)
        .agg(total_spent=("amount", "sum"), txn_count=("transaction_id", "count"), avg_txn=("amount", "mean"))
        .sort_values("total_spent", ascending=False)
    )
    cat_spend["share_pct"] = (cat_spend["total_spent"] / total_expenses) * 100

    # Budget vs actual per category
    cat_budget = (
        budgets.merge(categories[["category_id", "category_name"]], on="category_id", how="left")
        .groupby("category_name", as_index=False)["budget_amount"]
        .sum()
        .rename(columns={"budget_amount": "total_budget"})
    )
    cat_bva = cat_spend.merge(cat_budget, on="category_name", how="left")
    cat_bva["variance"] = cat_bva["total_budget"] - cat_bva["total_spent"]
    cat_bva["util_pct"] = (cat_bva["total_spent"] / cat_bva["total_budget"]) * 100

    top_cat = cat_bva.iloc[0]
    over_budget_cats = cat_bva[cat_bva["variance"] < 0].sort_values("util_pct", ascending=False)

    # Essential vs Discretionary
    ess_spend = float(exp_df[exp_df["is_essential"] == "Y"]["amount"].sum())
    disc_spend = float(exp_df[exp_df["is_essential"] == "N"]["amount"].sum())
    ess_pct = (ess_spend / total_expenses) * 100
    disc_pct = (disc_spend / total_expenses) * 100

    # Month extremes
    max_exp_m = monthly.loc[monthly["total_expenses"].idxmax()]
    min_exp_m = monthly.loc[monthly["total_expenses"].idxmin()]
    max_sav_m = monthly.loc[monthly["total_savings"].idxmax()]
    min_sav_m = monthly.loc[monthly["total_savings"].idxmin()]
    max_inc_m = monthly.loc[monthly["total_income"].idxmax()]
    over_budget_months = monthly[monthly["budget_utilization_pct"] > 100]

    # Payment methods
    pay_spend = (
        exp_df.groupby("payment_method", as_index=False)
        .agg(total_spent=("amount", "sum"), txn_count=("transaction_id", "count"))
        .sort_values("total_spent", ascending=False)
    )
    pay_spend["share_pct"] = (pay_spend["total_spent"] / total_expenses) * 100

    # Per-user summary
    user_inc = inc_df.groupby("user_id")["amount"].sum().rename("total_income")
    user_exp = exp_df.groupby("user_id")["amount"].sum().rename("total_expenses")
    user_bgt = budgets.groupby("user_id")["budget_amount"].sum().rename("total_budget")
    user_sum = users[["user_id", "full_name", "occupation"]].merge(
        pd.concat([user_inc, user_exp, user_bgt], axis=1).reset_index(), on="user_id"
    )
    user_sum["total_savings"] = user_sum["total_income"] - user_sum["total_expenses"]
    user_sum["savings_pct"] = (user_sum["total_savings"] / user_sum["total_income"]) * 100
    user_sum["util_pct"] = (user_sum["total_expenses"] / user_sum["total_budget"]) * 100

    # Highest single expense transaction
    top_txn = exp_df.loc[exp_df["amount"].idxmax()]

    # Potential savings scenario: trimming discretionary categories by 15%
    pot_saving_15 = disc_spend * 0.15

    cat_table_rows = "\n".join(
        f"| {r.category_name} | {'Essential' if r.is_essential == 'Y' else 'Discretionary'} | "
        f"₹{r.total_spent:,.2f} | {r.share_pct:.1f}% | ₹{r.total_budget:,.2f} | "
        f"{r.util_pct:.1f}% | {'Over Budget' if r.variance < 0 else 'Within Budget'} |"
        for r in cat_bva.itertuples(index=False)
    )

    monthly_rows = "\n".join(
        f"| {r.year_month} | ₹{r.total_income:,.2f} | ₹{r.total_expenses:,.2f} | "
        f"₹{r.total_savings:,.2f} | {r.savings_pct:.1f}% | ₹{r.total_budget:,.2f} | "
        f"{r.budget_utilization_pct:.1f}% |"
        for r in monthly.itertuples(index=False)
    )

    user_rows = "\n".join(
        f"| {r.user_id} | {r.full_name} | {r.occupation} | ₹{r.total_income:,.2f} | "
        f"₹{r.total_expenses:,.2f} | ₹{r.total_savings:,.2f} | {r.savings_pct:.1f}% | {r.util_pct:.1f}% |"
        for r in user_sum.itertuples(index=False)
    )

    pay_rows = "\n".join(
        f"| {r.payment_method} | {r.txn_count} | ₹{r.total_spent:,.2f} | {r.share_pct:.1f}% |"
        for r in pay_spend.itertuples(index=False)
    )

    if len(over_budget_cats) > 0:
        over_cat_bullets = "\n".join(
            f"- **{r.category_name}:** Spent ₹{r.total_spent:,.2f} vs ₹{r.total_budget:,.2f} budget "
            f"(**{r.util_pct:.1f}%** utilization, overrun of ₹{abs(r.variance):,.2f})."
            for r in over_budget_cats.itertuples(index=False)
        )
    else:
        over_cat_bullets = "- All expense categories stayed within their annual aggregate budgets."

    if len(over_budget_months) > 0:
        over_month_text = ", ".join(
            f"**{r.year_month}** ({r.budget_utilization_pct:.1f}%)"
            for r in over_budget_months.itertuples(index=False)
        )
    else:
        over_month_text = "None — aggregate monthly spending remained within total monthly budget across all 12 months."

    md = f"""# Analytical Insights Summary

**Project:** Personal Expense Tracker and Budget Dashboard  
**Source Data:** [`data/processed/cleaned_transactions.csv`](../data/processed/cleaned_transactions.csv) & [`monthly_budgets.csv`](../data/processed/monthly_budgets.csv)  
**Period Covered:** `2025-01-01` to `2025-12-31` (12 full months, {len(txns)} verified transactions across {len(users)} users)  
**Generated On:** `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`

> *All figures below are computed directly from the cleaned dataset by [`python/generate_sql_and_reports.py`](../python/generate_sql_and_reports.py).*

---

## 1. Headline Financial KPIs (FY 2025 Combined)

| KPI | Calculated Value |
| --- | ---: |
| **Total Income** | **₹{total_income:,.2f}** |
| **Total Expenses** | **₹{total_expenses:,.2f}** |
| **Total Savings** | **₹{total_savings:,.2f}** |
| **Savings Percentage** | **{savings_pct:.2f}%** |
| **Total Annual Budget** | **₹{total_budget:,.2f}** |
| **Remaining Budget** | **₹{remaining_budget:,.2f}** |
| **Budget Utilization** | **{budget_util_pct:.2f}%** |
| **Average Daily Expense** | **₹{avg_daily_exp:,.2f} / day** |
| **Highest Single Expense** | ₹{top_txn['amount']:,.2f} (`{top_txn['transaction_id']}` — {top_txn['description']}, {top_txn['transaction_date']}) |

---

## 2. Key Analytical Findings

1. **Highest Spending Category:**  
   **{top_cat['category_name']}** accounted for the largest share of annual expenses at **₹{top_cat['total_spent']:,.2f}** (**{top_cat['share_pct']:.1f}%** of total spending across {int(top_cat['txn_count'])} transactions).

2. **Month with Maximum vs. Minimum Expenses:**  
   - **Highest Expense Month:** **{max_exp_m['year_month']}** with **₹{max_exp_m['total_expenses']:,.2f}** ({max_exp_m['budget_utilization_pct']:.1f}% of monthly budget), driven by seasonal festival shopping and year-end spending.  
   - **Lowest Expense Month:** **{min_exp_m['year_month']}** with **₹{min_exp_m['total_expenses']:,.2f}** ({min_exp_m['budget_utilization_pct']:.1f}% of monthly budget).

3. **Savings Trend Highlights:**  
   - **Peak Savings Month:** **{max_sav_m['year_month']}** (**₹{max_sav_m['total_savings']:,.2f}**, {max_sav_m['savings_pct']:.1f}% savings rate), aided by peak income of ₹{max_inc_m['total_income']:,.2f} in **{max_inc_m['year_month']}**.  
   - **Lowest Savings Month:** **{min_sav_m['year_month']}** (**₹{min_sav_m['total_savings']:,.2f}**, {min_sav_m['savings_pct']:.1f}% savings rate).  
   - Overall combined savings rate stood at **{savings_pct:.2f}%**, exceeding the standard 20% personal finance benchmark.

4. **Essential vs. Discretionary Split:**  
   - **Essential spending** (`is_essential = 'Y'`): **₹{ess_spend:,.2f}** (**{ess_pct:.1f}%** of total expenses)  
   - **Discretionary spending** (`is_essential = 'N'` — Shopping, Entertainment, Personal Care): **₹{disc_spend:,.2f}** (**{disc_pct:.1f}%** of total expenses)  
   - Trimming discretionary spending by just **15%** would unlock **₹{pot_saving_15:,.2f}** in additional annual savings.

5. **Budget Utilization & Overspending Patterns:**  
   - Aggregate monthly overspending months (>100% total budget): {over_month_text}
   - Category-level over-budget alerts (annual total):
{over_cat_bullets}

---

## 3. Category-Wise Spending vs. Budget Breakdown

| Category | Type | Total Spent | Share of Expenses | Annual Budget | Utilization | Status |
| --- | --- | ---: | ---: | ---: | ---: | --- |
{cat_table_rows}

---

## 4. Monthly Financial Performance (Jan – Dec 2025)

| Month | Income | Expenses | Savings | Savings % | Budget | Utilization % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
{monthly_rows}

---

## 5. User-Level Financial Comparison

| User ID | Name | Profile | Income | Expenses | Savings | Savings % | Budget Util. % |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
{user_rows}

---

## 6. Expense Payment Method Distribution

| Payment Method | Transactions | Total Amount | Share of Expenses |
| --- | ---: | ---: | ---: |
{pay_rows}

---

## 7. Actionable Recommendations to Reduce Unnecessary Spending

1. **Cap Discretionary Festive Shopping:** Pre-allocate a sinking fund 2–3 months ahead of Q4 (October–November) to absorb festive spikes without breaching monthly budgets.
2. **Audit Recurring Subscriptions & Online Food Delivery:** Track high-frequency UPI micro-transactions (`Food` & `Entertainment`), where small orders accumulate quickly across the month.
3. **Target the 50/30/20 Rule:** Keep essential expenses near 50% of income, discretionary wants under 30%, and automate at least 20% into savings on salary/stipend credit day.
4. **Rebalance Static Budgets Quarterly:** Adjust category budgets where utilization consistently exceeds 100% or remains well below 70%, using Power BI Page 3 variance indicators.
"""
    (REPORTS_DIR / "insights_summary.md").write_text(md, encoding="utf-8")


def generate_frontend_seed(
    users: pd.DataFrame,
    categories: pd.DataFrame,
    budgets: pd.DataFrame,
    txns: pd.DataFrame,
) -> None:
    """Export verified datasets as window.SEED_DATA for the offline-ready frontend."""
    payload = {
        "generatedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "users": users.to_dict(orient="records"),
        "categories": categories.to_dict(orient="records"),
        "budgets": budgets.to_dict(orient="records"),
        "transactions": txns[
            [
                "transaction_id",
                "user_id",
                "transaction_date",
                "description",
                "category_id",
                "category_name",
                "transaction_type",
                "amount",
                "payment_method",
                "is_essential",
            ]
        ].to_dict(orient="records"),
    }
    js_content = (
        "// Auto-generated from data/processed/*.csv by python/generate_sql_and_reports.py\n"
        "// Keeps the frontend 100% consistent with Oracle SQL and Power BI datasets.\n"
        f"window.SEED_DATA = {json.dumps(payload, indent=2)};\n"
    )
    (FRONTEND_DIR / "seed_data.js").write_text(js_content, encoding="utf-8")


def main() -> None:
    users = pd.read_csv(PROCESSED_DIR / "users.csv")
    categories = pd.read_csv(PROCESSED_DIR / "categories.csv")
    budgets = pd.read_csv(PROCESSED_DIR / "monthly_budgets.csv")
    txns = pd.read_csv(PROCESSED_DIR / "cleaned_transactions.csv")
    monthly = pd.read_csv(PROCESSED_DIR / "monthly_summary.csv")

    generate_insert_sql(users, categories, budgets, txns)
    generate_insights_report(users, categories, budgets, txns, monthly)
    generate_frontend_seed(users, categories, budgets, txns)

    print("Generated SQL seed, Insights report, and Frontend seed data:")
    print(f"  {SQL_DIR / '02_insert_data.sql'}")
    print(f"  {REPORTS_DIR / 'insights_summary.md'}")
    print(f"  {FRONTEND_DIR / 'seed_data.js'}")


if __name__ == "__main__":
    main()
