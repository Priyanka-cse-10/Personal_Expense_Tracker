"""
generate_sample_data.py
-----------------------
Generates a realistic Indian personal finance dataset covering 12 full months
(Jan 2025 - Dec 2025) for 3 users in Indian Rupees (INR).

Outputs (saved to data/raw/):
  - users.csv
  - categories.csv
  - monthly_budgets.csv
  - raw_transactions.csv  (600+ rows with intentional data quality issues so
                           data_cleaning.py can detect, fix, and report them)

Run:
    python python/generate_sample_data.py
"""

from __future__ import annotations

import calendar
import random
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

# Fixed seeds for full reproducibility
RANDOM_SEED = 42
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Master Data: Users
# ---------------------------------------------------------------------------
USERS = [
    {
        "user_id": "USR001",
        "full_name": "Aarav Sharma",
        "email": "aarav.sharma@example.in",
        "occupation": "Final-Year Student & Intern",
        "city": "Bengaluru",
        "monthly_income_target": 28000.00,
        "currency_code": "INR",
        "created_date": "2024-12-15",
    },
    {
        "user_id": "USR002",
        "full_name": "Priya Nair",
        "email": "priya.nair@example.in",
        "occupation": "Junior Data Analyst",
        "city": "Pune",
        "monthly_income_target": 58000.00,
        "currency_code": "INR",
        "created_date": "2024-12-18",
    },
    {
        "user_id": "USR003",
        "full_name": "Rohan Verma",
        "email": "rohan.verma@example.in",
        "occupation": "Software Engineer",
        "city": "Hyderabad",
        "monthly_income_target": 72000.00,
        "currency_code": "INR",
        "created_date": "2024-12-20",
    },
]

# ---------------------------------------------------------------------------
# 2. Master Data: Categories
# ---------------------------------------------------------------------------
CATEGORIES = [
    # Income categories
    ("CAT001", "Salary", "Income", "Monthly salary or internship stipend", "Y"),
    ("CAT002", "Freelance", "Income", "Freelance gigs, tutoring, and project payouts", "N"),
    ("CAT003", "Scholarship", "Income", "Academic scholarship or family allowance", "N"),
    ("CAT004", "Investment Return", "Income", "Dividends, FD interest, and mutual fund returns", "N"),
    ("CAT005", "Bonus", "Income", "Performance bonus, festive bonus, and cashback", "N"),
    # Expense categories
    ("CAT006", "Rent", "Expense", "PG accommodation, hostel fee, or apartment rent", "Y"),
    ("CAT007", "Food", "Expense", "Groceries, mess food, restaurants, and food delivery", "Y"),
    ("CAT008", "Travel", "Expense", "Metro, bus, fuel, cab rides, and intercity trips", "Y"),
    ("CAT009", "Bills", "Expense", "Electricity, broadband, mobile recharge, and subscriptions", "Y"),
    ("CAT010", "Shopping", "Expense", "Clothing, gadgets, accessories, and online orders", "N"),
    ("CAT011", "Education", "Expense", "Tuition, online courses, books, and certification fees", "Y"),
    ("CAT012", "Entertainment", "Expense", "Movies, concerts, streaming, gaming, and outings", "N"),
    ("CAT013", "Healthcare", "Expense", "Doctor visits, medicines, lab tests, and health insurance", "Y"),
    ("CAT014", "Personal Care", "Expense", "Gym membership, grooming, and wellness expenses", "N"),
]

# Per-user base monthly expense budgets (INR)
BASE_BUDGETS = {
    "USR001": {
        "Rent": 7500, "Food": 4800, "Travel": 2000, "Bills": 1300,
        "Shopping": 2200, "Education": 2500, "Entertainment": 1200,
        "Healthcare": 900, "Personal Care": 800,
    },
    "USR002": {
        "Rent": 14000, "Food": 7200, "Travel": 3800, "Bills": 2800,
        "Shopping": 5500, "Education": 2200, "Entertainment": 2500,
        "Healthcare": 1800, "Personal Care": 1600,
    },
    "USR003": {
        "Rent": 16500, "Food": 8000, "Travel": 4200, "Bills": 3200,
        "Shopping": 6500, "Education": 2400, "Entertainment": 3000,
        "Healthcare": 2000, "Personal Care": 1800,
    },
}

USER_SALARIES = {
    "USR001": 22000,  # Internship stipend
    "USR002": 54000,  # Junior analyst salary
    "USR003": 68000,  # Software engineer salary
}

