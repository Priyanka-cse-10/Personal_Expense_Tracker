# Personal Expense Tracker and Budget Dashboard

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data%20ETL-150458?logo=pandas&logoColor=white)
![Oracle SQL](https://img.shields.io/badge/Oracle%20SQL-3NF%20Schema-F80000?logo=oracle&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-DAX%20%26%20Star%20Schema-F2C811?logo=powerbi&logoColor=black)
![Frontend](https://img.shields.io/badge/Frontend-HTML%20%7C%20CSS%20%7C%20JS%20%7C%20Chart.js-2563EB)

An end-to-end, industry-standard **Data Analytics & Full-Stack Personal Finance Project** designed to help students and working individuals record daily income/expenses, enforce data quality, analyze spending behavior in **Oracle SQL**, visualize insights via an interactive **Web Dashboard** and **Power BI**, and manage monthly budgets effectively.

---

## 1. Problem Statement

Students and individuals often struggle to manage their daily expenses, track spending habits, and calculate monthly savings accurately. Without a structured system, small discretionary purchases accumulate unnoticed, making it difficult to stay within monthly budgets or identify savings opportunities. This project delivers a complete digital platform to record transactions, clean and validate financial data, store records in a relational database, and monitor financial performance through interactive dashboards.

---

## 2. Project Objectives

- Record daily **income** and **expense** transactions in Indian Rupees (`₹` / `INR`).
- Classify transactions into standardized categories (`Food`, `Travel`, `Shopping`, `Education`, `Bills`, `Entertainment`, `Healthcare`, `Rent`, `Personal Care`, and income categories).
- Calculate **Total Income**, **Total Expenses**, **Total Savings**, **Savings Percentage**, and **Remaining Budget**.
- Configure and track **monthly budgets** with overspending alerts (`Within Budget`, `Near Limit`, `Over Budget`).
- Identify unnecessary/discretionary spending patterns and seasonal spikes.
- Deliver interactive visual analytics across both a responsive **web dashboard** and **Power BI**.

---

## 3. Key Features

### Interactive Web Dashboard (`frontend/`)
- Clean, light-themed, fully responsive layout for desktop and mobile.
- **4 KPI Cards:** Total Income, Total Expenses, Total Savings (with Savings %), Remaining Budget (with Utilization bar).
- **4 Interactive Chart.js Visualizations:** Income vs. Expense bar chart, Category-wise Expense doughnut chart, Monthly Spending Trend vs. Budget line chart, and Net Savings Trend chart.
- **Add Income & Add Expense Forms** plus a Quick-Add modal accessible from anywhere.
- **Transaction History Table:** Live search, multi-filter (User, Month, Type, Category, Payment Method), sorting, pagination, Edit modal, Delete confirmation, and CSV export.
- **Monthly Budget Planner:** Set category limits per user & month (or apply to all 12 months) with live status badges.
- **Category Tracking View:** Compare essential vs. discretionary spending cards.
- **Persistent Storage:** Uses `localStorage` seeded directly from the cleaned CSV dataset, abstracted inside `DataService` for easy connection to an **Oracle SQL REST API**.

### Python ETL & Data Quality Pipeline (`python/`)
- Loads raw CSV data containing intentional duplicates, mixed date formats, messy category synonyms, missing values, and invalid rows.
- Standardizes text, dates (`YYYY-MM-DD`), payment methods, and category names.
- Recovers missing categories via description keyword regex, imputes missing payment method with mode, and quarantines genuinely invalid records with explicit rejection reasons.
- Exports cleaned CSVs, `monthly_summary.csv`, `sql/02_insert_data.sql`, `frontend/seed_data.js`, `reports/data_quality_report.md`, and `reports/insights_summary.md`.

### Oracle SQL Database (`sql/`)
- Normalized **3NF relational schema** (`USERS`, `CATEGORIES`, `TRANSACTIONS`, `MONTHLY_BUDGET`) with primary keys, foreign keys, unique constraints, check constraints, performance indexes, and a category-type validation trigger.
- Complete DML seed script loading **3 users, 14 categories, 324 budget records, and 557 verified transactions**.
- **18 analytical SQL queries** (CTEs, window functions, `LAG`, `RANK`, `FETCH FIRST`, rollups, running totals).
- **4 analytical SQL views** ready for direct Power BI Desktop ingestion.

### Power BI Analytics (`powerbi/` & `diagrams/`)
- Star schema blueprint and visual diagrams (`er_diagram.png`, `star_schema_diagram.png`).
- Complete **DAX measure library** (`powerbi/dax_measures.dax`).
- Step-by-step build guide for a 3-page interactive dashboard (**Financial Overview**, **Expense Analysis**, **Budget Analysis**) with synced slicers and **Year → Quarter → Month** drill-down.

---

## 4. Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript (ES6+), Chart.js 4, `localStorage` |
| **Data Processing** | Python 3.13, Pandas, NumPy, Matplotlib, Pillow |
| **Database** | Oracle SQL (19c / 21c / 23ai) |
| **BI & Visualization** | Power BI Desktop, DAX, Power Query |
| **Version Control** | Git & GitHub |

---

## 5. Folder Structure

```text
Personal-Expense-Tracker/
├── frontend/
│   ├── index.html                  # Main responsive dashboard UI
│   ├── style.css                   # Clean light fintech theme & responsive layout
│   ├── script.js                   # Charts, CRUD, filters, budgets & localStorage layer
│   └── seed_data.js                # Auto-generated verified dataset from Python ETL
│
├── data/
│   ├── raw/
│   │   ├── raw_transactions.csv    # 591 raw rows (with deliberate quality issues)
│   │   ├── users.csv
│   │   ├── categories.csv
│   │   └── monthly_budgets.csv
│   └── processed/
│       ├── cleaned_transactions.csv # 557 verified, standardized rows (0 nulls)
│       ├── invalid_transactions.csv # 16 quarantined rows with rejection reasons
│       ├── monthly_summary.csv      # 12-month rollup CSV
│       ├── users.csv
│       ├── categories.csv
│       └── monthly_budgets.csv
│
├── python/
│   ├── generate_sample_data.py     # Generates realistic INR dataset (Jan–Dec 2025)
│   ├── data_cleaning.py            # Pandas/NumPy cleaning, validation & DQ report
│   ├── generate_sql_and_reports.py # Generates SQL inserts, insights & frontend seed
│   └── generate_er_diagram.py      # Generates ER & Star Schema PNG diagrams
│
├── sql/
│   ├── 01_create_tables.sql        # Oracle DDL (tables, PK/FK, checks, indexes, trigger)
│   ├── 02_insert_data.sql          # Full cleaned DML load script
│   ├── 03_analysis_queries.sql     # 18 analytical Oracle SQL queries
│   └── 04_create_views.sql         # 4 Power BI-ready reporting views
│
├── powerbi/
│   ├── dashboard_documentation.md  # Complete 3-page Power BI Desktop build guide
│   └── dax_measures.dax            # Copy-paste DAX measure library
│
├── diagrams/
│   ├── er_diagram.png              # 3NF Oracle SQL ER diagram
│   └── star_schema_diagram.png     # Power BI Star Schema dimensional model
│
├── reports/
│   ├── data_quality_report.md      # Auto-generated ETL audit & validation report
│   ├── insights_summary.md         # Calculated FY 2025 analytical insights
│   └── kpi_definitions.md          # Formal KPI formulas & SQL/DAX cross-check
│
├── .gitignore
├── README.md
└── requirements.txt
```

---

## 6. Architecture Diagrams & Screenshots

### Oracle SQL ER Diagram (3NF)
![Oracle SQL ER Diagram](diagrams/er_diagram.png)

### Power BI Star Schema
![Power BI Star Schema](diagrams/star_schema_diagram.png)

### Dashboard Screenshots
> *Add screenshots after running the app locally or building the `.pbix` report:*
> - `docs/screenshots/web_dashboard_overview.png` — Web Dashboard Financial Overview
> - `docs/screenshots/web_budget_planner.png` — Monthly Budget vs. Actual Planner
> - `docs/screenshots/powerbi_page1_overview.png` — Power BI Page 1

---

## 7. Verified KPIs & Insights Summary (FY 2025 Combined)

All metrics below are computed directly from the **557 cleaned transactions** (`2025-01-01` to `2025-12-31`, 3 users):

| KPI | Verified Value |
| --- | ---: |
| **Total Income** | **₹1,957,902.60** |
| **Total Expenses** | **₹1,149,355.29** |
| **Total Savings** | **₹808,547.31** |
| **Savings Percentage** | **41.30%** |
| **Total Annual Budget** | **₹1,361,200.00** |
| **Remaining Budget** | **₹211,844.71** |
| **Budget Utilization** | **84.44%** |
| **Highest Spending Category** | **Rent** (`₹456,000.00`, 39.7% share) |
| **Highest Expense Month** | **2025-10** (`₹123,445.91`, **106.6%** of budget — festive spike) |
| **Peak Savings Month** | **2025-12** (`₹85,822.29`, 44.2% savings rate) |
| **Discretionary Spending** | **₹233,196.94** (20.3% of total expenses) |

*See [`reports/insights_summary.md`](reports/insights_summary.md) and [`reports/data_quality_report.md`](reports/data_quality_report.md) for complete breakdowns.*

---

## 8. Installation & How to Run

### Prerequisites
- Python `3.10+`
- Any modern web browser (Chrome, Edge, Firefox)
- Optional: Oracle Database (XE / Free / 19c+) & SQL Developer / SQL*Plus
- Optional: Power BI Desktop (Windows)

### Step 1: Clone the Repository & Install Python Dependencies
```bash
git clone https://github.com/<your-username>/Personal-Expense-Tracker-and-Budget-Dashboard.git
cd Personal-Expense-Tracker-and-Budget-Dashboard
pip install -r requirements.txt
```

### Step 2: Run the Python Data Pipeline
```bash
# 1. Generate realistic raw sample dataset (optional; already included)
python python/generate_sample_data.py

# 2. Clean raw CSVs, quarantine invalid rows & write Data Quality Report
python python/data_cleaning.py

# 3. Regenerate Oracle SQL inserts, Insights Summary & frontend seed data
python python/generate_sql_and_reports.py

# 4. Regenerate ER & Star Schema PNG diagrams
python python/generate_er_diagram.py
```

**Data Cleaning Audit Result:** `591 raw` − `18 duplicates` − `16 invalid` = **`557 cleaned`** (`94.25%` retention, `0` residual nulls).

### Step 3: Launch the Frontend Web Dashboard
Option A — Open [`frontend/index.html`](frontend/index.html) directly in your browser.  
Option B — Serve cleanly with Python:
```bash
python -m http.server 8000 --directory frontend
```
Then visit `http://localhost:8000`.

### Step 4: Set Up the Oracle SQL Database
Open **Oracle SQL Developer** (or `sqlplus`) connected to your schema and execute the scripts **in exact order**:
```sql
@sql/01_create_tables.sql
@sql/02_insert_data.sql
@sql/04_create_views.sql
@sql/03_analysis_queries.sql
```
Verify row counts: `USERS = 3`, `CATEGORIES = 14`, `MONTHLY_BUDGET = 324`, `TRANSACTIONS = 557`.

### Step 5: Build the Power BI Dashboard
Power BI Desktop `.pbix` compilation requires the Windows desktop GUI, so no fabricated `.pbix` file is included. Follow [`powerbi/dashboard_documentation.md`](powerbi/dashboard_documentation.md) and paste all measures from [`powerbi/dax_measures.dax`](powerbi/dax_measures.dax) to create the 3-page interactive dashboard connected either to `data/processed/*.csv` or directly to the Oracle SQL views.

---

## 9. Future Improvements

- **Live Backend API:** Build a FastAPI / Flask + `python-oracledb` REST service and flip `CONFIG.USE_REMOTE_API = true` in `frontend/script.js` for real-time Oracle SQL persistence.
- **User Authentication:** Add JWT-based multi-user login and per-user data isolation.
- **Receipt OCR & Auto-Categorization:** Parse UPI PDFs/SMS alerts or bank CSV statements automatically using regex or an ML classifier.
- **Recurring Bills & Email Alerts:** Automatically flag upcoming rent/EMI due dates and send budget overrun alerts (>85% / >100%).
- **Goal-Based Savings Tracking:** Track emergency fund, laptop, or tuition savings milestones alongside monthly budgets.

---

## 10. License

This project is open-source and intended for educational, portfolio, and data analytics demonstration purposes.
