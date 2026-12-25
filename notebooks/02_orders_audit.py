
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Load original orders
orders = pd.read_csv(
    BASE_DIR / "orders.csv",
    low_memory=False
)

print("\n========== ORDERS AUDIT ==========")

# 1. Order status analysis
print("\n1. ORDER STATUS")
print(orders["status"].value_counts(dropna=False))

# 2. City analysis
print("\n2. CITY VALUES")
print(orders["city"].value_counts(dropna=False))

# 3. Source system analysis
print("\n3. SOURCE SYSTEM")
print(orders["source_system"].value_counts(dropna=False))

# 4. Test and real orders
print("\n4. TEST ORDERS")
print(orders["is_test"].value_counts(dropna=False))

# 5. Exact duplicate rows
print("\n5. EXACT DUPLICATES")
print(orders.duplicated().sum())

# 6. Duplicate order IDs
print("\n6. DUPLICATE ORDER IDs")
print("Repeated rows beyond first:",
      orders.duplicated(subset=["order_id"]).sum())

print("Unique repeated order IDs:",
      orders.loc[
          orders.duplicated(subset=["order_id"], keep=False),
          "order_id"
      ].nunique())

# 7. Timestamp patterns
print("\n7. TIMESTAMP SAMPLES")
print(orders["created_at"].head(15).to_string(index=False))

print("\nTimestamps ending with Z:")
print(orders["created_at"].str.endswith("Z", na=False).sum())

# 8. Repeated order samples
print("\n8. REPEATED ORDER EXAMPLES")

duplicates = orders[
    orders.duplicated(subset=["order_id"], keep=False)
]

print(duplicates.head(10).to_string(index=False))

print("\n========== AUDIT COMPLETED ==========")
