"""
data_cleaning.py
----------------
End-to-end Pandas & NumPy ETL and data quality pipeline for the
Personal Expense Tracker and Budget Dashboard project.

Operations performed:
  1. Load raw CSV files (transactions, users, categories, monthly budgets).
  2. Standardize whitespace, casing, and aliases for text columns.
  3. Parse and normalize mixed date formats into ISO YYYY-MM-DD.
  4. Handle missing values (imputation / keyword inference where safe).
  5. Remove exact ID duplicates and composite business-key duplicates.
  6. Validate user IDs, transaction types, categories, type-category alignment,
     numeric amounts, positive bounds, and extreme outlier thresholds.
  7. Quarantine invalid records with explicit rejection reasons.
  8. Enrich cleaned records with foreign key category_id, calendar attributes
     (year, quarter, month_num, month_name, year_month), and is_essential flag.
  9. Export cleaned CSVs & monthly summary CSV to data/processed/.
 10. Generate an accurate, metric-driven reports/data_quality_report.md.

Run:
    python python/data_cleaning.py
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Path Configuration
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Business validation threshold: single personal transaction > INR 5,00,000
# is treated as a data-entry typo/outlier and quarantined for manual review.
MAX_VALID_AMOUNT = 500_000.00

# ---------------------------------------------------------------------------
# Standardization Lookup Dictionaries
# ---------------------------------------------------------------------------
CATEGORY_SYNONYMS: dict[str, str] = {
    # Income
    "salary": "Salary",
    "stipend": "Salary",
    "payroll": "Salary",
    "freelance": "Freelance",
    "freelancing": "Freelance",
    "gig": "Freelance",
    "scholarship": "Scholarship",
    "allowance": "Scholarship",
    "investment return": "Investment Return",
    "dividend": "Investment Return",
    "interest": "Investment Return",
    "bonus": "Bonus",
    "cashback": "Bonus",
    # Expense
    "rent": "Rent",
    "house rent": "Rent",
    "pg rent": "Rent",
    "hostel": "Rent",
    "food": "Food",
    "food & dining": "Food",
    "groceries": "Food",
    "grocery": "Food",
    "dining": "Food",
    "travel": "Travel",
    "traveling": "Travel",
    "transport": "Travel",
    "cab": "Travel",
    "travel & commute": "Travel",
    "commute": "Travel",
    "bills": "Bills",
    "bill": "Bills",
    "bills & utilities": "Bills",
    "utilities": "Bills",
    "recharge": "Bills",
    "shopping": "Shopping",
    "shop": "Shopping",
    "online shopping": "Shopping",
    "education": "Education",
    "edu": "Education",
    "tuition": "Education",
    "books": "Education",
    "entertainment": "Entertainment",
    "movies": "Entertainment",
    "movie": "Entertainment",
    "fun": "Entertainment",
    "healthcare": "Healthcare",
    "health care": "Healthcare",
    "medical": "Healthcare",
    "medicines": "Healthcare",
    "medicine": "Healthcare",
    "personal care": "Personal Care",
    "gym": "Personal Care",
    "grooming": "Personal Care",
    "wellness": "Personal Care",
}

PAYMENT_SYNONYMS: dict[str, str] = {
    "upi": "UPI",
    "gpay": "UPI",
    "google pay": "UPI",
    "phonepe": "UPI",
    "paytm": "UPI",
    "credit card": "Credit Card",
    "creditcard": "Credit Card",
    "cc": "Credit Card",
    "debit card": "Debit Card",
    "debit": "Debit Card",
    "dc": "Debit Card",
    "net banking": "Net Banking",
    "netbanking": "Net Banking",
    "neft": "Net Banking",
    "imps": "Net Banking",
    "cash": "Cash",
}

# Keyword rules used to infer missing category_name from transaction description
KEYWORD_TO_CATEGORY: list[tuple[str, str]] = [
    (r"\b(salary|stipend|payroll)\b", "Salary"),
    (r"\b(freelance|tutoring|gig|invoice)\b", "Freelance"),
    (r"\b(scholarship|allowance|grant)\b", "Scholarship"),
    (r"\b(dividend|interest|mutual fund|fd)\b", "Investment Return"),
    (r"\b(bonus|cashback|reward)\b", "Bonus"),
    (r"\b(rent|pg |hostel|flat)\b", "Rent"),
    (r"\b(swiggy|zomato|dmart|blinkit|bigbasket|grocer\w*|lunch|dinner|breakfast|canteen|cafe|coffee|chai|fruits?|dairy|snacks?|supermarket)\b", "Food"),
    (r"\b(metro|uber|ola|rapido|petrol|fuel|irctc|train|bus|bmtc|volvo|cab)\b", "Travel"),
    (r"\b(bescom|electricity|broadband|airtel|jio|bill|utility|netflix|spotify|cloud|gas)\b", "Bills"),
    (r"\b(myntra|amazon|flipkart|decathlon|shoes|apparel|clothes|gift|shopping|backpack|home essentials)\b", "Shopping"),
    (r"\b(udemy|coursera|book|exam|tuition|stationery|workshop|course|semester)\b", "Education"),
    (r"\b(pvr|movie|bookmyshow|concert|bowling|gaming|comedy|hangout)\b", "Entertainment"),
    (r"\b(apollo|pharmacy|medicine|blood test|dental|doctor|insurance|eye|vitamin|first aid)\b", "Healthcare"),
    (r"\b(gym|salon|haircut|grooming|skincare|protein|laundry)\b", "Personal Care"),
]


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------
def clean_text(value: object) -> str | None:
    """Trim whitespace and collapse internal spaces; preserve nulls as None."""
    if pd.isna(value):
        return None
    text = re.sub(r"\s+", " ", str(value).strip())
    return text if text != "" and text.lower() not in {"nan", "none", "null"} else None


def parse_mixed_date(value: object) -> pd.Timestamp:
    """
    Parse dates across multiple real-world formats without silent flipping.
    Returns pd.NaT if missing or invalid (e.g., 2025-02-30).
    """
    text = clean_text(value)
    if text is None:
        return pd.NaT

    formats = [
        "%Y-%m-%d",   # 2025-03-15 (ISO)
        "%Y/%m/%d",   # 2025/03/15
        "%d/%m/%Y",   # 15/03/2025 (Indian standard DD/MM/YYYY)
        "%d-%m-%Y",   # 15-03-2025
        "%d-%b-%Y",   # 15-Mar-2025
        "%d %B %Y",   # 15 March 2025
        "%d %b %Y",   # 15 Mar 2025
        "%m-%d-%Y",   # 03-15-2025 (fallback if day > 12)
    ]
    for fmt in formats:
        try:
            return pd.Timestamp(datetime.strptime(text, fmt))
        except ValueError:
            continue
    return pd.NaT


def standardize_category(value: object) -> str | None:
    """Map messy category strings to canonical category names."""
    text = clean_text(value)
    if text is None:
        return None
    return CATEGORY_SYNONYMS.get(text.lower(), text.title())


def infer_category_from_description(description: object) -> str | None:
    """Attempt keyword-based recovery of a missing category name."""
    text = clean_text(description)
    if text is None:
        return None
    lower = text.lower()
    for pattern, canonical in KEYWORD_TO_CATEGORY:
        if re.search(pattern, lower):
            return canonical
    return None


def standardize_payment(value: object) -> str | None:
    """Normalize payment method labels and mobile wallet aliases."""
    text = clean_text(value)
    if text is None:
        return None
    return PAYMENT_SYNONYMS.get(text.lower(), text.title())


def standardize_type(value: object) -> str | None:
    """Normalize transaction_type casing."""
    text = clean_text(value)
    if text is None:
        return None
    return text.title()


def run_cleaning_pipeline() -> dict:
    """Execute full ETL pipeline and return metrics dictionary."""
    # -----------------------------------------------------------------------
    # Step 1: Load raw datasets
    # -----------------------------------------------------------------------
    raw_df = pd.read_csv(RAW_DIR / "raw_transactions.csv", dtype=str)
    users_df = pd.read_csv(RAW_DIR / "users.csv")
    categories_df = pd.read_csv(RAW_DIR / "categories.csv")
    budgets_df = pd.read_csv(RAW_DIR / "monthly_budgets.csv")

    raw_count = len(raw_df)
    metrics: dict[str, object] = {
        "run_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "raw_records": raw_count,
    }

    # Count raw missing values BEFORE any transformation
    raw_missing_by_col = raw_df.isna().sum().to_dict()
    # Also treat blank strings as missing
    for col in raw_df.columns:
        blank_cnt = int(raw_df[col].fillna("").str.strip().eq("").sum())
        raw_missing_by_col[col] = blank_cnt
    metrics["raw_missing_by_col"] = raw_missing_by_col
    metrics["total_raw_missing_cells"] = int(sum(raw_missing_by_col.values()))

    df = raw_df.copy()

    # -----------------------------------------------------------------------
    # Step 2: Standardize text fields (ID, description, type, category, payment)
    # -----------------------------------------------------------------------
    df["transaction_id"] = df["transaction_id"].map(clean_text).str.upper()
    df["user_id"] = df["user_id"].map(clean_text).str.upper()
    df["description"] = df["description"].map(clean_text)

    # Track how many category/payment/type values changed during standardization
    raw_cat_clean = df["category_name"].map(clean_text)
    df["category_name"] = df["category_name"].map(standardize_category)
    metrics["categories_standardized"] = int(
        ((raw_cat_clean.notna()) & (raw_cat_clean != df["category_name"])).sum()
    )

    raw_pay_clean = df["payment_method"].map(clean_text)
    df["payment_method"] = df["payment_method"].map(standardize_payment)
    metrics["payments_standardized"] = int(
        ((raw_pay_clean.notna()) & (raw_pay_clean != df["payment_method"])).sum()
    )

    raw_type_clean = df["transaction_type"].map(clean_text)
    df["transaction_type"] = df["transaction_type"].map(standardize_type)
    metrics["types_standardized"] = int(
        ((raw_type_clean.notna()) & (raw_type_clean != df["transaction_type"])).sum()
    )

    # -----------------------------------------------------------------------
    # Step 3: Parse & normalize mixed date formats -> ISO YYYY-MM-DD
    # -----------------------------------------------------------------------
    raw_date_str = df["transaction_date"].map(clean_text)
    iso_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    non_iso_mask = raw_date_str.notna() & (~raw_date_str.str.match(iso_pattern))
    parsed_dates = df["transaction_date"].map(parse_mixed_date)
    metrics["dates_reformatted"] = int((non_iso_mask & parsed_dates.notna()).sum())
    df["parsed_date"] = parsed_dates
    df["transaction_date"] = np.where(
        parsed_dates.notna(),
        parsed_dates.dt.strftime("%Y-%m-%d"),
        raw_date_str,
    )

    # -----------------------------------------------------------------------
    # Step 4: Parse numeric amounts safely using Pandas to_numeric
    # -----------------------------------------------------------------------
    df["numeric_amount"] = pd.to_numeric(df["amount"].map(clean_text), errors="coerce")

    # -----------------------------------------------------------------------
    # Step 5: Handle missing values (safe imputations)
    # -----------------------------------------------------------------------
    # 5a. Infer missing category_name from description keywords
    missing_cat_mask = df["category_name"].isna()
    inferred_cats = df.loc[missing_cat_mask, "description"].map(infer_category_from_description)
    df.loc[missing_cat_mask, "category_name"] = inferred_cats
    metrics["categories_inferred"] = int(inferred_cats.notna().sum())

    # 5b. Impute missing payment_method with mode ('UPI' if tied/empty)
    missing_pay_mask = df["payment_method"].isna()
    pay_mode = df["payment_method"].mode().iloc[0] if not df["payment_method"].mode().empty else "UPI"
    df.loc[missing_pay_mask, "payment_method"] = pay_mode
    metrics["payments_imputed"] = int(missing_pay_mask.sum())
    metrics["payment_imputation_value"] = pay_mode

    # 5c. Fill missing description with a clear descriptive placeholder
    missing_desc_mask = df["description"].isna()
    df.loc[missing_desc_mask, "description"] = (
        df.loc[missing_desc_mask, "category_name"].fillna("General")
        + " "
        + df.loc[missing_desc_mask, "transaction_type"].fillna("Transaction").str.lower()
        + " entry"
    )
    metrics["descriptions_imputed"] = int(missing_desc_mask.sum())

    # -----------------------------------------------------------------------
    # Step 6: Remove duplicates (exact transaction_id & composite business key)
    # -----------------------------------------------------------------------
    before_dup = len(df)
    # Sort so valid ISO-formatted original rows are preferred over duplicate copies
    df = df.sort_values(by=["transaction_id", "transaction_date"], kind="stable")

    # 6a. Exact duplicate transaction_id
    id_dup_mask = df.duplicated(subset=["transaction_id"], keep="first") & df["transaction_id"].notna()
    id_dups_removed = int(id_dup_mask.sum())
    df = df.loc[~id_dup_mask].copy()

    # 6b. Composite business-key duplicates (same user, date, description, amount, type)
    biz_key = ["user_id", "transaction_date", "description", "numeric_amount", "transaction_type"]
    biz_dup_mask = df.duplicated(subset=biz_key, keep="first")
    biz_dups_removed = int(biz_dup_mask.sum())
    df = df.loc[~biz_dup_mask].copy()

    metrics["id_duplicates_removed"] = id_dups_removed
    metrics["business_duplicates_removed"] = biz_dups_removed
    metrics["total_duplicates_removed"] = before_dup - len(df)

    # -----------------------------------------------------------------------
    # Step 7: Strict record-level validation & quarantine
    # -----------------------------------------------------------------------
    valid_user_ids = set(users_df["user_id"].astype(str).str.upper())
    cat_type_map = dict(zip(categories_df["category_name"], categories_df["transaction_type"]))
    cat_id_map = dict(zip(categories_df["category_name"], categories_df["category_id"]))
    cat_essential_map = dict(zip(categories_df["category_name"], categories_df["is_essential"]))

    rejection_reasons: list[str] = []
    for row in df.itertuples(index=False):
        reasons: list[str] = []
        if not row.transaction_id:
            reasons.append("Missing transaction_id")
        if not row.user_id or row.user_id not in valid_user_ids:
            reasons.append(f"Invalid/unknown user_id ({row.user_id})")
        if pd.isna(row.parsed_date):
            reasons.append(f"Missing or invalid date ({row.transaction_date})")
        if pd.isna(row.numeric_amount):
            reasons.append(f"Missing or non-numeric amount ({row.amount})")
        elif row.numeric_amount <= 0:
            reasons.append(f"Amount must be > 0 ({row.numeric_amount})")
        elif row.numeric_amount > MAX_VALID_AMOUNT:
            reasons.append(f"Outlier amount exceeds INR {MAX_VALID_AMOUNT:,.0f} ({row.numeric_amount:,.2f})")
        if row.transaction_type not in {"Income", "Expense"}:
            reasons.append(f"Invalid transaction_type ({row.transaction_type})")
        if not row.category_name or row.category_name not in cat_type_map:
            reasons.append(f"Unrecognized category_name ({row.category_name})")
        elif row.transaction_type in {"Income", "Expense"} and cat_type_map[row.category_name] != row.transaction_type:
            reasons.append(
                f"Category '{row.category_name}' expects '{cat_type_map[row.category_name]}' "
                f"but got '{row.transaction_type}'"
            )
        rejection_reasons.append("; ".join(reasons))

    df["rejection_reason"] = rejection_reasons
    invalid_df = df.loc[df["rejection_reason"] != ""].copy()
    valid_df = df.loc[df["rejection_reason"] == ""].copy()

    metrics["invalid_records_detected"] = len(invalid_df)
    metrics["invalid_breakdown"] = (
        invalid_df["rejection_reason"].value_counts().to_dict() if not invalid_df.empty else {}
    )

    # -----------------------------------------------------------------------
    # Step 8: Enrich valid records with relational keys & calendar attributes
    # -----------------------------------------------------------------------
    valid_df["amount"] = np.round(valid_df["numeric_amount"].astype(float), 2)
    valid_df["category_id"] = valid_df["category_name"].map(cat_id_map)
    valid_df["is_essential"] = valid_df["category_name"].map(cat_essential_map)
    valid_df["year"] = valid_df["parsed_date"].dt.year.astype(int)
    valid_df["quarter"] = "Q" + valid_df["parsed_date"].dt.quarter.astype(str)
    valid_df["month_num"] = valid_df["parsed_date"].dt.month.astype(int)
    valid_df["month_name"] = valid_df["parsed_date"].dt.strftime("%b")
    valid_df["year_month"] = valid_df["parsed_date"].dt.strftime("%Y-%m")

    # Sort chronologically and select consistent final column order
    final_cols = [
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
        "year",
        "quarter",
        "month_num",
        "month_name",
        "year_month",
    ]
    cleaned_df = (
        valid_df[final_cols]
        .sort_values(by=["transaction_date", "transaction_id"], kind="stable")
        .reset_index(drop=True)
    )

    # Verify zero nulls remain in critical cleaned fields
    assert cleaned_df.isna().sum().sum() == 0, "Unexpected null values remain in cleaned_transactions!"

    # Save quarantined invalid records
    inv_cols = [
        "transaction_id", "user_id", "transaction_date", "description",
        "category_name", "transaction_type", "amount", "payment_method", "rejection_reason",
    ]
    invalid_df[inv_cols].sort_values(by="transaction_id").to_csv(
        PROCESSED_DIR / "invalid_transactions.csv", index=False
    )

    # Save cleaned transactions & master dimension tables for SQL / Power BI
    cleaned_df.to_csv(PROCESSED_DIR / "cleaned_transactions.csv", index=False)
    users_df.to_csv(PROCESSED_DIR / "users.csv", index=False)
    categories_df.to_csv(PROCESSED_DIR / "categories.csv", index=False)
    budgets_df.to_csv(PROCESSED_DIR / "monthly_budgets.csv", index=False)

    # -----------------------------------------------------------------------
    # Step 9: Build monthly summary CSV (Income, Expense, Savings, Budget)
    # -----------------------------------------------------------------------
    monthly_pivot = (
        cleaned_df.pivot_table(
            index="year_month",
            columns="transaction_type",
            values="amount",
            aggfunc="sum",
            fill_value=0.0,
        )
        .reset_index()
    )
    monthly_pivot.columns.name = None
    monthly_pivot = monthly_pivot.rename(columns={"Income": "total_income", "Expense": "total_expenses"})
    budget_monthly = (
        budgets_df.groupby("year_month", as_index=False)["budget_amount"]
        .sum()
        .rename(columns={"budget_amount": "total_budget"})
    )
    summary_df = monthly_pivot.merge(budget_monthly, on="year_month", how="left")
    summary_df["total_income"] = summary_df["total_income"].round(2)
    summary_df["total_expenses"] = summary_df["total_expenses"].round(2)
    summary_df["total_budget"] = summary_df["total_budget"].round(2)
    summary_df["total_savings"] = (summary_df["total_income"] - summary_df["total_expenses"]).round(2)
    summary_df["savings_pct"] = np.where(
        summary_df["total_income"] > 0,
        np.round((summary_df["total_savings"] / summary_df["total_income"]) * 100, 2),
        0.0,
    )
    summary_df["remaining_budget"] = (summary_df["total_budget"] - summary_df["total_expenses"]).round(2)
    summary_df["budget_utilization_pct"] = np.where(
        summary_df["total_budget"] > 0,
        np.round((summary_df["total_expenses"] / summary_df["total_budget"]) * 100, 2),
        0.0,
    )
    summary_df.to_csv(PROCESSED_DIR / "monthly_summary.csv", index=False)

    # Record final quality metrics
    metrics["cleaned_records"] = len(cleaned_df)
    metrics["retention_pct"] = round((len(cleaned_df) / raw_count) * 100, 2)
    metrics["post_clean_nulls"] = int(cleaned_df.isna().sum().sum())
    metrics["total_income"] = round(float(cleaned_df.loc[cleaned_df["transaction_type"] == "Income", "amount"].sum()), 2)
    metrics["total_expenses"] = round(float(cleaned_df.loc[cleaned_df["transaction_type"] == "Expense", "amount"].sum()), 2)
    metrics["total_savings"] = round(metrics["total_income"] - metrics["total_expenses"], 2)
    metrics["total_budget"] = round(float(budgets_df["budget_amount"].sum()), 2)
    metrics["date_min"] = cleaned_df["transaction_date"].min()
    metrics["date_max"] = cleaned_df["transaction_date"].max()
    metrics["unique_users"] = int(cleaned_df["user_id"].nunique())
    metrics["unique_categories"] = int(cleaned_df["category_name"].nunique())

    # -----------------------------------------------------------------------
    # Step 10: Generate Data Quality Report Markdown
    # -----------------------------------------------------------------------
    write_data_quality_report(metrics)

    return metrics


def write_data_quality_report(m: dict) -> None:
    """Write reports/data_quality_report.md using verified pipeline metrics."""
    missing_rows = "\n".join(
        f"| `{col}` | {cnt} |" for col, cnt in m["raw_missing_by_col"].items()
    )
    invalid_rows = "\n".join(
        f"| {reason} | {cnt} |" for reason, cnt in m["invalid_breakdown"].items()
    )

    report = f"""# Data Quality Report

