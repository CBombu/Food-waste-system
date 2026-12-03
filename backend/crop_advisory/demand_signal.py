"""Anonymised, aggregated retail demand signal from Component A to Component B (SIMULATED)."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from backend.depletion import compute_depletion_metrics
from backend.models import Reading, Sensor


@dataclass(frozen=True)
class AnonymisedDemandSignal:
    """Product-level aggregated retail demand signal (no store/shelf/sensor IDs)."""

    item: str
    sensor_count: int
    avg_depletion_rate_g_per_hr: float
    expected_sales_rate_g_per_hr: float
    demand_ratio: float
    demand_boost_pts: float
    label: str
    is_simulated: int


def _normalize_item_name(product_name: str) -> str:
    return product_name.replace("[SIMULATED]", "").strip()


def compute_anonymised_demand_signals(db: Session) -> list[AnonymisedDemandSignal]:
    """Aggregate Component A sensor depletion rates by produce item without store/shelf IDs."""
    grouped: dict[str, dict] = {}
    sensors = db.query(Sensor).all()

    for sensor in sensors:
        rows = (
            db.query(Reading.timestamp, Reading.weight_g)
            .filter(Reading.sensor_id == sensor.sensor_id)
            .order_by(Reading.timestamp.asc())
            .all()
        )
        metrics = compute_depletion_metrics(
            readings=[(r[0], r[1]) for r in rows],
            unit_weight_g=sensor.product.unit_weight_g,
        )
        if metrics.depletion_rate_g_per_hr is None:
            continue

        item_name = _normalize_item_name(sensor.product.name)
        bucket = grouped.setdefault(
            item_name,
            {
                "rates": [],
                "expected": [],
                "is_simulated": 0,
            },
        )
        bucket["rates"].append(metrics.depletion_rate_g_per_hr)
        bucket["expected"].append(sensor.product.expected_sales_rate_g_per_hr)
        if sensor.is_simulated or sensor.product.is_simulated:
            bucket["is_simulated"] = 1

    signals: list[AnonymisedDemandSignal] = []
    for item_name, data in sorted(grouped.items()):
        avg_rate = sum(data["rates"]) / len(data["rates"])
        avg_expected = sum(data["expected"]) / len(data["expected"])
        ratio = (avg_rate / avg_expected) if avg_expected > 0 else 1.0
        boost = min(max(ratio - 1.0, 0.0) * 15.0, 10.0)
        is_sim = data["is_simulated"]
        signals.append(
            AnonymisedDemandSignal(
                item=item_name,
                sensor_count=len(data["rates"]),
                avg_depletion_rate_g_per_hr=round(avg_rate, 2),
                expected_sales_rate_g_per_hr=round(avg_expected, 2),
                demand_ratio=round(ratio, 3),
                demand_boost_pts=round(boost, 1),
                label="SIMULATED" if is_sim else "AGGREGATED",
                is_simulated=is_sim,
            )
        )
    return signals
