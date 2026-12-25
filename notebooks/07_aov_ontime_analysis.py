
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# 1. Load orders since launch
orders = pd.read_csv(
    BASE_DIR / "data" / "orders_since_launch.csv"
)

# 2. Calculate AOV for Night and Day
aov = orders.groupby("period").agg(
    total_orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    average_order_value=("gmv", "mean")
)

# 3. Calculate on-time delivery
orders["is_on_time"] = (
    orders["delivered_minutes"] <= orders["promised_minutes"]
)

ontime = orders.groupby("period").agg(
    total_orders=("order_id", "count"),
    on_time_orders=("is_on_time", "sum"),
    on_time_percentage=("is_on_time", "mean")
)

ontime["on_time_percentage"] *= 100

# 4. Display results
print("\n========== AOV ANALYSIS ==========")
print(aov.round(2))

print("\n========== ON-TIME DELIVERY ANALYSIS ==========")
print(ontime.round(2))

# 5. Save results
aov.to_csv(BASE_DIR / "data" / "aov_analysis.csv")
ontime.to_csv(BASE_DIR / "data" / "ontime_analysis.csv")

print("\nAOV and On-time analysis saved successfully!")