**Project:** Personal Expense Tracker and Budget Dashboard  
**Pipeline Script:** [`python/data_cleaning.py`](../python/data_cleaning.py)  
**Generated On:** `{m['run_timestamp']}`  
**Dataset Period:** `{m['date_min']}` to `{m['date_max']}`

---

## 1. Executive Summary

| Metric | Value |
| --- | ---: |
| Total raw records (`raw_transactions.csv`) | **{m['raw_records']}** |
| Exact `transaction_id` duplicates removed | {m['id_duplicates_removed']} |
| Composite business-key duplicates removed | {m['business_duplicates_removed']} |
| **Total duplicate records removed** | **{m['total_duplicates_removed']}** |
| **Invalid records detected & quarantined** | **{m['invalid_records_detected']}** |
| **Total cleaned records (`cleaned_transactions.csv`)** | **{m['cleaned_records']}** |
| Record retention rate | **{m['retention_pct']:.2f}%** |
| Residual null values in cleaned dataset | **{m['post_clean_nulls']}** |
| Active users | {m['unique_users']} |
| Standardized categories | {m['unique_categories']} |

> **Reconciliation Check:**  
> `Raw ({m['raw_records']}) - Duplicates ({m['total_duplicates_removed']}) - Invalid ({m['invalid_records_detected']}) = Cleaned ({m['cleaned_records']})`

