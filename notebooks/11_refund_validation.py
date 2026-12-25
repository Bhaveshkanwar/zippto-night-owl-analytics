
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Read original raw data
orders = pd.read_csv(
    BASE_DIR / "orders.csv",
    low_memory=False
)

# Remove only exact duplicate rows
orders = orders.drop_duplicates()

# Find order IDs having delivered and refunded records
status_check = orders.groupby("order_id").agg(
    row_count=("order_id", "size"),
    statuses=("status", lambda x: ",".join(sorted(set(x))))
)

# Order IDs containing both statuses
both_statuses = status_check[
    status_check["statuses"].str.contains("DELIVERED")
    & status_check["statuses"].str.contains("REFUNDED")
]

# Count raw refund records
refund_rows = orders[orders["status"] == "REFUNDED"]

print("\n========== REFUND VALIDATION ==========")
print("Refund rows in raw data:", len(refund_rows))
print("Refund rows with negative GMV:", (refund_rows["gmv"] < 0).sum())
print("Order IDs with both DELIVERED and REFUNDED:", len(both_statuses))

print("\nSample linked order IDs:")
print(both_statuses.head(10))

# Check how many refund rows survived the current cleaning
cleaned = pd.read_csv(
    BASE_DIR / "data" / "cleaned_orders_with_refunds.csv"
)

print("\nRefund rows in cleaned data:",
      (cleaned["status"] == "REFUNDED").sum())

print("\nValidation completed!")
