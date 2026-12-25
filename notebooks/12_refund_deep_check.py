
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

orders = pd.read_csv(
    BASE_DIR / "orders.csv",
    low_memory=False
)

# 1. Select refund records
refunds = orders[orders["status"] == "REFUNDED"].copy()

print("\n========== REFUND SAMPLE ==========")
print(refunds.head(15).to_string(index=False))

# 2. Check duplicate refund IDs
print("\n========== REFUND ORDER ID CHECK ==========")

print(
    "Total refund rows:",
    len(refunds)
)

print(
    "Unique refund order IDs:",
    refunds["order_id"].nunique()
)

print(
    "Repeated refund IDs beyond first:",
    refunds.duplicated(subset=["order_id"]).sum()
)

# 3. Check source systems
print("\n========== REFUND SOURCE SYSTEM ==========")
print(refunds["source_system"].value_counts())

# 4. Check date ranges
print("\n========== REFUND TIMESTAMP SAMPLES ==========")
print(refunds["created_at"].head(15).to_string(index=False))

# 5. Check whether refund order IDs exist in delivered data
delivered = orders[orders["status"] == "DELIVERED"]

refund_ids = set(refunds["order_id"])
delivered_ids = set(delivered["order_id"])

print("\n========== ORDER ID LINK CHECK ==========")
print("Refund IDs also found in delivered:", len(refund_ids & delivered_ids))
print("Refund IDs not found in delivered:", len(refund_ids - delivered_ids))

# 6. Inspect refund duplicate examples
duplicate_refunds = refunds[
    refunds.duplicated(subset=["order_id"], keep=False)
].sort_values("order_id")

print("\n========== DUPLICATE REFUND EXAMPLES ==========")
print(duplicate_refunds.head(20).to_string(index=False))

print("\nRefund deep check completed!")
