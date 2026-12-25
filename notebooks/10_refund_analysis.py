
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# 1. Load delivered + refunded data
orders = pd.read_csv(
    BASE_DIR / "data" / "cleaned_orders_with_refunds.csv"
)

# 2. Convert timestamps to IST
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

# 3. Keep records since launch
launch_date = pd.Timestamp(
    "2026-09-28 00:00:00",
    tz="Asia/Kolkata"
)

orders = orders[
    orders["created_at_ist"] >= launch_date
].copy()

# 4. Classify Night and Day
orders["hour"] = orders["created_at_ist"].dt.hour

orders["period"] = orders["hour"].apply(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

# 5. Separate delivered and refunded rows
delivered = orders[orders["status"] == "DELIVERED"]
refunded = orders[orders["status"] == "REFUNDED"]

# 6. Calculate GMV
gmv = delivered.groupby("period")["gmv"].sum()

# 7. Calculate refunded GMV (absolute value)
refund_gmv = (
    refunded.groupby("period")["gmv"]
    .sum()
    .abs()
)

# 8. Combine results
summary = pd.DataFrame({
    "gmv": gmv,
    "refunded_gmv": refund_gmv
}).fillna(0)

summary["refund_rate_percentage"] = (
    summary["refunded_gmv"] / summary["gmv"]
) * 100

# 9. Display results
print("\n========== REFUND RATE ANALYSIS ==========")
print(summary.round(2))

# 10. Save results
summary.to_csv(
    BASE_DIR / "data" / "refund_analysis.csv"
)

print("\nRefund analysis saved successfully!")
