"""Check the quality and contents of the processed Sri Lanka vegetable price CSV."""

from pathlib import Path

import pandas as pd

CSV_PATH = Path("data/processed/vegetables_srilanka.csv")
EXPECTED_COLUMNS = ["Date", "Item", "Type", "Market", "Price"]


def check_prices_csv(csv_path: Path) -> None:
    """Load the CSV and print row counts, missing values, duplicates, and summaries."""
    df = pd.read_csv(csv_path, parse_dates=["Date"])

    print(f"File: {csv_path}")
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} columns")
    print(f"Columns match expected: {list(df.columns) == EXPECTED_COLUMNS}")
    print(f"Date range: {df['Date'].min().date()} to {df['Date'].max().date()} ({df['Date'].nunique()} unique dates)")

    print("\nMissing values per column:")
    print(df.isna().sum().to_string())

    non_positive = (df["Price"] <= 0).sum()
    exact_dupes = df.duplicated().sum()
    key_dupes = df.duplicated(subset=["Date", "Item", "Type", "Market"]).sum()
    print(f"\nZero or negative prices: {non_positive}")
    print(f"Exact duplicate rows: {exact_dupes}")
    print(f"Duplicate (Date, Item, Type, Market) keys: {key_dupes}")

    print("\nPrice summary (LKR/kg):")
    print(df["Price"].describe().round(2).to_string())

    print("\nRows by Market and Type:")
    print(df.groupby(["Market", "Type"])["Price"].agg(total_rows="size", non_null="count", missing=lambda s: s.isna().sum()).to_string())

    print("\nRows by Item:")
    print(df.groupby("Item")["Price"].agg(total_rows="size", non_null="count", missing=lambda s: s.isna().sum(), min_price="min", max_price="max").to_string())


if __name__ == "__main__":
    check_prices_csv(CSV_PATH)
