
import os
import numpy as np
import pandas as pd

# WORKORA TASK 1: DATA CLEANING & STRUCTURAL VALIDATION

BASE = "Task-1-Data-Cleaning"
RAW_FILE = os.path.join(BASE, "data", "zephyrlink_customers_raw.csv")
OUTPUT_DIR = os.path.join(BASE, "reports")

os.makedirs(OUTPUT_DIR, exist_ok=True)

CLEAN_FILE = os.path.join(
    BASE, "data", "zephyrlink_customers_cleaned.csv"
)

# 1. LOAD ORIGINAL DATASET

raw = pd.read_csv(
    RAW_FILE,
    dtype=str,
    keep_default_na=False
)

raw_rows = len(raw)

NEW_NAMES = {
    "Customer ID": "CustomerID",
    "signup_date": "SignupDate",
    "City ": "City",
    "STATE": "State",
    "gender": "Gender",
    "Age Band": "AgeBand",
    "plan": "Plan",
    "Contract Type": "ContractType",
    "payment_method": "PaymentMethod",
    "Paperless Billing": "PaperlessBilling",
    "Monthly Charges": "MonthlyChargeINR",
    "TotalCharges": "TotalChargesINR",
    "tenure (months)": "TenureMonths",
    "Support Tickets (90d)": "SupportTickets90d",
    "Avg Monthly Data GB": "AvgMonthlyDataGB",
    "Streaming Add-on": "StreamingAddOn",
    "Churn": "Churned",
    "Churn Date": "ChurnDate"
}

df = raw.rename(columns=NEW_NAMES).copy()

for col in df.columns:
    df[col] = df[col].astype(str).str.strip()

# 2. REMOVE EXACT DUPLICATES

exact_before = len(df)

df = df.drop_duplicates().copy()

exact_removed = exact_before - len(df)

# 3. STANDARDIZE CONTRACT TYPES

CONTRACT = {
    "month-to-month": "Month-to-month",
    "monthly": "Month-to-month",
    "month to month": "Month-to-month",
    "one year": "One year",
    "1 year": "One year",
    "two year": "Two year",
    "2 yr": "Two year"
}

df["ContractType"] = (
    df["ContractType"]
    .str.lower()
    .map(CONTRACT)
    .fillna(df["ContractType"])
)

PRICE = {
    "Basic 40": 499,
    "Standard 100": 699,
    "Standard 150 + OTT": 899,
    "Premium 300": 1099,
    "Premium 500 + OTT": 1399,
    "Ultra 1 Gbps": 1999
}

def money_to_number(series):
    text = (
        series.astype(str)
        .str.replace("Rs.", "", regex=False)
        .str.replace("INR", "", regex=False)
        .str.strip()
    )

    text = text.replace({
        "": np.nan,
        "NA": np.nan,
        "na": np.nan
    })

    return pd.to_numeric(text, errors="coerce")


df["_charge_evidence"] = money_to_number(
    df["MonthlyChargeINR"]
)

# 4. RESOLVE REPEATED CUSTOMER IDS

duplicate_decisions = []

repeated_ids = (
    df.loc[
        df["CustomerID"].duplicated(keep=False),
        "CustomerID"
    ]
    .drop_duplicates()
    .tolist()
)

rows_to_drop = []