# Realistic Indian descriptions per category
DESCRIPTIONS = {
    "Salary": ["Monthly salary credit", "Company payroll credit", "Internship stipend credit"],
    "Freelance": ["Freelance Python script project", "Weekend SQL tutoring fee", "Web design gig payout", "Data cleaning freelance invoice"],
    "Scholarship": ["Merit scholarship credit", "Monthly family allowance", "Academic grant payout"],
    "Investment Return": ["FD quarterly interest", "Mutual fund dividend credit", "Savings bank interest", "Index fund redemption gain"],
    "Bonus": ["Diwali festive bonus", "Quarterly performance bonus", "Credit card cashback reward", "Referral bonus payout"],
    "Rent": ["Monthly flat rent transfer", "PG accommodation rent", "Hostel & maintenance fee"],
    "Food": ["Swiggy dinner order", "Zomato lunch combo", "DMart monthly groceries", "Blinkit fresh vegetables",
             "College canteen lunch", "Udupi breakfast", "BigBasket grocery haul", "Local supermarket snacks",
             "Chai and samosa break", "Cafe coffee with friends", "Fresh fruits and dairy"],
    "Travel": ["Metro smart card recharge", "Uber office commute", "Rapido bike taxi", "Petrol fuel refill",
               "Ola cab to railway station", "IRCTC train ticket booking", "BMTC monthly bus pass", "Intercity Volvo bus ticket"],
    "Bills": ["BESCOM electricity bill", "Airtel broadband bill", "Jio mobile recharge", "Water and gas utility bill",
              "Google One cloud storage", "Netflix & Spotify bundle", "Electricity and maintenance"],
    "Shopping": ["Myntra apparel order", "Amazon electronics accessory", "Flipkart shoes purchase", "Home essentials order",
                 "Festival clothes shopping", "Decathlon sportswear", "Backpack replacement", "Diwali gift shopping"],
    "Education": ["Udemy Data Analytics course", "Coursera monthly subscription", "Technical reference book",
                  "Oracle SQL exam fee", "Semester tuition installment", "Stationery and notebooks", "Workshop registration fee"],
    "Entertainment": ["PVR movie tickets", "BookMyShow weekend show", "Concert pass booking", "Bowling alley outing",
                      "Gaming top-up credit", "Weekend cafe hangout", "Stand-up comedy show ticket"],
    "Healthcare": ["Apollo pharmacy medicines", "Routine blood test lab", "Dental checkup visit", "Doctor consultation fee",
                   "Health insurance premium", "Eye checkup and glasses", "First aid and vitamins"],
    "Personal Care": ["Monthly gym membership", "Salon haircut and grooming", "Skincare essentials", "Protein supplement tub",
                      "Laundry and dry cleaning"],
}

PAYMENT_WEIGHTS = {
    "Rent": [("Net Banking", 0.55), ("UPI", 0.45)],
    "Salary": [("Net Banking", 1.0)],
    "Freelance": [("Net Banking", 0.50), ("UPI", 0.50)],
    "Scholarship": [("Net Banking", 0.85), ("UPI", 0.15)],
    "Investment Return": [("Net Banking", 1.0)],
    "Bonus": [("Net Banking", 0.80), ("UPI", 0.20)],
    "Food": [("UPI", 0.65), ("Credit Card", 0.15), ("Cash", 0.12), ("Debit Card", 0.08)],
    "Travel": [("UPI", 0.55), ("Credit Card", 0.20), ("Debit Card", 0.15), ("Cash", 0.10)],
    "Bills": [("UPI", 0.50), ("Net Banking", 0.25), ("Credit Card", 0.25)],
    "Shopping": [("Credit Card", 0.40), ("UPI", 0.35), ("Debit Card", 0.25)],
    "Education": [("Debit Card", 0.35), ("Net Banking", 0.30), ("UPI", 0.25), ("Credit Card", 0.10)],
    "Entertainment": [("UPI", 0.50), ("Credit Card", 0.35), ("Cash", 0.15)],
    "Healthcare": [("UPI", 0.45), ("Debit Card", 0.25), ("Credit Card", 0.20), ("Cash", 0.10)],
    "Personal Care": [("UPI", 0.55), ("Cash", 0.25), ("Debit Card", 0.20)],
}


def pick_payment(category: str) -> str:
    options, weights = zip(*PAYMENT_WEIGHTS[category])
    return random.choices(options, weights=weights, k=1)[0]


