
import pandas as pd

# 1. Load experiment assignments and cleaned delivered orders
experiment = pd.read_csv("experiment_assignment.csv")
orders = pd.read_csv("data/cleaned_delivered_orders.csv")

# 2. Convert order timestamps to IST
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

# 3. Filter orders since experiment launch
launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

orders = orders[
    orders["created_at_ist"] >= launch_date
].copy()

# 4. Keep only night orders: 00:00 to before 04:00
orders["hour"] = orders["created_at_ist"].dt.hour

night_orders = orders[
    (orders["hour"] >= 0) & (orders["hour"] < 4)
].copy()

# 5. Count night orders for each customer
customer_orders = (
    night_orders.groupby("customer_id")
    .size()
    .reset_index(name="night_orders")
)

# 6. Merge with ALL assigned users
# Users with no night orders will get 0
analysis = experiment.merge(
    customer_orders,
    on="customer_id",
    how="left"
)

analysis["night_orders"] = (
    analysis["night_orders"].fillna(0).astype(int)
)

# 7. Calculate group-wise metrics
result = analysis.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique"),
    total_night_orders=("night_orders", "sum"),
    avg_night_orders_per_user=("night_orders", "mean")
).reset_index()

# 8. Calculate percentage lift
rates = result.set_index("experiment_group")[
    "avg_night_orders_per_user"
]

control_rate = rates["control"]
treatment_rate = rates["free_delivery"]

lift = (
    (treatment_rate - control_rate) / control_rate
) * 100 if control_rate != 0 else None

print("\n========== EXPERIMENT RESULTS ==========")
print(result.round(4).to_string(index=False))

print("\nControl average:", round(control_rate, 4))
print("Free delivery average:", round(treatment_rate, 4))
print("Percentage lift:", round(lift, 2) if lift is not None else "N/A")

if lift is not None:
    if lift > 0:
        print("Conclusion: Free delivery increased night orders per assigned user.")
    elif lift < 0:
        print("Conclusion: Free delivery decreased night orders per assigned user.")
    else:
        print("Conclusion: No difference in average night orders.")

# 9. Save results
result.to_csv("data/experiment_analysis.csv", index=False)

analysis.to_csv(
    "data/experiment_customer_level.csv",
    index=False
)

print("\nExperiment analysis saved successfully!")
