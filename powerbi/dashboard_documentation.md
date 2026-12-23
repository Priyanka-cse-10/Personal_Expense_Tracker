# Power BI Dashboard Documentation & Build Guide

**Project:** Personal Expense Tracker and Budget Dashboard  
**Data Sources Ready:**
- CSV Mode (Immediate): `data/processed/cleaned_transactions.csv`, `users.csv`, `categories.csv`, `monthly_budgets.csv`
- Oracle SQL Mode (Enterprise): `vw_powerbi_transactions`, `vw_monthly_financial_summary`, `vw_category_expense_summary`, `vw_budget_vs_actual`
- DAX Library: [`powerbi/dax_measures.dax`](dax_measures.dax)

> **Important Honesty Note:** Because Power BI Desktop is a Windows GUI application without headless `.pbix` compilation tooling in this environment, **no fake `.pbix` file is included**. Follow the step-by-step instructions below to assemble the exact 3-page dashboard in ~15–20 minutes inside Power BI Desktop.

---

## 1. Converting the 3NF Oracle Schema into a Star Schema

In our **3NF Oracle SQL schema** ([`diagrams/er_diagram.png`](../diagrams/er_diagram.png)), data is normalized for transactional integrity and zero redundancy. For Power BI analytics, we convert it into a **Star Schema** ([`diagrams/star_schema_diagram.png`](../diagrams/star_schema_diagram.png)):

| Table in Power BI | Role | Source | Grain / Key |
| --- | --- | --- | --- |
| `Fact_Transactions` | Fact Table | `cleaned_transactions.csv` (or Oracle `TRANSACTIONS`) | 1 row per transaction (`transaction_id`) |
| `Fact_Monthly_Budget` | Fact Table | `monthly_budgets.csv` (or Oracle `MONTHLY_BUDGET`) | 1 row per user × category × month (`budget_id`) |
| `Dim_User` | Dimension | `users.csv` (or Oracle `USERS`) | PK: `user_id` |
| `Dim_Category` | Dimension | `categories.csv` (or Oracle `CATEGORIES`) | PK: `category_id` |
| `Dim_Date` | Dimension | Generated in DAX (`CALENDAR`) | PK: `Date` (`2025-01-01` – `2025-12-31`) |

### Why Star Schema?
1. **Eliminates ambiguous joins** by keeping single-direction `1 → *` relationships from Dimensions down to Fact tables.
2. **Conformed Dimensions** (`Dim_User`, `Dim_Category`, `Dim_Date`) filter both `Fact_Transactions` and `Fact_Monthly_Budget` simultaneously for accurate Budget vs. Actual variance.
3. **Unlocks native Time Intelligence** (`DATEADD`, `TOTALYTD`) and smooth **Year → Quarter → Month** drill-downs.

---

## 2. Step-by-Step Setup in Power BI Desktop

### Step 1: Import Data
1. Open **Power BI Desktop** → **Get Data → Text/CSV** (or **Oracle Database**).
2. Import these four files from `data/processed/`:
   - `cleaned_transactions.csv` → rename query to **`Fact_Transactions`**
   - `monthly_budgets.csv` → rename query to **`Fact_Monthly_Budget`**
   - `users.csv` → rename query to **`Dim_User`**
   - `categories.csv` → rename query to **`Dim_Category`**
3. In **Power Query Editor**, verify data types:
   - `transaction_date`: **Date**
   - `amount`, `budget_amount`, `monthly_income_target`: **Fixed decimal number (`₹`)**
   - `budget_year`, `budget_month`, `year`, `month_num`: **Whole Number**
4. Add a `month_start_date` column to `Fact_Monthly_Budget`:
   - `Add Column → Custom Column` → `#date([budget_year], [budget_month], 1)` → set type to **Date**.
5. Click **Close & Apply**.

### Step 2: Create `Dim_Date` Table (DAX)
Go to **Modeling → New Table** and paste:

```dax
Dim_Date =
ADDCOLUMNS(
    CALENDAR(DATE(2025, 1, 1), DATE(2025, 12, 31)),
    "Year", YEAR([Date]),
    "Quarter", "Q" & QUARTER([Date]),
    "Month Num", MONTH([Date]),
    "Month Name", FORMAT([Date], "MMM"),
    "Year Month", FORMAT([Date], "YYYY-MM")
)
```

- Right-click `Dim_Date` → **Mark as date table** → select `[Date]`.
- Select `Month Name` → **Column tools → Sort by column → `Month Num`**.
- Create a **Date Hierarchy**: right-click `Year` → **Create hierarchy** → add `Quarter`, then `Month Name`. This enables **Year → Quarter → Month** drill-down!

### Step 3: Build Model Relationships
Open **Model View** and verify these **one-to-many (`1 → *`), Single cross-filter direction** relationships:

- `Dim_User[user_id]` **1 → \*** `Fact_Transactions[user_id]`
- `Dim_User[user_id]` **1 → \*** `Fact_Monthly_Budget[user_id]`
- `Dim_Category[category_id]` **1 → \*** `Fact_Transactions[category_id]`
- `Dim_Category[category_id]` **1 → \*** `Fact_Monthly_Budget[category_id]`
- `Dim_Date[Date]` **1 → \*** `Fact_Transactions[transaction_date]`
- `Dim_Date[Date]` **1 → \*** `Fact_Monthly_Budget[month_start_date]`

### Step 4: Create Measures Table
1. **Home → Enter Data** → name the table `_Measures` → **Load**.
2. Paste each measure from [`powerbi/dax_measures.dax`](dax_measures.dax) into `_Measures`.
3. Format currency measures as `₹ Indian Rupee (0 decimals)` and percentage measures as `Percentage (0.0%)`.

