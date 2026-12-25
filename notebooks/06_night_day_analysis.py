
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# 1. Load cleaned delivered orders
orders = pd.read_csv(
    BASE_DIR / "data" / "cleaned_delivered_orders.csv"
)

# 2. Convert IST timestamp column
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"],
    utc=True
).dt.tz_convert("Asia/Kolkata")

# 3. Extract hour
orders["order_hour"] = orders["created_at_ist"].dt.hour

# 4. Classify Night and Day
orders["period"] = orders["order_hour"].apply(
    lambda hour: "Night" if 0 <= hour < 4 else "Day"
)

# 5. Define launch date
launch_date = pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")

# 6. Filter orders since launch
since_launch = orders[
    orders["created_at_ist"] >= launch_date
].copy()

# 7. Print analysis
print("\n========== NIGHT VS DAY ANALYSIS ==========")

print("\nAll delivered orders:")
print(orders["period"].value_counts())

print("\nDelivered orders since launch:")
print(since_launch["period"].value_counts())

print("\nNight vs Day percentage since launch:")
print(
    since_launch["period"].value_counts(normalize=True).mul(100).round(2)
)

print("\nLaunch date:", launch_date)
print("Orders since launch:", len(since_launch))

# 8. Save analysis-ready dataset
since_launch.to_csv(
    BASE_DIR / "data" / "orders_since_launch.csv",
    index=False
)

print("\nAnalysis dataset saved successfully!")
