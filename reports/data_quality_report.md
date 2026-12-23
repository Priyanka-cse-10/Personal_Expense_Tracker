# Data Quality Report

**Project:** Personal Expense Tracker and Budget Dashboard  
**Pipeline Script:** [`python/data_cleaning.py`](../python/data_cleaning.py)  
**Generated On:** `2026-12-24 01:06:04`  
**Dataset Period:** `2025-01-01` to `2025-12-31`

---

## 1. Executive Summary

| Metric | Value |
| --- | ---: |
| Total raw records (`raw_transactions.csv`) | **591** |
| Exact `transaction_id` duplicates removed | 12 |
| Composite business-key duplicates removed | 6 |
| **Total duplicate records removed** | **18** |
| **Invalid records detected & quarantined** | **16** |
| **Total cleaned records (`cleaned_transactions.csv`)** | **557** |
| Record retention rate | **94.25%** |
| Residual null values in cleaned dataset | **0** |
| Active users | 3 |
| Standardized categories | 14 |

> **Reconciliation Check:**  
> `Raw (591) - Duplicates (18) - Invalid (16) = Cleaned (557)`

---

## 2. Transformations & Standardization Applied

| Cleaning Operation | Records Affected | Action Taken |
| --- | ---: | --- |
| Date format normalization | 29 | Parsed mixed formats (`DD-MMM-YYYY`, `YYYY/MM/DD`, `DD Month YYYY`, `DD/MM/YYYY`) into ISO `YYYY-MM-DD` |
| Category name standardization | 42 | Trimmed whitespace, unified casing, mapped synonyms (e.g., `groceries` -> `Food`, `cab` -> `Travel`, `medical` -> `Healthcare`) |
| Payment method standardization | 25 | Mapped wallet/card aliases (`GPay`/`PhonePe` -> `UPI`, `CREDITCARD` -> `Credit Card`, `NEFT` -> `Net Banking`) |
| Transaction type casing | 26 | Standardized casing to Title Case (`Income`, `Expense`) |
| Missing category recovery | 3 | Inferred category from description keywords via regex lookup |
| Missing payment method imputation | 6 | Imputed with dataset mode (`UPI`) |
| Missing description imputation | 6 | Replaced with structured placeholder (`<Category> <type> entry`) |

---

## 3. Raw Missing Values Profile (Pre-Cleaning)

| Column | Missing / Blank Count |
| --- | ---: |
| `transaction_id` | 0 |
| `user_id` | 0 |
| `transaction_date` | 1 |
| `description` | 6 |
| `category_name` | 3 |
| `transaction_type` | 0 |
| `amount` | 2 |
| `payment_method` | 6 |

**Total missing/blank cells in raw file:** 18  
**Total missing/blank cells after cleaning:** 0

---

## 4. Invalid Records Quarantined

All invalid records were isolated into [`data/processed/invalid_transactions.csv`](../data/processed/invalid_transactions.csv) with an explicit `rejection_reason` column so no financial data is silently discarded.

| Rejection Reason | Count |
| --- | ---: |
| Missing or non-numeric amount (nan) | 2 |
| Amount must be > 0 (-450.0) | 1 |
| Amount must be > 0 (0.0) | 1 |
| Missing or invalid date (2025-02-30) | 1 |
| Missing or invalid date (not-a-date) | 1 |
| Invalid/unknown user_id (USR999) | 1 |
| Invalid transaction_type (Refund) | 1 |
| Missing or invalid date (nan) | 1 |
| Category 'Salary' expects 'Income' but got 'Expense' | 1 |
| Category 'Food' expects 'Expense' but got 'Income' | 1 |
| Outlier amount exceeds INR 500,000 (9,500,000.00) | 1 |
| Amount must be > 0 (-22000.0) | 1 |
| Missing or non-numeric amount (abc) | 1 |
| Unrecognized category_name (Crypto Gamble) | 1 |
| Invalid/unknown user_id (USR888) | 1 |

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
| Total Verified Income | ₹1,957,902.60 |
| Total Verified Expenses | ₹1,149,355.29 |
| Net Savings (Income - Expenses) | ₹808,547.31 |
| Total Annual Budget Allocation | ₹1,361,200.00 |

---

## 7. Final Dataset Quality Summary

- **Completeness:** 100.0% across all 15 columns (`0` nulls).
- **Uniqueness:** 100.0% unique `transaction_id` and business-key records.
- **Validity:** 100.0% compliant with date, amount, domain, and category-type rules.
- **Referential Integrity:** 100.0% of foreign keys (`user_id`, `category_id`) match master tables.
- **Readiness:** Approved for Oracle SQL loading, JavaScript frontend seed export, and Power BI Desktop ingestion.
