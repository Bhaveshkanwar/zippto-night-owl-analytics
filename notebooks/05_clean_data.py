

import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# 1. Load raw data
orders = pd.read_csv(BASE_DIR / "orders.csv", low_memory=False)

print("Original rows:", len(orders))

# 2. Remove exact duplicate rows
exact_duplicates = orders.duplicated().sum()
orders = orders.drop_duplicates()

print("Exact duplicate rows removed:", exact_duplicates)

# 3. Convert timestamps into IST
app_mask = orders["source_system"].eq("app")
legacy_mask = orders["source_system"].eq("legacy_pos")

orders["created_at_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

# App timestamps are already in IST
orders.loc[app_mask, "created_at_ist"] = (
    pd.to_datetime(orders.loc[app_mask, "created_at"])
    .dt.tz_localize("Asia/Kolkata")
)

# Legacy timestamps are in UTC
orders.loc[legacy_mask, "created_at_ist"] = (
    pd.to_datetime(orders.loc[legacy_mask, "created_at"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

# 4. Standardize city names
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

orders["city"] = (
    orders["city"].str.strip().str.lower().map(city_mapping)
)

# 5. Remove repeated order IDs
orders = orders.drop_duplicates(
    subset=["order_id"],
    keep="first"
)

print("Rows after duplicate removal:", len(orders))

# 6. Remove test orders
orders = orders[orders["is_test"] == False].copy()

print("Rows after removing test orders:", len(orders))

# 7. Keep delivered and refunded records
all_cleaned = orders[
    orders["status"].isin(["DELIVERED", "REFUNDED"])
].copy()

# 8. Create output folder
output_dir = BASE_DIR / "data"
output_dir.mkdir(exist_ok=True)

# 9. Save delivered + refunded records
all_cleaned.to_csv(
    output_dir / "cleaned_orders_with_refunds.csv",
    index=False
)

# 10. Save only delivered records
delivered = all_cleaned[
    all_cleaned["status"] == "DELIVERED"
].copy()

delivered.to_csv(
    output_dir / "cleaned_delivered_orders.csv",
    index=False
)

# 11. Final cleaning report
print("\n========== FINAL CLEANING REPORT ==========")

print("Delivered + refunded rows:", len(all_cleaned))
print("Delivered orders:", len(delivered))
print("Refund rows:", (all_cleaned["status"] == "REFUNDED").sum())

print("Exact duplicate rows removed:", exact_duplicates)
print("Final cities:", delivered["city"].unique())

print("Missing delivery minutes:", delivered["delivered_minutes"].isna().sum())

print("\nBoth cleaned files saved successfully!")
print("Final delivered shape:", delivered.shape)
