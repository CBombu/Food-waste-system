"""Consumption-Rate Engine: stock count, depletion rate, and stock-out projection."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass(frozen=True)
class DepletionMetrics:
    """Computed stock and depletion summary for one sensor."""

    latest_timestamp: str | None
    latest_weight_g: float | None
    estimated_units: float | None
    depletion_rate_g_per_hr: float | None
    depletion_rate_units_per_hr: float | None
    hours_until_stockout: float | None
    projected_stockout_at: str | None
    restock_intervals_ignored: int
    depleting_intervals_used: int
    status: str


def _parse_utc(ts_str: str) -> datetime:
    parsed = datetime.fromisoformat(ts_str)
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


def compute_depletion_metrics(
    readings: list[tuple[str, float]],
    unit_weight_g: float,
    min_depleting_intervals: int = 2,
    max_gap_hours: float | None = 2.0,
) -> DepletionMetrics:
    """Calculate stock count, depletion rate (ignoring restocks & long offline gaps), and stock-out.

    Args:
        readings: Sequence of (iso_timestamp, weight_g) tuples in any order.
        unit_weight_g: Weight of one product unit in grams (> 0).
        min_depleting_intervals: Minimum valid depleting intervals required to project.
        max_gap_hours: Ignore intervals longer than this (e.g. overnight/offline gaps).
    """
    if unit_weight_g <= 0:
        raise ValueError("unit_weight_g must be greater than 0")

    if not readings:
        return DepletionMetrics(
            latest_timestamp=None,
            latest_weight_g=None,
            estimated_units=None,
            depletion_rate_g_per_hr=None,
            depletion_rate_units_per_hr=None,
            hours_until_stockout=None,
            projected_stockout_at=None,
            restock_intervals_ignored=0,
            depleting_intervals_used=0,
            status="insufficient data",
        )

    ordered = sorted(((_parse_utc(ts), float(w)) for ts, w in readings), key=lambda row: row[0])
    latest_dt, latest_weight = ordered[-1]
    latest_ts = latest_dt.isoformat()
    estimated_units = round(latest_weight / unit_weight_g, 2)

    total_loss_g = 0.0
    total_depleting_hours = 0.0
    restock_ignored = 0
    depleting_used = 0

    for (t_prev, w_prev), (t_curr, w_curr) in zip(ordered, ordered[1:]):
        dt_hours = (t_curr - t_prev).total_seconds() / 3600.0
        if dt_hours <= 0:
            continue
        if max_gap_hours is not None and dt_hours > max_gap_hours:
            # Skip multi-hour offline/overnight gaps so inactive hours do not dilute active sales rate.
            continue
        if w_curr > w_prev:
            # Upward weight jump indicates a restock; ignore so it does not skew depletion.
            restock_ignored += 1
            continue
        total_loss_g += w_prev - w_curr
        total_depleting_hours += dt_hours
        depleting_used += 1

    if depleting_used < min_depleting_intervals or total_depleting_hours <= 0:
        return DepletionMetrics(
            latest_timestamp=latest_ts,
            latest_weight_g=round(latest_weight, 2),
            estimated_units=estimated_units,
            depletion_rate_g_per_hr=None,
            depletion_rate_units_per_hr=None,
            hours_until_stockout=None,
            projected_stockout_at=None,
            restock_intervals_ignored=restock_ignored,
            depleting_intervals_used=depleting_used,
            status="insufficient data",
        )

    rate_g_per_hr = total_loss_g / total_depleting_hours
    rate_units_per_hr = rate_g_per_hr / unit_weight_g

    if rate_g_per_hr <= 0:
        return DepletionMetrics(
            latest_timestamp=latest_ts,
            latest_weight_g=round(latest_weight, 2),
            estimated_units=estimated_units,
            depletion_rate_g_per_hr=0.0,
            depletion_rate_units_per_hr=0.0,
            hours_until_stockout=None,
            projected_stockout_at=None,
            restock_intervals_ignored=restock_ignored,
            depleting_intervals_used=depleting_used,
            status="insufficient data",
        )

    hours_left = latest_weight / rate_g_per_hr
    stockout_dt = latest_dt + timedelta(hours=hours_left)

    return DepletionMetrics(
        latest_timestamp=latest_ts,
        latest_weight_g=round(latest_weight, 2),
        estimated_units=estimated_units,
        depletion_rate_g_per_hr=round(rate_g_per_hr, 2),
        depletion_rate_units_per_hr=round(rate_units_per_hr, 2),
        hours_until_stockout=round(hours_left, 2),
        projected_stockout_at=stockout_dt.isoformat(),
        restock_intervals_ignored=restock_ignored,
        depleting_intervals_used=depleting_used,
        status="ok",
    )