for cid in repeated_ids:

    group = df[df["CustomerID"] == cid]

    plausible = []

    for idx, row in group.iterrows():

        plan_price = PRICE.get(row["Plan"])
        charge = row["_charge_evidence"]

        if plan_price is None or pd.isna(charge):
            continue

        extra = (
            149
            if row["StreamingAddOn"].upper()
            in {"Y", "YES", "1"}
            and "OTT" not in row["Plan"]
            else 0
        )

        base = plan_price + extra

        contract = row["ContractType"]

        if contract == "Month-to-month":
            allowed = [base]

        elif contract in {"One year", "Two year"}:
            allowed = [base - 50, base - 100]

        else:
            allowed = [base, base - 50, base - 100]

        if any(
            abs(float(charge) - value) <= 1
            for value in allowed
        ):
            plausible.append(idx)

    if len(plausible) == 1:

        keep_idx = plausible[0]

        reason = (
            "Selected the only record consistent with "
            "plan price, streaming add-on and contract discount."
        )

    else:

        keep_idx = group.index[0]

        reason = (
            "Evidence inconclusive; retained first record "
            "as instructed by the cleaning guide."
        )

    for idx in group.index:

        if idx != keep_idx:
            rows_to_drop.append(idx)

    duplicate_decisions.append({
        "CustomerID": cid,
        "RowsReviewed": len(group),
        "KeptOriginalRowIndex": keep_idx,
        "DroppedOriginalRowIndexes": ",".join(
            str(i)
            for i in group.index
            if i != keep_idx
        ),
        "Reason": reason
    })

conflict_removed = len(rows_to_drop)

df = df.drop(index=rows_to_drop).copy()

df = df.drop(
    columns=["_charge_evidence"]
)

# 5. PARSE DATES

FORMATS = [
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%b %d, %Y",
    "%d-%m-%Y"
]

def parse_date(value):

    value = str(value).strip()

    if value in {"", "NA", "na", "NaN", "nan"}:
        return pd.NaT

    for fmt in FORMATS:

        try:
            return pd.Timestamp(
                pd.to_datetime(
                    value,
                    format=fmt,
                    errors="raise"
                )
            )

        except (ValueError, TypeError):
            pass

    return pd.NaT


for col in ["SignupDate", "ChurnDate"]:

    df[col] = df[col].apply(parse_date)

# 6. STANDARDIZE CATEGORIES

YES_NO = {
    "yes": "Yes",
    "no": "No",
    "y": "Yes",
    "n": "No",
    "1": "Yes",
    "0": "No"
}

for col in [
    "Churned",
    "StreamingAddOn",
    "PaperlessBilling"
]:

    df[col] = (
        df[col]
        .str.lower()
        .map(YES_NO)
    )


df["Gender"] = (
    df["Gender"]
    .str.lower()
    .replace({
        "f": "female",
        "m": "male"
    })
    .map({
        "female": "Female",
        "male": "Male",
        "": np.nan
    })
)

# Standardize city names

df["City"] = (
    df["City"]
    .str.strip()
    .str.title()
    .replace({
        "Bangalore": "Bengaluru",
        "Calcutta": "Kolkata",
        "Gurgaon": "Gurugram",
        "Cochin": "Kochi",
        "Mangalore": "Mangaluru",
        "Mysore": "Mysuru",
        "Trivandrum": "Thiruvananthapuram",
        "Vizag": "Visakhapatnam"
    })
)

# Standardize state abbreviations

df["State"] = df["State"].replace({
    "MH": "Maharashtra",
    "KA": "Karnataka",
    "KL": "Kerala",
    "GJ": "Gujarat",
    "HR": "Haryana",
    "DL": "Delhi",
    "TN": "Tamil Nadu",
    "TS": "Telangana",
    "UP": "Uttar Pradesh",
    "WB": "West Bengal"
})

# Standardize payment methods

df["PaymentMethod"] = (
    df["PaymentMethod"]
    .str.strip()
    .str.lower()
    .replace({
        "netbanking": "net banking",
        "upi autopay": "upi autopay",
        "credit card": "credit card",
        "cash": "cash at store"
    })
    .map({
        "upi autopay": "UPI AutoPay",
        "credit card": "Credit card",
        "net banking": "Net banking",
        "cash at store": "Cash at store"
    })
)

# 7. CONVERT NUMERIC COLUMNS

df["MonthlyChargeINR"] = money_to_number(
    df["MonthlyChargeINR"]
)

df["TotalChargesINR"] = money_to_number(
    df["TotalChargesINR"]
)

