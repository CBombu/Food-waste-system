"""Weekly price aggregation and past-only multi-year seasonal baseline (Component B)."""

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_PRICE_CSV = Path(__file__).resolve().parent.parent.parent / "data" / "processed" / "vegetables_srilanka.csv"


def load_processed_prices(csv_path: Path = DEFAULT_PRICE_CSV) -> pd.DataFrame:
    """Load the processed vegetable price CSV and drop missing/non-positive prices."""
    df = pd.read_csv(csv_path, parse_dates=["Date"])
    df = df.dropna(subset=["Price"]).copy()
    df = df[df["Price"] > 0].copy()
    return df.sort_values("Date").reset_index(drop=True)


def build_weekly_series(df: pd.DataFrame, as_of_date: date | pd.Timestamp | str | None = None) -> pd.DataFrame:
    """Aggregate daily prices into Monday-anchored weekly medians per (Item, Market, Type).

    If as_of_date is supplied, all daily rows strictly after as_of_date are excluded first
    so future data can never leak into weekly or baseline calculations.
    """
    work = df.copy()
    work["Date"] = pd.to_datetime(work["Date"])

    if as_of_date is not None:
        cutoff = pd.Timestamp(as_of_date)
        work = work[work["Date"] <= cutoff].copy()

    work = work.dropna(subset=["Price"])
    work = work[work["Price"] > 0].copy()

    if work.empty:
        return pd.DataFrame(
            columns=["Item", "Market", "Type", "week_start", "iso_year", "week_of_year", "weekly_price_lkr", "days_observed"]
        )

    work["week_start"] = work["Date"] - pd.to_timedelta(work["Date"].dt.day_of_week, unit="D")
    weekly = (
        work.groupby(["Item", "Market", "Type", "week_start"], as_index=False)
        .agg(weekly_price_lkr=("Price", "median"), days_observed=("Price", "count"))
        .sort_values(["Item", "Market", "Type", "week_start"])
        .reset_index(drop=True)
    )
    iso = weekly["week_start"].dt.isocalendar()
    weekly["iso_year"] = iso.year.astype(int)
    weekly["week_of_year"] = iso.week.clip(upper=52).astype(int)
    weekly["weekly_price_lkr"] = weekly["weekly_price_lkr"].round(2)
    return weekly


def _circular_week_distance(week_a: int, week_b: int) -> int:
    """Distance between two weeks on a 52-week year circle."""
    diff = abs(week_a - week_b)
    return min(diff, 52 - diff)


def compute_past_only_baseline(
    weekly_df: pd.DataFrame,
    week_window: int = 1,
    min_prior_years: int = 1,
) -> pd.DataFrame:
    """Compute multi-year seasonal baseline for every week using ONLY prior calendar years.

    For each row at (Item, Market, Type, week_start), baseline statistics come strictly from
    earlier years (iso_year < target_year) within +/- week_window weeks of the same week-of-year.
    """
    if weekly_df.empty:
        return pd.DataFrame(
            columns=[
                "Item",
                "Market",
                "Type",
                "week_start",
                "iso_year",
                "week_of_year",
                "weekly_price_lkr",
                "days_observed",
                "baseline_price_lkr",
                "baseline_q25_lkr",
                "baseline_q75_lkr",
                "prior_years_count",
                "ratio_to_baseline",
                "status",
            ]
        )

    output_rows: list[dict] = []
    for (item, market, ptype), grp in weekly_df.groupby(["Item", "Market", "Type"], sort=True):
        grp_sorted = grp.sort_values("week_start").reset_index(drop=True)
        years = grp_sorted["iso_year"].to_numpy()
        woys = grp_sorted["week_of_year"].to_numpy()
        prices = grp_sorted["weekly_price_lkr"].to_numpy()

        for idx, row in grp_sorted.iterrows():
            target_year = int(row["iso_year"])
            target_woy = int(row["week_of_year"])

            prior_mask = years < target_year
            if not prior_mask.any():
                output_rows.append(
                    {
                        **row.to_dict(),
                        "baseline_price_lkr": None,
                        "baseline_q25_lkr": None,
                        "baseline_q75_lkr": None,
                        "prior_years_count": 0,
                        "ratio_to_baseline": None,
                        "status": "insufficient baseline",
                    }
                )
                continue

            diff = np.abs(woys - target_woy)
            dist = np.minimum(diff, 52 - diff)
            seasonal_mask = prior_mask & (dist <= week_window)
            matched_years = set(int(y) for y in years[seasonal_mask])
            matched_prices = prices[seasonal_mask]

            if len(matched_years) < min_prior_years or len(matched_prices) == 0:
                output_rows.append(
                    {
                        **row.to_dict(),
                        "baseline_price_lkr": None,
                        "baseline_q25_lkr": None,
                        "baseline_q75_lkr": None,
                        "prior_years_count": len(matched_years),
                        "ratio_to_baseline": None,
                        "status": "insufficient baseline",
                    }
                )
                continue

            s_prices = pd.Series(matched_prices, dtype=float)
            baseline = float(s_prices.median())
            ratio = float(row["weekly_price_lkr"]) / baseline if baseline > 0 else None
            output_rows.append(
                {
                    **row.to_dict(),
                    "baseline_price_lkr": round(baseline, 2),
                    "baseline_q25_lkr": round(float(s_prices.quantile(0.25)), 2),
                    "baseline_q75_lkr": round(float(s_prices.quantile(0.75)), 2),
                    "prior_years_count": len(matched_years),
                    "ratio_to_baseline": round(ratio, 3) if ratio is not None else None,
                    "status": "ok",
                }
            )

    return pd.DataFrame(output_rows).sort_values(["Item", "Market", "Type", "week_start"]).reset_index(drop=True)


if __name__ == "__main__":
    daily = load_processed_prices()
    weekly = build_weekly_series(daily)
    baseline_df = compute_past_only_baseline(weekly)
    sample = baseline_df[
        (baseline_df["Item"] == "Carrot")
        & (baseline_df["Market"] == "Dambulla")
        & (baseline_df["Type"] == "Wholesale")
    ].tail(10)
    print(f"Total weekly rows: {len(baseline_df)}")
    print("Latest 10 weeks for Carrot (Dambulla Wholesale):")
    print(
        sample[
            ["week_start", "weekly_price_lkr", "baseline_price_lkr", "prior_years_count", "ratio_to_baseline", "status"]
        ].to_string(index=False)
    )
