"""Leak-free historical backtest of Component B scarcity flag vs. naive seasonal baseline.

Pre-defined ground-truth surge definition (fixed before running evaluation):
    At decision week t, look forward to weeks [t + 4w, t + 8w].
    An actual surge occurs (actual_surge = True) if at least 2 weeks are observed
    in that 4-to-8-week window AND the window's median realised wholesale price is
    >= 1.50x (+50%) of the historical 4-to-8-week seasonal baseline known at week t.
"""

from dataclasses import dataclass
from datetime import timedelta

import pandas as pd

from backend.crop_advisory.baseline import (
    build_weekly_series,
    compute_past_only_baseline,
    load_processed_prices,
)
from backend.crop_advisory.scarcity import score_scarcity_for_series

SURGE_RATIO_THRESHOLD = 1.50
SCARCITY_FLAG_THRESHOLD = 40.0
NAIVE_RATIO_THRESHOLD = 1.50


@dataclass(frozen=True)
class ClassificationMetrics:
    """Binary classification metrics for one predictor."""

    name: str
    evaluated_weeks: int
    actual_surges: int
    predicted_flags: int
    tp: int
    fp: int
    fn: int
    tn: int
    precision: float
    recall: float
    f1: float
    false_alarm_rate: float


def compute_classification_metrics(name: str, y_true: list[bool], y_pred: list[bool]) -> ClassificationMetrics:
    """Compute TP/FP/FN/TN, precision, recall, F1, and false alarm rate (FPR)."""
    tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt and yp)
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if not yt and yp)
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt and not yp)
    tn = sum(1 for yt, yp in zip(y_true, y_pred) if not yt and not yp)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    false_alarm_rate = fp / (fp + tn) if (fp + tn) > 0 else 0.0

    return ClassificationMetrics(
        name=name,
        evaluated_weeks=len(y_true),
        actual_surges=tp + fn,
        predicted_flags=tp + fp,
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1=round(f1, 4),
        false_alarm_rate=round(false_alarm_rate, 4),
    )


def run_historical_backtest(
    daily_df: pd.DataFrame,
    *,
    price_type: str = "Wholesale",
    min_prior_years: int = 2,
    surge_ratio_threshold: float = SURGE_RATIO_THRESHOLD,
    scarcity_threshold: float = SCARCITY_FLAG_THRESHOLD,
    naive_ratio_threshold: float = NAIVE_RATIO_THRESHOLD,
) -> tuple[pd.DataFrame, ClassificationMetrics, ClassificationMetrics, pd.DataFrame]:
    """Walk forward week-by-week using only past data at each decision week t."""
    subset = daily_df[daily_df["Type"] == price_type].copy()
    weekly = build_weekly_series(subset)
    baseline_all = compute_past_only_baseline(weekly, min_prior_years=min_prior_years)

    eval_records: list[dict] = []
    for (item, market, _ptype), grp in baseline_all.groupby(["Item", "Market", "Type"], sort=True):
        grp_sorted = grp.sort_values("week_start").reset_index(drop=True)
        for idx in range(len(grp_sorted)):
            row = grp_sorted.iloc[idx]
            if row["status"] != "ok" or int(row["prior_years_count"]) < min_prior_years:
                continue

            t_week = row["week_start"]
            # Realised 4-to-8-week forward window (used ONLY as ground-truth label, never as input!)
            fwd_start = t_week + timedelta(weeks=4)
            fwd_end = t_week + timedelta(weeks=8)
            fwd_rows = grp_sorted[(grp_sorted["week_start"] >= fwd_start) & (grp_sorted["week_start"] <= fwd_end)]
            if len(fwd_rows) < 2:
                continue

            # Strictly slice history up to and including week t
            history_up_to_t = grp_sorted.iloc[: idx + 1]
            scored = score_scarcity_for_series(history_up_to_t, scarcity_threshold=scarcity_threshold)
            if scored is None or scored.forward_4_8w_baseline_lkr <= 0:
                continue

            realised_fwd_median = float(fwd_rows["weekly_price_lkr"].median())
            fwd_realised_ratio = realised_fwd_median / scored.forward_4_8w_baseline_lkr
            actual_surge = fwd_realised_ratio >= surge_ratio_threshold

            scarcity_pred = scored.scarcity_flag
            naive_pred = float(row["ratio_to_baseline"]) >= naive_ratio_threshold

            eval_records.append(
                {
                    "item": item,
                    "market": market,
                    "week_start": t_week.strftime("%Y-%m-%d"),
                    "current_ratio": float(row["ratio_to_baseline"]),
                    "scarcity_score": scored.scarcity_score,
                    "fwd_realised_ratio": round(fwd_realised_ratio, 3),
                    "actual_surge": bool(actual_surge),
                    "scarcity_pred": bool(scarcity_pred),
                    "naive_pred": bool(naive_pred),
                }
            )

    records_df = pd.DataFrame(eval_records)
    if records_df.empty:
        empty_sc = compute_classification_metrics("Scarcity Flag", [], [])
        empty_nv = compute_classification_metrics("Naive Seasonal Baseline", [], [])
        return records_df, empty_sc, empty_nv, pd.DataFrame()

    y_true = records_df["actual_surge"].tolist()
    scarcity_metrics = compute_classification_metrics(
        f"Scarcity Flag (score >= {scarcity_threshold:.0f})",
        y_true,
        records_df["scarcity_pred"].tolist(),
    )
    naive_metrics = compute_classification_metrics(
        f"Naive Seasonal Baseline (ratio >= {naive_ratio_threshold:.2f}x)",
        y_true,
        records_df["naive_pred"].tolist(),
    )

    per_item_rows: list[dict] = []
    for item_name, grp in records_df.groupby("item", sort=True):
        yt = grp["actual_surge"].tolist()
        m_sc = compute_classification_metrics("scarcity", yt, grp["scarcity_pred"].tolist())
        m_nv = compute_classification_metrics("naive", yt, grp["naive_pred"].tolist())
        per_item_rows.append(
            {
                "item": item_name,
                "weeks": m_sc.evaluated_weeks,
                "surges": m_sc.actual_surges,
                "scarcity_flags": m_sc.predicted_flags,
                "sc_prec": m_sc.precision,
                "sc_rec": m_sc.recall,
                "sc_far": m_sc.false_alarm_rate,
                "naive_flags": m_nv.predicted_flags,
                "nv_prec": m_nv.precision,
                "nv_rec": m_nv.recall,
                "nv_far": m_nv.false_alarm_rate,
            }
        )

    return records_df, scarcity_metrics, naive_metrics, pd.DataFrame(per_item_rows)


if __name__ == "__main__":
    daily = load_processed_prices()
    records_df, sc_m, nv_m, item_df = run_historical_backtest(daily)
    print(f"Evaluated (Item, Market, Week) points: {len(records_df)}")
    print(f"Pre-defined surge threshold: 4-8w forward median >= {SURGE_RATIO_THRESHOLD:.2f}x past-only baseline")
    print("\nOverall Comparison:")
    for m in (sc_m, nv_m):
        print(
            f" - {m.name}: TP={m.tp}, FP={m.fp}, FN={m.fn}, TN={m.tn} | "
            f"Precision={m.precision:.3f}, Recall={m.recall:.3f}, F1={m.f1:.3f}, FalseAlarmRate={m.false_alarm_rate:.3f}"
        )
    print("\nPer-Crop Breakdown:")
    print(item_df.to_string(index=False))
