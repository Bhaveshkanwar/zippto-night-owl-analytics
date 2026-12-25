
import pandas as pd
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# 1. Read project instructions
for filename in ["README.md", "questions.md"]:
    print(f"\n========== {filename} ==========")
    path = BASE_DIR / filename
    print(path.read_text())

# 2. Read cost rules
print("\n========== COST SHEET ==========")
with open(BASE_DIR / "cost_sheet.json", "r") as file:
    cost_data = json.load(file)

print(json.dumps(cost_data, indent=4))

# 3. Inspect repeated order IDs
orders = pd.read_csv(BASE_DIR / "orders.csv", low_memory=False)

duplicate_orders = orders[
    orders.duplicated(subset=["order_id"], keep=False)
].sort_values("order_id")

print("\n========== DUPLICATE ANALYSIS ==========")

# Check whether repeated IDs have different values
variation = duplicate_orders.groupby("order_id").nunique(
    dropna=False
)

conflicting_ids = variation[
    (variation.drop(columns=["order_id"], errors="ignore") > 1).any(axis=1)
]

print("Repeated order IDs:", duplicate_orders["order_id"].nunique())
print("IDs with conflicting information:", len(conflicting_ids))

print("\nSample repeated orders:")
print(duplicate_orders.head(15).to_string(index=False))
