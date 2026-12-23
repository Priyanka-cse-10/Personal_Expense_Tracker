# KPI Definitions & Metric Formulas

**Project:** Personal Expense Tracker and Budget Dashboard  
**Currency:** Indian Rupee (`₹` / `INR`)  
**Scope:** Used consistently across **Python (`pandas`)**, **Oracle SQL**, **Frontend (`Chart.js`)**, and **Power BI (`DAX`)**.

---

## 1. Core Financial KPIs

| KPI Name | Formula | Business Meaning | Target / Benchmark |
| --- | --- | --- | --- |
| **Total Income** | $\text{Total Income} = \sum \text{Amount} \; (\text{type} = \text{'Income'})$ | Sum of all verified inflows (Salary, Freelance, Scholarship, Investment Return, Bonus). | Higher / stable month-over-month |
| **Total Expenses** | $\text{Total Expenses} = \sum \text{Amount} \; (\text{type} = \text{'Expense'})$ | Sum of all verified outflows across every expense category. | Stay within Monthly Budget |
| **Total Savings** | $\text{Total Savings} = \text{Total Income} - \text{Total Expenses}$ | Net cash retained during the selected period. | Strictly positive (`> 0`) |
| **Savings Percentage** | $\text{Savings \%} = \left(\dfrac{\text{Total Savings}}{\text{Total Income}}\right) \times 100$ | Share of income saved after covering all expenses. | `≥ 20%` (50/30/20 guideline) |

---

## 2. Budgeting & Variance KPIs

| KPI Name | Formula | Business Meaning | Target / Threshold |
| --- | --- | --- | --- |
| **Total Budget** | $\text{Total Budget} = \sum \text{Budget\_Amount}$ | Planned category spending limit for the selected user and period. | Aligned to net income |
| **Remaining Budget** | $\text{Remaining Budget} = \text{Total Budget} - \text{Total Expenses}$ | Available spending headroom; negative values indicate overspending. | `≥ 0` |
| **Budget Utilization %** | $\text{Budget Utilization \%} = \left(\dfrac{\text{Actual Expenses}}{\text{Total Budget}}\right) \times 100$ | Percentage of allocated budget consumed so far. | `< 85%` Within Budget · `85–100%` Near Limit · `> 100%` Over Budget |
| **Budget Variance (₹)** | $\text{Variance} = \text{Total Budget} - \text{Actual Expenses}$ | Positive = favorable (under budget); Negative = unfavorable (overrun). | `≥ 0` |
| **Overspending Indicator** | `IF(Actual > Budget, "Over Budget", IF(Actual >= 0.85 * Budget, "Near Limit", "Within Budget"))` | Categorical alert badge for Power BI conditional formatting & web UI. | `Within Budget` |

---

## 3. Expense Pattern & Efficiency KPIs

| KPI Name | Formula | Business Meaning |
| --- | --- | --- |
| **Average Daily Expense** | $\text{Avg Daily Expense} = \dfrac{\text{Total Expenses}}{\text{Number of Days in Period}}$ | Normalized daily burn rate (e.g., `365` days for FY 2025). |
| **Category Share %** | $\text{Category Share \%} = \left(\dfrac{\text{Category Expense}}{\text{Total Expenses}}\right) \times 100$ | Contribution of a specific category to total outflows. |
| **Discretionary Spending %** | $\text{Discretionary \%} = \left(\dfrac{\sum \text{Expense (is\_essential = 'N')}}{\text{Total Expenses}}\right) \times 100$ | Proportion spent on non-essential wants (Shopping, Entertainment, Personal Care). Ideal benchmark: `≤ 30%`. |
| **Average Transaction Value** | $\text{Avg Ticket} = \dfrac{\sum \text{Expense Amount}}{\text{Count of Expense Transactions}}$ | Typical size of an individual purchase. |
| **MoM Expense Growth %** | $\text{MoM Growth \%} = \left(\dfrac{\text{Expense}_t - \text{Expense}_{t-1}}{\text{Expense}_{t-1}}\right) \times 100$ | Month-over-month spending velocity to flag sudden seasonal or lifestyle spikes. |
| **Potential Savings (15% Cut)** | $\text{Potential Savings} = 0.15 \times \text{Discretionary Spending}$ | Illustrates extra annual savings unlocked by trimming non-essential spend by 15%. |

---

## 4. Oracle SQL vs. Power BI DAX Cross-Check

| KPI | Oracle SQL Expression | Power BI DAX Measure |
| --- | --- | --- |
| Total Income | `SUM(CASE WHEN transaction_type='Income' THEN amount ELSE 0 END)` | `CALCULATE(SUM(Fact_Transactions[amount]), Fact_Transactions[transaction_type] = "Income")` |
| Total Expenses | `SUM(CASE WHEN transaction_type='Expense' THEN amount ELSE 0 END)` | `CALCULATE(SUM(Fact_Transactions[amount]), Fact_Transactions[transaction_type] = "Expense")` |
| Total Savings | `SUM(CASE WHEN transaction_type='Income' THEN amount ELSE -amount END)` | `[Total Income] - [Total Expenses]` |
| Savings % | `(Savings / NULLIF(Income, 0)) * 100` | `DIVIDE([Total Savings], [Total Income], 0)` |
| Budget Util. % | `(Actual / NULLIF(Budget, 0)) * 100` | `DIVIDE([Total Expenses], [Total Budget], 0)` |

*All percentage measures in Power BI are formatted as `0.0%` (multiply by 100 automatically inside Power BI formatting — do **not** double-multiply in DAX).*
