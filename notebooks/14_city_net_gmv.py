
import pandas as pd

# Load cleaned data
delivered = pd.read_csv("data/cleaned_delivered_orders.csv")
all_orders = pd.read_csv("data/cleaned_orders_with_refunds.csv")

# Convert timestamps to IST
delivered["created_at_ist"] = pd.to_datetime(
    delivered["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

# Launch date
launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# Filter delivered orders since launch
delivered = delivered[
    delivered["created_at_ist"] >= launch_date
].copy()

# City-wise delivered GMV
city_gmv = delivered.groupby("city")["gmv"].sum()

# Extract refund records
refunds = all_orders[
    all_orders["status"] == "REFUNDED"
][["order_id", "gmv"]].copy()

# Remove -R suffix to get original order ID
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

# Link refunds with original delivered orders
linked = refunds.merge(
    delivered[["order_id", "city", "created_at_ist"]],
    left_on="original_order_id",
    right_on="order_id",
    how="inner"
)

# Refunds linked to orders since launch
city_refunds = linked.groupby("city")["gmv"].sum().abs()

# Combine GMV and refunds
result = pd.DataFrame({
    "delivered_gmv": city_gmv,
    "refunded_gmv": city_refunds
}).fillna(0)

result["net_gmv"] = (
    result["delivered_gmv"] - result["refunded_gmv"]
)

# Highest net GMV first
result = result.sort_values("net_gmv", ascending=False)

print("\n========== CITY-WISE NET GMV ==========")
print(result.round(2))

result.to_csv("data/city_net_gmv.csv")

print("\nAnalysis saved successfully!")