---

## 2. Transformations & Standardization Applied

| Cleaning Operation | Records Affected | Action Taken |
| --- | ---: | --- |
| Date format normalization | {m['dates_reformatted']} | Parsed mixed formats (`DD-MMM-YYYY`, `YYYY/MM/DD`, `DD Month YYYY`, `DD/MM/YYYY`) into ISO `YYYY-MM-DD` |
| Category name standardization | {m['categories_standardized']} | Trimmed whitespace, unified casing, mapped synonyms (e.g., `groceries` -> `Food`, `cab` -> `Travel`, `medical` -> `Healthcare`) |
| Payment method standardization | {m['payments_standardized']} | Mapped wallet/card aliases (`GPay`/`PhonePe` -> `UPI`, `CREDITCARD` -> `Credit Card`, `NEFT` -> `Net Banking`) |
| Transaction type casing | {m['types_standardized']} | Standardized casing to Title Case (`Income`, `Expense`) |
| Missing category recovery | {m['categories_inferred']} | Inferred category from description keywords via regex lookup |
| Missing payment method imputation | {m['payments_imputed']} | Imputed with dataset mode (`{m['payment_imputation_value']}`) |
| Missing description imputation | {m['descriptions_imputed']} | Replaced with structured placeholder (`<Category> <type> entry`) |