for col in [
    "TenureMonths",
    "SupportTickets90d",
    "AvgMonthlyDataGB"
]:

    df[col] = pd.to_numeric(
        df[col].replace({
            "": np.nan,
            "NA": np.nan
        }),
        errors="coerce"
    )

# 8. CORRECT MONTHLY CHARGE VALUES

for idx, row in df.iterrows():

    plan_price = PRICE.get(row["Plan"])
    charge = row["MonthlyChargeINR"]

    if (
        plan_price is not None
        and pd.notna(charge)
        and charge > 2148
    ):

        extra = (
            149
            if row["StreamingAddOn"] == "Yes"
            and "OTT" not in row["Plan"]
            else 0
        )

        base = plan_price + extra

        candidates = [
            base,
            base - 50,
            base - 100
        ]

        if any(
            abs(charge / 100 - candidate) <= 1
            for candidate in candidates
        ):

            df.at[idx, "MonthlyChargeINR"] = (
                charge / 100
            )

# 9. VALIDATE TENURE

EXPORT_DATE = pd.Timestamp("2026-11-30")

start = df["SignupDate"]

end = df["ChurnDate"].fillna(EXPORT_DATE)

calculated_tenure = (
    (end.dt.year - start.dt.year) * 12
    + (end.dt.month - start.dt.month)
    - (end.dt.day < start.dt.day).astype("Int64")
)

invalid_tenure = (
    ~df["TenureMonths"].between(0, 47)
    | df["TenureMonths"].isna()
)

df["TenureFilled"] = np.where(
    invalid_tenure,
    "Yes",
    "No"
)

can_recalculate = (
    invalid_tenure
    & start.notna()
    & end.notna()
)

df.loc[
    can_recalculate,
    "TenureMonths"
] = calculated_tenure[can_recalculate]

still_bad_tenure = (
    ~df["TenureMonths"].between(0, 47)
)

df.loc[
    still_bad_tenure,
    "TenureMonths"
] = np.nan

# 10. HANDLE MISSING TOTAL CHARGES

not_yet_billed = (
    df["TenureMonths"].eq(0)
    & df["TotalChargesINR"].isna()
)

df.loc[
    not_yet_billed,
    "TotalChargesINR"
] = 0

# 11. INFER MISSING MONTHLY CHARGES

def possible_monthly_charges(row):

    price = PRICE.get(row["Plan"])

    if price is None:
        return []

    extra = (
        149
        if row["StreamingAddOn"] == "Yes"
        and "OTT" not in row["Plan"]
        else 0
    )

    base = price + extra

    if row["ContractType"] == "Month-to-month":
        discounts = [0]

    else:
        discounts = [0, 50, 100]

    return sorted(
        base - discount
        for discount in discounts
    )


def infer_charge(row):

    options = possible_monthly_charges(row)

    if (
        not options
        or pd.isna(row["TotalChargesINR"])
        or pd.isna(row["TenureMonths"])
        or row["TenureMonths"] <= 0
    ):
        return np.nan

    estimate = (
        row["TotalChargesINR"]
        / row["TenureMonths"]
    )

    return next(
        (
            value for value in options
            if value >= estimate - 0.5
        ),
        options[-1]
    )


usable = (
    df["TotalChargesINR"].notna()
    & df["TenureMonths"].gt(0)
)

known = (
    usable
    & df["MonthlyChargeINR"].notna()
)

if known.any():

    test_values = df.loc[known].apply(
        infer_charge,
        axis=1
    )

    agreement = (
        test_values.round(2)
        == df.loc[
            known,
            "MonthlyChargeINR"
        ].round(2)
    ).mean()

else:
    agreement = np.nan


missing_charge = (
    df["MonthlyChargeINR"].isna()
)

fill_from_total = (
    missing_charge & usable
)

df.loc[
    fill_from_total,
    "MonthlyChargeINR"
] = df.loc[
    fill_from_total
].apply(
    infer_charge,
    axis=1
)

zero_tenure_monthly = (
    df["TenureMonths"].eq(0)
    & df["MonthlyChargeINR"].isna()
    & df["ContractType"].eq("Month-to-month")
)