def random_day_in_month(year: int, month: int, low: int = 1, high: int | None = None) -> date:
    last_day = calendar.monthrange(year, month)[1]
    upper = min(high, last_day) if high else last_day
    return date(year, month, random.randint(low, upper))


def generate_clean_records() -> list[dict]:
    """Generate ~565 clean, realistic transactions across Jan–Dec 2025."""
    rows: list[dict] = []
    txn_counter = 1

    def add_txn(user_id: str, txn_date: date, desc: str, cat: str, txn_type: str, amount: float, pay: str | None = None):
        nonlocal txn_counter
        rows.append({
            "transaction_id": f"TXN{txn_counter:04d}",
            "user_id": user_id,
            "transaction_date": txn_date.strftime("%Y-%m-%d"),
            "description": desc,
            "category_name": cat,
            "transaction_type": txn_type,
            "amount": round(float(amount), 2),
            "payment_method": pay if pay else pick_payment(cat),
        })
        txn_counter += 1

    for month in range(1, 13):
        # Seasonal multipliers to create rich analytical patterns
        shopping_mult = 1.85 if month in (10, 11) else (1.25 if month == 12 else (0.90 if month in (2, 4) else 1.0))
        travel_mult = 1.65 if month in (5, 12) else (1.20 if month in (3, 10) else 0.95)
        food_mult = 1.20 if month in (10, 11, 12) else (1.05 if month in (5, 8) else 1.0)
        edu_spike = month in (1, 7)

        for user in USERS:
            uid = user["user_id"]
            scale = {"USR001": 0.55, "USR002": 1.00, "USR003": 1.18}[uid]

            # --- INCOME ---
            # 1. Fixed monthly salary / stipend
            sal = USER_SALARIES[uid] + random.choice([0, 0, 0, 1500]) if uid == "USR001" else USER_SALARIES[uid]
            sal_desc = "Internship stipend credit" if uid == "USR001" else "Monthly salary credit"
            add_txn(uid, random_day_in_month(2025, month, 1, 3), sal_desc, "Salary", "Income", sal, "Net Banking")

            # 2. Student scholarship/allowance or occasional freelance income
            if uid == "USR001" and month in (1, 3, 5, 7, 9, 11):
                add_txn(uid, random_day_in_month(2025, month, 6, 12), "Monthly family allowance", "Scholarship", "Income", 6000.00, "Net Banking")
            if random.random() < (0.50 if uid == "USR001" else 0.35):
                freelance_amt = round(random.uniform(3500, 12000) * scale, -1)
                add_txn(uid, random_day_in_month(2025, month, 12, 26), random.choice(DESCRIPTIONS["Freelance"]), "Freelance", "Income", freelance_amt)

            # 3. Investment returns quarterly
            if month in (3, 6, 9, 12) and uid in ("USR002", "USR003"):
                inv_amt = round(random.uniform(1200, 4800) * scale, 2)
                add_txn(uid, random_day_in_month(2025, month, 20, 28), random.choice(DESCRIPTIONS["Investment Return"]), "Investment Return", "Income", inv_amt)

            # 4. Festive / Performance bonus
            if month in (10, 12) and uid in ("USR002", "USR003"):
                bonus_amt = 12000 if (month == 10 and uid == "USR002") else (18000 if month == 10 else random.choice([8000, 10000]))
                add_txn(uid, random_day_in_month(2025, month, 22, 28), "Diwali festive bonus" if month == 10 else "Quarterly performance bonus", "Bonus", "Income", bonus_amt)

            # --- EXPENSES ---
            # Rent (every month)
            rent_amt = BASE_BUDGETS[uid]["Rent"]
            rent_desc = "PG accommodation rent" if uid == "USR001" else "Monthly flat rent transfer"
            add_txn(uid, random_day_in_month(2025, month, 1, 5), rent_desc, "Rent", "Expense", rent_amt)

            # Bills (1-2 per month)
            n_bills = 2 if month % 2 == 0 else 1
            for _ in range(n_bills):
                bill_base = random.uniform(750, 1750) * scale
                if month in (4, 5, 6):  # higher AC electricity bills in summer
                    bill_base *= 1.30
                add_txn(uid, random_day_in_month(2025, month, 5, 22), random.choice(DESCRIPTIONS["Bills"]), "Bills", "Expense", round(bill_base, 2))

            # Food (4-5 per month per user -> major expense driver)
            n_food = random.randint(4, 5)
            for _ in range(n_food):
                amt = random.uniform(450, 1950) * scale * food_mult
                add_txn(uid, random_day_in_month(2025, month), random.choice(DESCRIPTIONS["Food"]), "Food", "Expense", round(amt, 2))

            # Travel (2-3 per month)
            n_travel = 3 if month in (5, 10, 12) else 2
            for _ in range(n_travel):
                amt = random.uniform(550, 2100) * scale * travel_mult
                add_txn(uid, random_day_in_month(2025, month), random.choice(DESCRIPTIONS["Travel"]), "Travel", "Expense", round(amt, 2))

            # Shopping (1-2 per month; higher in Oct/Nov festive season)
            n_shop = 2 if month in (10, 11, 12) else 1
            for _ in range(n_shop):
                amt = random.uniform(1600, 4800) * scale * shopping_mult
                add_txn(uid, random_day_in_month(2025, month), random.choice(DESCRIPTIONS["Shopping"]), "Shopping", "Expense", round(amt, 2))

            # Education (higher for student & semester months Jan/Jul)
            if edu_spike or random.random() < (0.75 if uid == "USR001" else 0.45):
                amt = random.uniform(1400, 4200) * (1.2 if uid == "USR001" else 0.8) * (1.45 if edu_spike else 1.0)
                add_txn(uid, random_day_in_month(2025, month, 4, 24), random.choice(DESCRIPTIONS["Education"]), "Education", "Expense", round(amt, 2))

            # Entertainment (1-2 per month)
            if random.random() < 0.85:
                amt = random.uniform(550, 2100) * scale * (1.25 if month in (10, 12) else 1.0)
                add_txn(uid, random_day_in_month(2025, month), random.choice(DESCRIPTIONS["Entertainment"]), "Entertainment", "Expense", round(amt, 2))

            # Healthcare (periodic + spike in August monsoon)
            if month == 8 or random.random() < 0.45:
                amt = random.uniform(700, 2900) * scale * (1.45 if month == 8 else 1.0)
                add_txn(uid, random_day_in_month(2025, month), random.choice(DESCRIPTIONS["Healthcare"]), "Healthcare", "Expense", round(amt, 2))

            # Personal Care (occasional)
            if random.random() < 0.65:
                amt = random.uniform(600, 1600) * scale
                add_txn(uid, random_day_in_month(2025, month), random.choice(DESCRIPTIONS["Personal Care"]), "Personal Care", "Expense", round(amt, 2))

    return rows