---

## 3. Raw Missing Values Profile (Pre-Cleaning)

| Column | Missing / Blank Count |
| --- | ---: |
{missing_rows}

**Total missing/blank cells in raw file:** {m['total_raw_missing_cells']}  
**Total missing/blank cells after cleaning:** {m['post_clean_nulls']}

---

## 4. Invalid Records Quarantined

All invalid records were isolated into [`data/processed/invalid_transactions.csv`](../data/processed/invalid_transactions.csv) with an explicit `rejection_reason` column so no financial data is silently discarded.

| Rejection Reason | Count |
| --- | ---: |
{invalid_rows}

---

## 5. Data Validation Rules Enforced

1. **Primary Key Uniqueness:** `transaction_id` must be non-null and unique.
2. **Composite De-duplication:** No duplicate `(user_id, transaction_date, description, amount, transaction_type)` combinations.
3. **Referential Integrity:** `user_id` must exist in `users.csv`; `category_name` must map to a valid `category_id` in `categories.csv`.
4. **Temporal Validity:** `transaction_date` must parse to a real calendar date (rejects impossible dates such as `2025-02-30`).
5. **Amount Validity:** `amount` must be numeric, strictly positive (`> 0`), and `<= INR 5,00,000` to block data-entry typos.
6. **Domain Consistency:** `transaction_type` must be either `Income` or `Expense`.
7. **Category-Type Alignment:** Every transaction's `transaction_type` must match the canonical type defined in `categories.csv` (e.g., `Salary` cannot be recorded as `Expense`).