---

## 3. Recommended Theme & Color Palette

Use a clean light theme matching the web dashboard:
- Canvas background: `#F4F6FB`
- Card/visual background: `#FFFFFF` with subtle `#E2E8F0` border (rounded corners `8px`)
- Income: `#059669` (Emerald)
- Expenses: `#DC2626` (Coral Red)
- Savings / Primary: `#2563EB` (Royal Blue)
- Budget Target: `#4338CA` (Indigo)
- Warning (85–100%): `#D97706` (Amber)

---

## 4. Three-Page Dashboard Blueprint

### Shared Header & Interactive Slicers (Sync across all 3 pages)
Use **View → Sync Slicers** so filters carry across every page:
1. **Date** (`Dim_Date[Date]` — Between slider)
2. **Year** (`Dim_Date[Year]` — Dropdown)
3. **Month** (`Dim_Date[Month Name]` — Dropdown / Tile)
4. **Category** (`Dim_Category[category_name]` — Dropdown)
5. **Transaction Type** (`Fact_Transactions[transaction_type]` — Horizontal Tile)
6. *(Optional)* **User** (`Dim_User[full_name]` — Dropdown)

---

### Page 1: Financial Overview
| Visual | Visual Type | Fields / Measures |
| --- | --- | --- |
| KPI Card 1 | Card (new) | `[Total Income]` |
| KPI Card 2 | Card (new) | `[Total Expenses]` |
| KPI Card 3 | Card (new) | `[Total Savings]` |
| KPI Card 4 | Card (new) | `[Savings Percentage]` |
| Income vs. Expense | Clustered Column Chart | X-axis: `Dim_Date` Hierarchy (`Year → Quarter → Month`) · Y-axis: `[Total Income]`, `[Total Expenses]` |
| Monthly Financial Trend | Line & Clustered Column Chart | X-axis: `Dim_Date` Hierarchy · Line: `[Total Savings]` · Columns: `[Total Income]`, `[Total Expenses]` |
| Payment Method Split | Donut Chart | Legend: `Fact_Transactions[payment_method]` · Values: `[Total Expenses]` |
| User Snapshot | Matrix / Table | Rows: `Dim_User[full_name]` · Values: `[Total Income]`, `[Total Expenses]`, `[Total Savings]`, `[Savings Percentage]` |

*Enable drill-down arrows on both trend charts so users can click **Year → Quarter → Month**.*

---

### Page 2: Expense Analysis
| Visual | Visual Type | Fields / Measures |
| --- | --- | --- |
| Highlight Card | Card | `[Highest Spending Category]` |
| Highlight Card | Card | `[Highest Single Expense]` |
| Highlight Card | Card | `[Discretionary Spending %]` |
| Category-wise Distribution | Donut / Treemap | Legend: `Dim_Category[category_name]` · Values: `[Total Expenses]` |
| Top Spending Categories | Clustered Bar Chart | Y-axis: `Dim_Category[category_name]` · X-axis: `[Total Expenses]` (Top N = 5 filter optional) |
| Monthly Category Comparison | Stacked Column Chart | X-axis: `Dim_Date[Month Name]` · Y-axis: `[Total Expenses]` · Legend: `Dim_Category[category_name]` |
| Essential vs. Discretionary | 100% Stacked Bar | Y-axis: `Dim_Date[Month Name]` · Values: `[Essential Spending]`, `[Discretionary Spending]` |
| Detailed Ledger | Table | Date, Description, Category, Payment Method, Amount (`Top` sorted descending) |

---

### Page 3: Budget Analysis
| Visual | Visual Type | Fields / Measures |
| --- | --- | --- |
| KPI Card 1 | Card | `[Total Budget]` |
| KPI Card 2 | Card | `[Total Expenses]` (Actual Spending) |
| KPI Card 3 | Card | `[Remaining Budget]` |
| KPI Card 4 | Card | `[Budget Utilization %]` |
| Budget Utilization Gauge | Gauge | Value: `[Total Expenses]` · Target: `[Total Budget]` · Max: `1.25 * [Total Budget]` |
| Budget vs. Actual by Month | Clustered Column Chart | X-axis: `Dim_Date` Hierarchy (`Year → Quarter → Month`) · Y-axis: `[Total Budget]`, `[Total Expenses]` |
| Budget vs. Actual by Category | Matrix with Data Bars | Rows: `Dim_Category[category_name]` · Values: `[Total Budget]`, `[Total Expenses]`, `[Remaining Budget]`, `[Budget Utilization %]`, `[Budget Status]` |
| Overspending Alert Styling | Conditional Formatting | Background rule on `[Budget Status]`: `"Over Budget"` → `#FEE2E2` · `"Near Limit"` → `#FEF3C7` · `"Within Budget"` → `#DCFCE7` |

---

## 5. Verification Checklist

Before presenting or publishing to Power BI Service, verify these **FY 2025 Combined Control Totals** (with no slicers selected):
- **Total Income:** `₹1,957,902.60`
- **Total Expenses:** `₹1,149,355.29`
- **Total Savings:** `₹808,547.31`
- **Savings Percentage:** `41.3%`
- **Total Annual Budget:** `₹1,361,200.00`
- **Remaining Budget:** `₹211,844.71`
- **Budget Utilization:** `84.4%`
- **Highest Spending Category:** `Rent` (`₹456,000.00`)
- **Peak Expense Month:** `2025-10` (`₹123,445.91`, `106.6%` utilization — flagged **Over Budget**)
