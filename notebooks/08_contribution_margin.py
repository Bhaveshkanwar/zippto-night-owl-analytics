
import pandas as pd
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# 1. Load cleaned delivered orders since launch
orders = pd.read_csv(
    BASE_DIR / "data" / "orders_since_launch.csv"
)

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

orders["order_hour"] = orders["created_at_ist"].dt.hour
orders["order_date"] = orders["created_at_ist"].dt.date

# 2. Load cost sheet
with open(BASE_DIR / "cost_sheet.json", "r") as file:
    cost_sheet = json.load(file)

gross_margin = cost_sheet["gross_margin_on_goods"]
packaging_cost = cost_sheet["packaging_cost_per_order"]
night_store_cost = cost_sheet["night_store_cost_per_store_per_night_inr"]

# 3. Calculate net revenue
orders["net_revenue"] = (
    (orders["gmv"] - orders["discount"]) * gross_margin
    + orders["delivery_fee"]
)

# 4. Load rider cost by hour
rider_cost = pd.read_csv(BASE_DIR / "cost_rider_by_hour.csv")

orders = orders.merge(
    rider_cost,
    left_on="order_hour",
    right_on="hour",
    how="left"
)

if orders["rider_cost_per_order"].isna().any():
    raise ValueError("Some orders have missing rider costs!")

# 5. Calculate order-level costs
orders["packaging_cost"] = packaging_cost

orders["order_contribution_before_store_cost"] = (
    orders["net_revenue"]
    - orders["rider_cost_per_order"]
    - orders["packaging_cost"]
)

# 6. Load all cleaned records to find dataset end date
all_orders = pd.read_csv(
    BASE_DIR / "data" / "cleaned_orders_with_refunds.csv"
)

all_orders["created_at_ist"] = pd.to_datetime(
    all_orders["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

max_date = all_orders["created_at_ist"].max().date()

launch_date = pd.Timestamp(
    "2026-09-28",
    tz="Asia/Kolkata"
).date()

night_dates = pd.date_range(
    start=launch_date,
    end=max_date,
    freq="D"
).date

# 7. Load night-enabled stores
stores = pd.read_csv(BASE_DIR / "stores.csv")

night_stores = stores[
    stores["night_enabled"] == True
][["store_id", "city"]].copy()

# 8. Create every store-night combination
calendar = pd.DataFrame({
    "night_date": night_dates
})

night_stores["key"] = 1
calendar["key"] = 1

store_nights = night_stores.merge(
    calendar,
    on="key"
).drop(columns="key")

# 9. Calculate night store cost, including zero-order nights
store_cost_by_city = (
    store_nights.groupby("city")
    .size()
    .mul(night_store_cost)
)

total_night_store_cost = (
    len(store_nights) * night_store_cost
)

# 10. Calculate Night vs Day contribution margin
summary = orders.groupby("period").agg(
    total_orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    packaging_cost=("packaging_cost", "sum")
)

summary["night_store_cost"] = 0.0
summary.loc["Night", "night_store_cost"] = total_night_store_cost

summary["total_contribution_margin"] = (
    summary["net_revenue"]
    - summary["rider_cost"]
    - summary["packaging_cost"]
    - summary["night_store_cost"]
)

summary["cm_per_order"] = (
    summary["total_contribution_margin"]
    / summary["total_orders"]
)

print("\n========== NIGHT VS DAY CONTRIBUTION MARGIN ==========")
print(summary.round(2))

# 11. City-wise Night contribution margin
night_orders = orders[orders["period"] == "Night"].copy()

city_summary = night_orders.groupby("city").agg(
    night_orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    packaging_cost=("packaging_cost", "sum")
)

city_summary["night_store_cost"] = (
    store_cost_by_city.reindex(city_summary.index, fill_value=0)
)

city_summary["total_cm"] = (
    city_summary["net_revenue"]
    - city_summary["rider_cost"]
    - city_summary["packaging_cost"]
    - city_summary["night_store_cost"]
)

city_summary["cm_per_night_order"] = (
    city_summary["total_cm"] / city_summary["night_orders"]
)

city_summary = city_summary.sort_values(
    "cm_per_night_order"
)

print("\n========== CITY-WISE NIGHT CONTRIBUTION MARGIN ==========")
print(city_summary.round(2))

# 12. Save results
summary.to_csv(BASE_DIR / "data" / "contribution_margin_summary.csv")
city_summary.to_csv(BASE_DIR / "data" / "city_night_contribution_margin.csv")

print("\nNight-enabled stores:", len(night_stores))
print("Number of calendar nights:", len(night_dates))
print("Total night store cost: Rs.", round(total_night_store_cost, 2))
print("\nContribution margin analysis saved successfully!")
