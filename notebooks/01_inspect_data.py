
import pandas as pd
from pathlib import Path

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Dataset files
csv_files = [
    "orders.csv",
    "customers.csv",
    "riders.csv",
    "stores.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv"
]

print("=" * 60)
print("       ZIPTO NIGHT OWL - DATA INSPECTION")
print("=" * 60)

for file in csv_files:

    file_path = BASE_DIR / file

    df = pd.read_csv(file_path, low_memory=False)

    print("\n" + "=" * 60)
    print("FILE:", file)
    print("=" * 60)

    # Total rows and columns
    print("\nDataset Shape:", df.shape)

    # Column names
    print("\nColumns:")
    print(df.columns.tolist())

    # Data types
    print("\nData Types:")
    print(df.dtypes)

    # Missing values
    print("\nMissing Values:")
    print(df.isnull().sum())

    # Duplicate rows
    print("\nExact Duplicate Rows:", df.duplicated().sum())

    # First 3 records
    print("\nSample Records:")
    print(df.head(3).to_string(index=False))

print("\nDATA INSPECTION COMPLETED!")
