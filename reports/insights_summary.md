# Analytical Insights Summary

**Project:** Personal Expense Tracker and Budget Dashboard  
**Source Data:** [`data/processed/cleaned_transactions.csv`](../data/processed/cleaned_transactions.csv) & [`monthly_budgets.csv`](../data/processed/monthly_budgets.csv)  
**Period Covered:** `2025-01-01` to `2025-12-31` (12 full months, 557 verified transactions across 3 users)  
**Generated On:** `2026-12-24 01:06:35`

> *All figures below are computed directly from the cleaned dataset by [`python/generate_sql_and_reports.py`](../python/generate_sql_and_reports.py).*

---

## 1. Headline Financial KPIs (FY 2025 Combined)

| KPI | Calculated Value |
| --- | ---: |
| **Total Income** | **₹1,957,902.60** |
| **Total Expenses** | **₹1,149,355.29** |
| **Total Savings** | **₹808,547.31** |
| **Savings Percentage** | **41.30%** |
| **Total Annual Budget** | **₹1,361,200.00** |
| **Remaining Budget** | **₹211,844.71** |
| **Budget Utilization** | **84.44%** |
| **Average Daily Expense** | **₹3,148.92 / day** |
| **Highest Single Expense** | ₹16,500.00 (`TXN0031` — Monthly flat rent transfer, 2025-01-04) |

---

## 2. Key Analytical Findings

1. **Highest Spending Category:**  
   **Rent** accounted for the largest share of annual expenses at **₹456,000.00** (**39.7%** of total spending across 36 transactions).

2. **Month with Maximum vs. Minimum Expenses:**  
   - **Highest Expense Month:** **2025-10** with **₹123,445.91** (106.6% of monthly budget), driven by seasonal festival shopping and year-end spending.  
   - **Lowest Expense Month:** **2025-02** with **₹86,024.24** (76.7% of monthly budget).

3. **Savings Trend Highlights:**  
   - **Peak Savings Month:** **2025-12** (**₹85,822.29**, 44.2% savings rate), aided by peak income of ₹194,302.89 in **2025-12**.  
   - **Lowest Savings Month:** **2025-11** (**₹42,730.95**, 28.2% savings rate).  
   - Overall combined savings rate stood at **41.30%**, exceeding the standard 20% personal finance benchmark.

4. **Essential vs. Discretionary Split:**  
   - **Essential spending** (`is_essential = 'Y'`): **₹916,158.35** (**79.7%** of total expenses)  
   - **Discretionary spending** (`is_essential = 'N'` — Shopping, Entertainment, Personal Care): **₹233,196.94** (**20.3%** of total expenses)  
   - Trimming discretionary spending by just **15%** would unlock **₹34,979.54** in additional annual savings.

5. **Budget Utilization & Overspending Patterns:**  
   - Aggregate monthly overspending months (>100% total budget): **2025-10** (106.6%)
   - Category-level over-budget alerts (annual total):
- All expense categories stayed within their annual aggregate budgets.

---

## 3. Category-Wise Spending vs. Budget Breakdown

| Category | Type | Total Spent | Share of Expenses | Annual Budget | Utilization | Status |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Rent | Essential | ₹456,000.00 | 39.7% | ₹456,000.00 | 100.0% | Within Budget |
| Food | Essential | ₹182,640.31 | 15.9% | ₹240,000.00 | 76.1% | Within Budget |
| Shopping | Discretionary | ₹163,907.56 | 14.3% | ₹177,600.00 | 92.3% | Within Budget |
| Travel | Essential | ₹102,600.26 | 8.9% | ₹124,000.00 | 82.7% | Within Budget |
| Education | Essential | ₹77,017.62 | 6.7% | ₹88,800.00 | 86.7% | Within Budget |
| Bills | Essential | ₹66,799.49 | 5.8% | ₹87,600.00 | 76.3% | Within Budget |
| Entertainment | Discretionary | ₹42,333.32 | 3.7% | ₹80,400.00 | 52.7% | Within Budget |
| Healthcare | Essential | ₹31,100.67 | 2.7% | ₹56,400.00 | 55.1% | Within Budget |
| Personal Care | Discretionary | ₹26,956.06 | 2.3% | ₹50,400.00 | 53.5% | Within Budget |

