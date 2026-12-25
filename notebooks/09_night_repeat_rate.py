
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# 1. Load orders since launch
orders = pd.read_csv(
    BASE_DIR / "data" / "orders_since_launch.csv"
)

# 2. Filter only night orders
night_orders = orders[
    orders["period"] == "Night"
].copy()

# 3. Count night orders per customer
customer_night_counts = (
    night_orders.groupby("customer_id")["order_id"]
    .count()
)

# 4. Count eligible customers
total_night_customers = len(customer_night_counts)

# 5. Count repeat customers (2 or more night orders)
repeat_customers = (
    customer_night_counts >= 2
).sum()

# 6. Calculate repeat rate
repeat_rate = (
    repeat_customers / total_night_customers
) * 100

# 7. Print results
print("\n========== NIGHT REPEAT RATE ==========")

print("Total night orders:", len(night_orders))
print("Customers with at least 1 night order:", total_night_customers)
print("Customers with 2+ night orders:", repeat_customers)
print("Night repeat rate:", round(repeat_rate, 2), "%")

# 8. Save customer-level results
customer_night_counts.to_csv(
    BASE_DIR / "data" / "customer_night_order_counts.csv"
)

print("\nNight repeat analysis saved successfully!")