def generate_monthly_budgets() -> list[dict]:
    """Generate monthly category-level budgets for each user for all 12 months of 2025."""
    cat_id_map = {name: cid for cid, name, ctype, _, _ in CATEGORIES if ctype == "Expense"}
    budgets: list[dict] = []
    idx = 1
    for month in range(1, 13):
        ym = f"2025-{month:02d}"
        for user in USERS:
            uid = user["user_id"]
            for cat_name, base_amt in BASE_BUDGETS[uid].items():
                # Slight festive budget bump in Oct-Nov for Shopping
                amt = float(base_amt)
                note = "Standard monthly budget allocation"
                if cat_name == "Shopping" and month in (10, 11):
                    amt = round(amt * 1.25, -2)
                    note = "Festive season shopping allocation"
                elif cat_name == "Travel" and month in (5, 12):
                    amt = round(amt * 1.20, -2)
                    note = "Holiday travel budget adjustment"
                elif cat_name == "Education" and month in (1, 7):
                    amt = round(amt * 1.25, -2)
                    note = "Semester fee / course budget adjustment"
                budgets.append({
                    "budget_id": f"BGT{idx:04d}",
                    "user_id": uid,
                    "category_id": cat_id_map[cat_name],
                    "budget_year": 2025,
                    "budget_month": month,
                    "year_month": ym,
                    "budget_amount": round(amt, 2),
                    "notes": note,
                })
                idx += 1
    return budgets