---

## 4. Monthly Financial Performance (Jan – Dec 2025)

| Month | Income | Expenses | Savings | Savings % | Budget | Utilization % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2025-01 | ₹161,870.00 | ₹90,436.46 | ₹71,433.54 | 44.1% | ₹114,000.00 | 79.3% |
| 2025-02 | ₹149,120.00 | ₹86,024.24 | ₹63,095.76 | 42.3% | ₹112,200.00 | 76.7% |
| 2025-03 | ₹172,493.84 | ₹89,426.23 | ₹83,067.61 | 48.2% | ₹112,200.00 | 79.7% |
| 2025-04 | ₹150,850.00 | ₹90,632.61 | ₹60,217.39 | 39.9% | ₹112,200.00 | 80.8% |
| 2025-05 | ₹159,070.00 | ₹86,286.51 | ₹72,783.49 | 45.8% | ₹114,200.00 | 75.6% |
| 2025-06 | ₹152,476.01 | ₹93,682.23 | ₹58,793.78 | 38.6% | ₹112,200.00 | 83.5% |
| 2025-07 | ₹163,050.00 | ₹93,187.98 | ₹69,862.02 | 42.9% | ₹114,000.00 | 81.7% |
| 2025-08 | ₹159,900.00 | ₹91,185.71 | ₹68,714.29 | 43.0% | ₹112,200.00 | 81.3% |
| 2025-09 | ₹164,999.86 | ₹87,797.76 | ₹77,202.10 | 46.8% | ₹112,200.00 | 78.2% |
| 2025-10 | ₹178,270.00 | ₹123,445.91 | ₹54,824.09 | 30.8% | ₹115,800.00 | 106.6% |
| 2025-11 | ₹151,500.00 | ₹108,769.05 | ₹42,730.95 | 28.2% | ₹115,800.00 | 93.9% |
| 2025-12 | ₹194,302.89 | ₹108,480.60 | ₹85,822.29 | 44.2% | ₹114,200.00 | 95.0% |

---

## 5. User-Level Financial Comparison

| User ID | Name | Profile | Income | Expenses | Savings | Savings % | Budget Util. % |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| USR001 | Aarav Sharma | Final-Year Student & Intern | ₹335,820.00 | ₹257,399.64 | ₹78,420.36 | 23.4% | 91.4% |
| USR002 | Priya Nair | Junior Data Analyst | ₹738,858.40 | ₹400,223.26 | ₹338,635.14 | 45.8% | 79.7% |
| USR003 | Rohan Verma | Software Engineer | ₹883,224.20 | ₹491,732.39 | ₹391,491.81 | 44.3% | 85.2% |

---

## 6. Expense Payment Method Distribution

| Payment Method | Transactions | Total Amount | Share of Expenses |
| --- | ---: | ---: | ---: |
| UPI | 248 | ₹547,645.48 | 47.6% |
| Net Banking | 42 | ₹287,176.00 | 25.0% |
| Credit Card | 90 | ₹135,790.98 | 11.8% |
| Debit Card | 62 | ₹128,556.98 | 11.2% |
| Cash | 43 | ₹50,185.85 | 4.4% |

---

## 7. Actionable Recommendations to Reduce Unnecessary Spending

1. **Cap Discretionary Festive Shopping:** Pre-allocate a sinking fund 2–3 months ahead of Q4 (October–November) to absorb festive spikes without breaching monthly budgets.
2. **Audit Recurring Subscriptions & Online Food Delivery:** Track high-frequency UPI micro-transactions (`Food` & `Entertainment`), where small orders accumulate quickly across the month.
3. **Target the 50/30/20 Rule:** Keep essential expenses near 50% of income, discretionary wants under 30%, and automate at least 20% into savings on salary/stipend credit day.
4. **Rebalance Static Budgets Quarterly:** Adjust category budgets where utilization consistently exceeds 100% or remains well below 70%, using Power BI Page 3 variance indicators.
