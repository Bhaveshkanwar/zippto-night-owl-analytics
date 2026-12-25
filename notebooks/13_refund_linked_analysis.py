
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# 1. Load raw data
orders = pd.read_csv(BASE_DIR / "orders.csv", low_memory=False)

# 2. Remove exact duplicate rows
orders = orders.drop_duplicates().copy()

# 3. Convert timestamps into IST
app_mask = orders["source_system"].eq("app")
legacy_mask = orders["source_system"].eq("legacy_pos")

orders["created_at_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

orders.loc[app_mask, "created_at_ist"] = (
    pd.to_datetime(orders.loc[app_mask, "created_at"])
    .dt.tz_localize("Asia/Kolkata")
)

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

# 5. Remove repeated IDs after exact duplicate removal
orders = orders.drop_duplicates(
    subset=["order_id"],
    keep="first"
)

# 6. Remove test orders
orders = orders[orders["is_test"] == False].copy()

# 7. Separate delivered and refunded records
delivered = orders[orders["status"] == "DELIVERED"].copy()
refunds = orders[orders["status"] == "REFUNDED"].copy()

# 8. Remove -R suffix to get original order ID
refunds["original_order_id"] = (
    refunds["order_id"].str.replace(r"-R$", "", regex=True)
)

# 9. Match refunds to their original delivered orders
linked = refunds.merge(
    delivered[
        ["order_id", "created_at_ist", "gmv", "city"]
    ],
    left_on="original_order_id",
    right_on="order_id",
    how="left",
    suffixes=("_refund", "_original"),
    indicator=True
)

print("\n========== REFUND LINK VALIDATION ==========")
print("Unique refund records:", len(refunds))
print("Successfully linked refunds:", (linked["_merge"] == "both").sum())
print("Unmatched refunds:", (linked["_merge"] == "left_only").sum())

# 10. Keep only successfully linked refunds
linked = linked[linked["_merge"] == "both"].copy()

# 11. Use original order timestamp for Night/Day
linked["hour"] = linked["created_at_ist_original"].dt.hour

linked["period"] = linked["hour"].apply(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

launch_date = pd.Timestamp(
    "2026-09-28 00:00:00",
    tz="Asia/Kolkata"
)

# 12. Filter original orders since launch
delivered_since_launch = delivered[
    delivered["created_at_ist"] >= launch_date
].copy()

linked_since_launch = linked[
    linked["created_at_ist_original"] >= launch_date
].copy()
# 13. Classify delivered orders
delivered_since_launch["hour"] = (
    delivered_since_launch["created_at_ist"].dt.hour
)

delivered_since_launch["period"] = (
    delivered_since_launch["hour"].apply(
        lambda h: "Night" if 0 <= h < 4 else "Day"
    )
)

# 14. Calculate delivered GMV by period
gmv = delivered_since_launch.groupby("period")["gmv"].sum()

# 15. Calculate refunds by original order period
refund_gmv = (
    linked_since_launch.groupby("period")["gmv_refund"]
    .sum()
    .abs()
)

# 16. Calculate correct refund rate
summary = pd.DataFrame({
    "delivered_gmv": gmv,
    "refunded_gmv": refund_gmv
}).fillna(0)

summary["refund_rate_percentage"] = (
    summary["refunded_gmv"] / summary["delivered_gmv"]
) * 100

print("\n========== CORRECTED REFUND RATE ==========")
print(summary.round(2))

# 17. Save output
summary.to_csv(
    BASE_DIR / "data" / "refund_analysis_linked.csv"
)

print("\nCorrected refund analysis saved!")
