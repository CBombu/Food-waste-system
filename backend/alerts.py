"""Reorder Decision & Spoilage-Risk Engine (no automatic ordering)."""

import json
from dataclasses import dataclass

from backend.depletion import DepletionMetrics


@dataclass(frozen=True)
class AlertConfig:
    """Configurable thresholds for reorder suggestions and spoilage-risk flags."""

    spoilage_ratio_threshold: float = 0.25
    soft_fruit_spoilage_ratio_threshold: float = 0.35
    reorder_lead_time_buffer_hours: float = 0.0


@dataclass(frozen=True)
class GeneratedAlert:
    """Candidate alert produced for one sensor."""

    sensor_id: str
    product_id: int
    alert_type: str
    reason: str
    projected_stockout_at: str | None
    mock_channel_payload: str
    is_simulated: int


def _build_mock_channel_payload(
    alert_type: str,
    product_name: str,
    shelf_code: str,
    reason: str,
    is_simulated: int,
) -> str:
    """Create a mock SMS and email notification payload (never sends real messages)."""
    tag = "[SIMULATED]" if is_simulated else "[PILOT]"
    sms = f"{tag} {alert_type} for {product_name} at {shelf_code}: {reason}"
    payload = {
        "mode": "MOCK_ONLY",
        "simulated": bool(is_simulated),
        "sms_text": sms[:280],
        "email_subject": f"{tag} {alert_type}: {product_name} ({shelf_code})",
        "email_body": reason,
    }
    return json.dumps(payload)


def evaluate_alerts_for_sensor(
    *,
    sensor_id: str,
    shelf_code: str,
    product_id: int,
    product_name: str,
    category: str,
    supplier_lead_time_hours: float,
    expected_sales_rate_g_per_hr: float,
    metrics: DepletionMetrics,
    is_simulated: int,
    config: AlertConfig | None = None,
) -> list[GeneratedAlert]:
    """Evaluate reorder suggestion and spoilage-risk rules for one sensor."""
    cfg = config or AlertConfig()
    alerts: list[GeneratedAlert] = []

    # 1. Reorder suggestion when projected stock-out falls inside supplier lead time
    reorder_window_hours = supplier_lead_time_hours + cfg.reorder_lead_time_buffer_hours
    if (
        metrics.hours_until_stockout is not None
        and metrics.hours_until_stockout <= reorder_window_hours
    ):
        reason = (
            f"Projected stock-out in {metrics.hours_until_stockout:.2f}h "
            f"(<= supplier lead time {supplier_lead_time_hours:.1f}h"
            + (
                f" + {cfg.reorder_lead_time_buffer_hours:.1f}h buffer"
                if cfg.reorder_lead_time_buffer_hours > 0
                else ""
            )
            + "). Manual owner review required; no automatic order placed."
        )
        alerts.append(
            GeneratedAlert(
                sensor_id=sensor_id,
                product_id=product_id,
                alert_type="REORDER_SUGGESTION",
                reason=reason,
                projected_stockout_at=metrics.projected_stockout_at,
                mock_channel_payload=_build_mock_channel_payload(
                    "REORDER_SUGGESTION", product_name, shelf_code, reason, is_simulated
                ),
                is_simulated=is_simulated,
            )
        )

    # 2. Spoilage-risk flag when observed depletion drops sharply below expected sales rate
    if metrics.depletion_rate_g_per_hr is not None and expected_sales_rate_g_per_hr > 0:
        ratio_threshold = (
            cfg.soft_fruit_spoilage_ratio_threshold
            if category == "soft_fruit"
            else cfg.spoilage_ratio_threshold
        )
        cutoff_rate = expected_sales_rate_g_per_hr * ratio_threshold
        if metrics.depletion_rate_g_per_hr < cutoff_rate:
            pct_of_expected = (metrics.depletion_rate_g_per_hr / expected_sales_rate_g_per_hr) * 100.0
            reason = (
                f"Depletion dropped to {metrics.depletion_rate_g_per_hr:.2f} g/hr "
                f"({pct_of_expected:.1f}% of expected {expected_sales_rate_g_per_hr:.1f} g/hr, "
                f"below {ratio_threshold * 100:.0f}% threshold for {category}). Inspect shelf for spoilage."
            )
            alerts.append(
                GeneratedAlert(
                    sensor_id=sensor_id,
                    product_id=product_id,
                    alert_type="SPOILAGE_RISK",
                    reason=reason,
                    projected_stockout_at=metrics.projected_stockout_at,
                    mock_channel_payload=_build_mock_channel_payload(
                        "SPOILAGE_RISK", product_name, shelf_code, reason, is_simulated
                    ),
                    is_simulated=is_simulated,
                )
            )

    return alerts
