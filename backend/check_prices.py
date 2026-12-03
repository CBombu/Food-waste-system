"""Check data quality, outliers, and generate charts for processed Sri Lanka vegetable prices."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

CSV_PATH = Path("data/processed/vegetables_srilanka.csv")
CHARTS_DIR = Path("docs/charts")
EXPECTED_COLUMNS = ["Date", "Item", "Type", "Market", "Price"]
CHART_ITEMS = [
    ("Carrot", "carrot_prices.png"),
    ("Beans", "beans_prices.png"),
    ("Tomato", "tomato_prices.png"),
    ("Potato (Local)", "potato_local_prices.png"),
]


def summarize_iqr_outliers(df: pd.DataFrame) -> pd.DataFrame:
    """Compute per-item IQR fences and outlier counts on non-null prices."""
    rows = []
    for item, grp in df.groupby("Item"):
        prices = grp["Price"].dropna()
        q1 = prices.quantile(0.25)
        q3 = prices.quantile(0.75)
        iqr = q3 - q1
        low_fence = q1 - 1.5 * iqr
        high_fence = q3 + 1.5 * iqr
        low_outliers = int((prices < low_fence).sum())
        high_outliers = int((prices > high_fence).sum())
        rows.append(
            {
                "Item": item,
                "non_null": int(len(prices)),
                "missing": int(grp["Price"].isna().sum()),
                "min": round(float(prices.min()), 2),
                "q1": round(float(q1), 2),
                "median": round(float(prices.median()), 2),
                "q3": round(float(q3), 2),
                "max": round(float(prices.max()), 2),
                "high_fence": round(float(high_fence), 2),
                "low_outliers": low_outliers,
                "high_outliers": high_outliers,
            }
        )
    return pd.DataFrame(rows).set_index("Item")


def plot_four_vegetables(df: pd.DataFrame, charts_dir: Path) -> list[Path]:
    """Save 4 price-over-time charts (Dambulla & Pettah, Retail & Wholesale)."""
    charts_dir.mkdir(parents=True, exist_ok=True)
    saved_paths: list[Path] = []
    series_styles = [
        ("Dambulla", "Wholesale", "#1f77b4"),
        ("Dambulla", "Retail", "#ff7f0e"),
        ("Pettah", "Wholesale", "#2ca02c"),
        ("Pettah", "Retail", "#d62728"),
    ]

    for item, filename in CHART_ITEMS:
        sub = df[df["Item"] == item].sort_values("Date")
        fig, ax = plt.subplots(figsize=(11, 4.5))
        for market, ptype, color in series_styles:
            s = sub[(sub["Market"] == market) & (sub["Type"] == ptype)]
            ax.plot(s["Date"], s["Price"], label=f"{market} {ptype}", linewidth=0.9, alpha=0.85, color=color)

        ax.set_title(f"{item} Daily Prices (2016-2026) - Dambulla & Pettah")
        ax.set_xlabel("Date")
        ax.set_ylabel("Price (LKR / kg)")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper left", ncol=2, fontsize=9)
        fig.tight_layout()

        out_path = charts_dir / filename
        fig.savefig(out_path, dpi=150)
        plt.close(fig)
        saved_paths.append(out_path)

    return saved_paths


def check_prices_csv(csv_path: Path, charts_dir: Path) -> None:
    """Run all data-quality checks and save 4 vegetable charts."""
    df = pd.read_csv(csv_path, parse_dates=["Date"])

    print(f"File: {csv_path}")
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} columns")
    print(f"Columns match expected: {list(df.columns) == EXPECTED_COLUMNS}")
    print(f"Date range: {df['Date'].min().date()} to {df['Date'].max().date()} ({df['Date'].nunique()} unique dates)")

    print("\nMissing values per column:")
    print(df.isna().sum().to_string())

    non_positive = int((df["Price"] <= 0).sum())
    exact_dupes = int(df.duplicated().sum())
    key_dupes = int(df.duplicated(subset=["Date", "Item", "Type", "Market"]).sum())
    print(f"\nZero or negative prices remaining: {non_positive}")
    print(f"Exact duplicate rows: {exact_dupes}")
    print(f"Duplicate (Date, Item, Type, Market) keys: {key_dupes}")

    print("\nPrice summary (LKR/kg):")
    print(df["Price"].describe().round(2).to_string())

    print("\nRows by Market and Type:")
    print(
        df.groupby(["Market", "Type"])["Price"]
        .agg(total_rows="size", non_null="count", missing=lambda s: s.isna().sum())
        .to_string()
    )

    print("\nPer-Item IQR Outlier Summary:")
    iqr_table = summarize_iqr_outliers(df)
    print(iqr_table.to_string())
    print(f"\nTotal IQR high-fence outliers across all items: {int(iqr_table['high_outliers'].sum())}")
    print(f"Total IQR low-fence outliers across all items: {int(iqr_table['low_outliers'].sum())}")

    print("\nLowest 10 positive prices:")
    print(df.dropna(subset=["Price"]).nsmallest(10, "Price")[["Date", "Item", "Market", "Type", "Price"]].to_string(index=False))

    print("\nHighest 10 positive prices:")
    print(df.dropna(subset=["Price"]).nlargest(10, "Price")[["Date", "Item", "Market", "Type", "Price"]].to_string(index=False))

    chart_paths = plot_four_vegetables(df, charts_dir)
    print("\nGenerated charts:")
    for path in chart_paths:
        print(f" - {path}")


if __name__ == "__main__":
    check_prices_csv(CSV_PATH, CHARTS_DIR)