---

## 6. Post-Cleaning Financial Control Totals

| Control Metric | Value (INR) |
| --- | ---: |
| Total Verified Income | ₹{m['total_income']:,.2f} |
| Total Verified Expenses | ₹{m['total_expenses']:,.2f} |
| Net Savings (Income - Expenses) | ₹{m['total_savings']:,.2f} |
| Total Annual Budget Allocation | ₹{m['total_budget']:,.2f} |

---

## 7. Final Dataset Quality Summary

- **Completeness:** 100.0% across all 15 columns (`{m['post_clean_nulls']}` nulls).
- **Uniqueness:** 100.0% unique `transaction_id` and business-key records.
- **Validity:** 100.0% compliant with date, amount, domain, and category-type rules.
- **Referential Integrity:** 100.0% of foreign keys (`user_id`, `category_id`) match master tables.
- **Readiness:** Approved for Oracle SQL loading, JavaScript frontend seed export, and Power BI Desktop ingestion.
"""
    (REPORTS_DIR / "data_quality_report.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    result = run_cleaning_pipeline()
    print("Data cleaning pipeline completed successfully!")
    print(f"  Raw records         : {result['raw_records']}")
    print(f"  Duplicates removed  : {result['total_duplicates_removed']}")
    print(f"  Invalid quarantined : {result['invalid_records_detected']}")
    print(f"  Cleaned records     : {result['cleaned_records']}")
    print(f"  Retention rate      : {result['retention_pct']:.2f}%")
    print(f"  Total Income (INR)  : {result['total_income']:,.2f}")
    print(f"  Total Expense (INR) : {result['total_expenses']:,.2f}")
    print(f"  Total Savings (INR) : {result['total_savings']:,.2f}")
    print(f"  Report written      : {REPORTS_DIR / 'data_quality_report.md'}")
