"""Explainable 4-to-8-week scarcity scoring from price trend vs. past-only seasonal baseline."""

from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from backend.crop_advisory.baseline import (
    _circular_week_distance,
    build_weekly_series,
    compute_past_only_baseline,
    load_processed_prices,
)

if TYPE_CHECKING:
    from backend.crop_advisory.demand_signal import AnonymisedDemandSignal


@dataclass(frozen=True)
class ScarcityResult:
    """Explainable scarcity score and breakdown for one (Item, Market, Type) series."""

    item: str
    market: str
    price_type: str
    as_of_week: str
    latest_price_lkr: float
    baseline_price_lkr: float
    forward_4_8w_baseline_lkr: float
    ratio_to_baseline: float
    excess_4w_trend_pct: float
    scarcity_score: float
    scarcity_flag: bool
    reason: str


def _clip_score(value: float, max_input: float, max_points: float) -> float:
    if value <= 0 or max_input <= 0:
        return 0.0
    return min(value / max_input, 1.0) * max_points


def _forward_4_8_week_baseline(
    series_df: pd.DataFrame,
    target_year: int,
    target_woy: int,
) -> float | None:
    """Compute historical baseline median for 4 to 8 weeks ahead using strictly prior years."""
    prior = series_df[series_df["iso_year"] < target_year]
    if prior.empty:
        return None

    future_woys = {((target_woy - 1 + offset) % 52) + 1 for offset in range(4, 9)}
    in_horizon = prior[prior["week_of_year"].isin(future_woys)]
    if in_horizon.empty:
        # Fall back to nearby (+/- 1 week) if sparse
        woys = prior["week_of_year"].to_numpy()
        near_mask = np.array(
            [any(_circular_week_distance(int(w), fw) <= 1 for fw in future_woys) for w in woys]
        )
        in_horizon = prior[near_mask]
    if in_horizon.empty:
        return None
    return float(in_horizon["weekly_price_lkr"].median())


def score_scarcity_for_series(
    baseline_series_df: pd.DataFrame,
    *,
    lookback_weeks: int = 4,
    scarcity_threshold: float = 40.0,
    retail_demand_signal: "AnonymisedDemandSignal | None" = None,
) -> ScarcityResult | None:
    """Compute a 0-100 explainable scarcity score for a single (Item, Market, Type) series."""
    valid = baseline_series_df[baseline_series_df["status"] == "ok"].sort_values("week_start")
    if len(valid) < 2:
        return None

    recent = valid.tail(lookback_weeks)
    first_row = recent.iloc[0]
    latest_row = recent.iloc[-1]

    item = str(latest_row["Item"])
    market = str(latest_row["Market"])
    price_type = str(latest_row["Type"])
    latest_price = float(latest_row["weekly_price_lkr"])
    latest_base = float(latest_row["baseline_price_lkr"])
    first_price = float(first_row["weekly_price_lkr"])
    first_base = float(first_row["baseline_price_lkr"])

    ratio = latest_price / latest_base if latest_base > 0 else 1.0
    obs_change = (latest_price - first_price) / first_price if first_price > 0 else 0.0
    base_change = (latest_base - first_base) / first_base if first_base > 0 else 0.0
    excess_trend = obs_change - base_change

    target_year = int(latest_row["iso_year"])
    target_woy = int(latest_row["week_of_year"])
    forward_base = _forward_4_8_week_baseline(baseline_series_df, target_year, target_woy)
    if forward_base is None:
        forward_base = latest_base
    forward_ratio = forward_base / latest_base if latest_base > 0 else 1.0

    # Transparent 0..100 score: 40 pts current price pressure + 35 pts 4w momentum + 25 pts 4-8w tightening
    pressure_pts = _clip_score(ratio - 1.0, max_input=0.80, max_points=40.0)
    trend_pts = _clip_score(excess_trend, max_input=0.40, max_points=35.0)
    forward_pts = _clip_score(forward_ratio - 1.0, max_input=0.40, max_points=25.0) if ratio >= 1.0 else 0.0
    demand_boost = 0.0
    if retail_demand_signal is not None and retail_demand_signal.demand_boost_pts > 0:
        demand_boost = float(retail_demand_signal.demand_boost_pts)
    total_score = round(min(pressure_pts + trend_pts + forward_pts + demand_boost, 100.0), 1)

    excess_pct = round(excess_trend * 100.0, 1)
    sign = "+" if excess_pct >= 0 else ""
    reason = (
        f"{price_type} price in {market} is {ratio:.2f}x seasonal norm "
        f"(Rs. {latest_price:.0f} vs Rs. {latest_base:.0f} baseline), "
        f"{sign}{excess_pct:.1f}% vs expected {len(recent)}-week seasonal trend; "
        f"4-8w ahead seasonal norm is Rs. {forward_base:.0f}/kg."
    )
    if retail_demand_signal is not None and demand_boost > 0:
        reason += (
            f" [{retail_demand_signal.label} retail demand signal: +{demand_boost:.1f} pts "
            f"from {retail_demand_signal.sensor_count} anonymised shelf sensors, "
            f"ratio={retail_demand_signal.demand_ratio:.2f}x expected.]"
        )

    return ScarcityResult(
        item=item,
        market=market,
        price_type=price_type,
        as_of_week=latest_row["week_start"].strftime("%Y-%m-%d"),
        latest_price_lkr=round(latest_price, 2),
        baseline_price_lkr=round(latest_base, 2),
        forward_4_8w_baseline_lkr=round(forward_base, 2),
        ratio_to_baseline=round(ratio, 3),
        excess_4w_trend_pct=excess_pct,
        scarcity_score=total_score,
        scarcity_flag=total_score >= scarcity_threshold,
        reason=reason,
    )


def compute_scarcity_ranking(
    daily_df: pd.DataFrame,
    *,
    as_of_date: date | pd.Timestamp | str | None = None,
    market: str | None = None,
    price_type: str = "Wholesale",
    scarcity_threshold: float = 40.0,
    demand_signals: "dict[str, AnonymisedDemandSignal] | None" = None,
) -> list[ScarcityResult]:
    """Compute and rank scarcity scores across crops using ONLY data up to as_of_date."""
    subset = daily_df[daily_df["Type"] == price_type].copy()
    if market is not None:
        subset = subset[subset["Market"] == market].copy()

    weekly = build_weekly_series(subset, as_of_date=as_of_date)
    baseline_df = compute_past_only_baseline(weekly)
    if baseline_df.empty:
        return []

    lower_signals = {k.lower(): v for k, v in demand_signals.items()} if demand_signals else {}
    results: list[ScarcityResult] = []
    for (item_key, _mkt, _ptype), grp in baseline_df.groupby(["Item", "Market", "Type"], sort=True):
        item_name = str(item_key)
        signal = None
        if demand_signals:
            signal = demand_signals.get(item_name) or lower_signals.get(item_name.lower())
        scored = score_scarcity_for_series(
            grp,
            scarcity_threshold=scarcity_threshold,
            retail_demand_signal=signal,
        )
        if scored is not None:
            results.append(scored)

    results.sort(key=lambda r: r.scarcity_score, reverse=True)
    return results


if __name__ == "__main__":
    daily = load_processed_prices()
    ranked = compute_scarcity_ranking(daily, market="Dambulla", price_type="Wholesale")
    print("Top 8 Dambulla Wholesale scarcity scores (latest available week):")
    for r in ranked[:8]:
        flag = "SCARCE" if r.scarcity_flag else "normal"
        print(f" - {r.item:18s} | score={r.scarcity_score:5.1f} [{flag:6s}] | {r.reason}")
