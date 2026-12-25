
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

orders = pd.read_csv(BASE_DIR / "orders.csv", low_memory=False)

# Step 1: Separate app and legacy records
app_mask = orders["source_system"].eq("app")
legacy_mask = orders["source_system"].eq("legacy_pos")

# Step 2: Convert both timestamp types into IST
orders["created_at_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

# App timestamps are treated as IST
orders.loc[app_mask, "created_at_ist"] = (
    pd.to_datetime(orders.loc[app_mask, "created_at"])
    .dt.tz_localize("Asia/Kolkata")
)

# Legacy timestamps ending in Z are UTC
orders.loc[legacy_mask, "created_at_ist"] = (
    pd.to_datetime(orders.loc[legacy_mask, "created_at"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

# Step 3: Standardize city spellings for comparison
city_mapping = {
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

orders["city_clean"] = (
    orders["city"].str.strip().str.lower().map(city_mapping)
)

# Step 4: Select repeated order IDs
duplicates = orders[
    orders.duplicated(subset=["order_id"], keep=False)
].copy()

# Step 5: Compare actual business information
compare_cols = [
    "customer_id",
    "store_id",
    "rider_id",
    "city_clean",
    "created_at_ist",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

variation = duplicates.groupby("order_id")[compare_cols].nunique(
    dropna=False
)

# How many order IDs differ in each column?
print("\n========== FIELD-WISE DIFFERENCES ==========")
print(variation.gt(1).sum().sort_values(ascending=False))

# IDs with at least one actual business-field difference
conflicting_ids = variation.index[variation.gt(1).any(axis=1)]

print("\nRepeated order IDs:", len(variation))
print("IDs with actual differences after normalization:", len(conflicting_ids))

print("\n========== SAMPLE CONFLICTS ==========")
print(
    duplicates[duplicates["order_id"].isin(conflicting_ids)]
    .sort_values("order_id")
    .head(20)
    .to_string(index=False)
)