for idx in df.index[zero_tenure_monthly]:

    price = PRICE.get(df.at[idx, "Plan"])

    if price is not None:

        extra = (
            149
            if df.at[idx, "StreamingAddOn"] == "Yes"
            and "OTT" not in df.at[idx, "Plan"]
            else 0
        )

        df.at[idx, "MonthlyChargeINR"] = (
            price + extra
        )

df["MonthlyChargeFilled"] = np.where(
    missing_charge
    & df["MonthlyChargeINR"].notna(),
    "Yes",
    "No"
)

# 12. VALIDATE DATA RANGES

df["SupportTicketsFlagged"] = np.where(
    ~df["SupportTickets90d"].between(0, 10),
    "Yes",
    "No"
)

df.loc[
    ~df["SupportTickets90d"].between(0, 10),
    "SupportTickets90d"
] = np.nan


df["AvgMonthlyDataFlagged"] = np.where(
    ~df["AvgMonthlyDataGB"].between(8, 1400),
    "Yes",
    "No"
)

df.loc[
    ~df["AvgMonthlyDataGB"].between(8, 1400),
    "AvgMonthlyDataGB"
] = np.nan


df["MonthlyChargeFlagged"] = np.where(
    ~df["MonthlyChargeINR"].between(399, 2148),
    "Yes",
    "No"
)

df.loc[
    ~df["MonthlyChargeINR"].between(399, 2148),
    "MonthlyChargeINR"
] = np.nan

# 13. CHURN DATE VALIDATION

churn_date_missing_but_yes = (
    df["Churned"].eq("Yes")
    & df["ChurnDate"].isna()
)

df["ChurnDateReviewFlag"] = np.where(
    churn_date_missing_but_yes,
    "Yes",
    "No"
)

df["DateLogicFlag"] = np.where(
    df["ChurnDate"].notna()
    & (df["ChurnDate"] <= df["SignupDate"]),
    "Yes",
    "No"
)

# 14. FORMAT DATES

for col in ["SignupDate", "ChurnDate"]:

    df[col] = (
        pd.to_datetime(df[col], errors="coerce")
        .dt.strftime("%Y-%m-%d")
        .fillna("")
    )

# 15. SAVE CLEANED DATASET

for col in [
    "TenureMonths",
    "SupportTickets90d"
]:

    df[col] = pd.to_numeric(
        df[col],
        errors="coerce"
    )

pd.DataFrame(
    duplicate_decisions
).to_csv(
    os.path.join(
        OUTPUT_DIR,
        "duplicate_decisions.csv"
    ),
    index=False
)

df.to_csv(
    CLEAN_FILE,
    index=False,
    na_rep=""
)

# 16. FINAL VALIDATION

check = pd.read_csv(
    CLEAN_FILE,
    keep_default_na=False
)

print("\n" + "=" * 60)
print("WORKORA TASK 1 - CLEANING SUMMARY")
print("=" * 60)

print("Raw rows:", raw_rows)
print("Exact duplicate rows removed:", exact_removed)
print("Conflicting duplicate rows removed:", conflict_removed)
print("Final rows:", len(check))

print(
    "Unique CustomerIDs:",
    check["CustomerID"].is_unique
)

print("Final columns:", len(check.columns))

print(
    "Known-charge inference agreement:",
    round(float(agreement), 4)
    if pd.notna(agreement)
    else "N/A"
)

print("\nMissing values after cleaning:")

print(
    check.replace("", np.nan)
    .isna()
    .sum()
    .to_string()
)

print("\nClean CSV saved to:", CLEAN_FILE)

print(
    "Duplicate decision log saved to:",
    os.path.join(
        OUTPUT_DIR,
        "duplicate_decisions.csv"
    )
)

print(
    "\nRow reconciliation:",
    raw_rows,
    "=",
    exact_removed,
    "+",
    conflict_removed,
    "+",
    len(check)
)