def inject_data_quality_issues(clean_rows: list[dict]) -> pd.DataFrame:
    """Inject realistic messiness into a copy of the dataset to test cleaning."""
    df = pd.DataFrame(clean_rows).astype(object)

    # 1. Mixed unambiguous date formats (28 rows)
    date_indices = random.sample(range(len(df)), 28)
    for i, idx in enumerate(date_indices):
        d = pd.to_datetime(df.loc[idx, "transaction_date"])
        fmt_choice = i % 4
        if fmt_choice == 0:
            df.loc[idx, "transaction_date"] = d.strftime("%d-%b-%Y")    # 15-Mar-2025
        elif fmt_choice == 1:
            df.loc[idx, "transaction_date"] = d.strftime("%Y/%m/%d")    # 2025/03/15
        elif fmt_choice == 2:
            df.loc[idx, "transaction_date"] = d.strftime("%d %B %Y")    # 15 March 2025
        else:
            df.loc[idx, "transaction_date"] = d.strftime("%d/%m/%Y")    # 15/03/2025

    # 2. Messy category names / casing / whitespace (42 rows)
    messy_cat_map = {
        "Food": ["food ", "FOOD", "Food & Dining", "groceries"],
        "Travel": ["traveling", "TRANSPORT", " cab ", "Travel & Commute"],
        "Shopping": ["shop", "SHOPPING ", "online shopping"],
        "Bills": ["bill", "BILLS & UTILITIES", "utilities"],
        "Education": ["edu", "EDUCATION ", "tuition"],
        "Entertainment": ["ENTERTAINMENT", "movies", " fun"],
        "Healthcare": ["medical", "HEALTH CARE", "medicines"],
        "Personal Care": ["personal care", "gym", "GROOMING"],
        "Rent": ["rent ", "RENT", "House Rent"],
        "Salary": ["salary ", "SALARY", "stipend"],
        "Freelance": ["freelancing", "FREELANCE"],
    }
    remaining = [i for i in range(len(df)) if df.loc[i, "category_name"] in messy_cat_map]
    for idx in random.sample(remaining, 42):
        orig = df.loc[idx, "category_name"]
        df.loc[idx, "category_name"] = random.choice(messy_cat_map[orig])

    # 3. Messy transaction_type & payment_method casing/aliases (26 rows)
    pay_aliases = {
        "UPI": ["upi", "UPI ", "GPay", "PhonePe"],
        "Credit Card": ["credit card", "CREDITCARD", "cc"],
        "Debit Card": ["debit card", "DEBIT", "Debit"],
        "Net Banking": ["netbanking", "NET BANKING", "NEFT"],
        "Cash": ["cash ", "CASH"],
    }
    for idx in random.sample(range(len(df)), 26):
        df.loc[idx, "transaction_type"] = df.loc[idx, "transaction_type"].lower() if idx % 2 == 0 else df.loc[idx, "transaction_type"].upper()
        pm = df.loc[idx, "payment_method"]
        if pm in pay_aliases:
            df.loc[idx, "payment_method"] = random.choice(pay_aliases[pm])

    # 4. Recoverable missing values (18 rows)
    # 6 missing payment_method, 6 missing description, 6 missing category_name (inferable from description!)
    miss_indices = random.sample(range(len(df)), 18)
    for idx in miss_indices[:6]:
        df.loc[idx, "payment_method"] = np.nan
    for idx in miss_indices[6:12]:
        df.loc[idx, "description"] = np.nan
    for idx in miss_indices[12:18]:
        # Make sure description has an unmistakable keyword for recovery
        cat = df.loc[idx, "category_name"]
        if cat in ("Food", "Travel", "Bills", "Shopping", "Education", "Healthcare", "Rent", "Salary"):
            df.loc[idx, "category_name"] = np.nan

    # 5. Append 18 exact / near duplicate rows
    dup_samples = df.sample(n=18, random_state=RANDOM_SEED).copy()
    # Make 6 of them have a different TXN ID but identical business key (composite duplicate)
    dup_samples = dup_samples.reset_index(drop=True)
    for i in range(6):
        dup_samples.loc[i, "transaction_id"] = f"TXN99{i + 10:02d}"

    # 6. Append 16 genuinely invalid records that must be quarantined
    invalid_rows = [
        {"transaction_id": "TXN8001", "user_id": "USR001", "transaction_date": "2025-03-14", "description": "Corrupted negative food bill", "category_name": "Food", "transaction_type": "Expense", "amount": -450.00, "payment_method": "UPI"},
        {"transaction_id": "TXN8002", "user_id": "USR002", "transaction_date": "2025-04-02", "description": "Zero amount entry", "category_name": "Travel", "transaction_type": "Expense", "amount": 0.00, "payment_method": "Cash"},
        {"transaction_id": "TXN8003", "user_id": "USR003", "transaction_date": "2025-05-19", "description": "Non-numeric amount error", "category_name": "Shopping", "transaction_type": "Expense", "amount": "N/A", "payment_method": "Credit Card"},
        {"transaction_id": "TXN8004", "user_id": "USR001", "transaction_date": "2025-02-30", "description": "Impossible calendar date", "category_name": "Food", "transaction_type": "Expense", "amount": 320.00, "payment_method": "UPI"},
        {"transaction_id": "TXN8005", "user_id": "USR002", "transaction_date": "not-a-date", "description": "Unparseable date string", "category_name": "Bills", "transaction_type": "Expense", "amount": 1200.00, "payment_method": "Net Banking"},
        {"transaction_id": "TXN8006", "user_id": "USR999", "transaction_date": "2025-06-11", "description": "Unknown user account", "category_name": "Food", "transaction_type": "Expense", "amount": 650.00, "payment_method": "UPI"},
        {"transaction_id": "TXN8007", "user_id": "USR003", "transaction_date": "2025-07-08", "description": "Invalid transaction type", "category_name": "Shopping", "transaction_type": "Refund", "amount": 1500.00, "payment_method": "Credit Card"},
        {"transaction_id": "TXN8008", "user_id": "USR001", "transaction_date": "2025-08-21", "description": "Missing amount field", "category_name": "Education", "transaction_type": "Expense", "amount": np.nan, "payment_method": "Debit Card"},
        {"transaction_id": "TXN8009", "user_id": "USR002", "transaction_date": np.nan, "description": "Missing transaction date", "category_name": "Healthcare", "transaction_type": "Expense", "amount": 980.00, "payment_method": "UPI"},
        {"transaction_id": "TXN8010", "user_id": "USR003", "transaction_date": "2025-09-15", "description": "Salary tagged as Expense", "category_name": "Salary", "transaction_type": "Expense", "amount": 68000.00, "payment_method": "Net Banking"},
        {"transaction_id": "TXN8011", "user_id": "USR001", "transaction_date": "2025-10-05", "description": "Food tagged as Income", "category_name": "Food", "transaction_type": "Income", "amount": 540.00, "payment_method": "UPI"},
        {"transaction_id": "TXN8012", "user_id": "USR002", "transaction_date": "2025-11-12", "description": "Extreme typo amount outlier", "category_name": "Food", "transaction_type": "Expense", "amount": 9500000.00, "payment_method": "UPI"},
        {"transaction_id": "TXN8013", "user_id": "USR001", "transaction_date": "2025-01-22", "description": "Negative salary entry", "category_name": "Salary", "transaction_type": "Income", "amount": -22000.00, "payment_method": "Net Banking"},
        {"transaction_id": "TXN8014", "user_id": "USR003", "transaction_date": "2025-06-29", "description": "Blank amount text", "category_name": "Travel", "transaction_type": "Expense", "amount": "abc", "payment_method": "Cash"},
        {"transaction_id": "TXN8015", "user_id": "USR002", "transaction_date": "2025-12-03", "description": "Unrecognized category", "category_name": "Crypto Gamble", "transaction_type": "Expense", "amount": 4000.00, "payment_method": "UPI"},
        {"transaction_id": "TXN8016", "user_id": "USR888", "transaction_date": "2025-04-17", "description": "Orphan user ID record", "category_name": "Bills", "transaction_type": "Expense", "amount": 890.00, "payment_method": "Net Banking"},
    ]

    combined = pd.concat([df, dup_samples, pd.DataFrame(invalid_rows)], ignore_index=True)
    # Shuffle slightly while keeping reproducibility
    combined = combined.sample(frac=1.0, random_state=RANDOM_SEED).reset_index(drop=True)
    return combined


def main() -> None:
    users_df = pd.DataFrame(USERS)
    categories_df = pd.DataFrame(
        CATEGORIES,
        columns=["category_id", "category_name", "transaction_type", "description", "is_essential"],
    )
    budgets_df = pd.DataFrame(generate_monthly_budgets())
    clean_rows = generate_clean_records()
    raw_txn_df = inject_data_quality_issues(clean_rows)

    users_df.to_csv(RAW_DIR / "users.csv", index=False)
    categories_df.to_csv(RAW_DIR / "categories.csv", index=False)
    budgets_df.to_csv(RAW_DIR / "monthly_budgets.csv", index=False)
    raw_txn_df.to_csv(RAW_DIR / "raw_transactions.csv", index=False)

    print(f"Generated raw data in: {RAW_DIR}")
    print(f"  users.csv            : {len(users_df)} rows")
    print(f"  categories.csv       : {len(categories_df)} rows")
    print(f"  monthly_budgets.csv  : {len(budgets_df)} rows")
    print(f"  raw_transactions.csv : {len(raw_txn_df)} rows (clean base: {len(clean_rows)})")


if __name__ == "__main__":
    main()
