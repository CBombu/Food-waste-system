"""Python ESP32 + load cell simulator (SIMULATED data only).

Generates 5-minute tray weight readings with accelerated wall-clock time across
five scenarios: normal sales, restock, slow sales (spoilage risk), missing readings,
and bad values (rejected by API validation).
"""

import argparse
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx


@dataclass(frozen=True)
class SimulatedEvent:
    """One simulated sensor message and the scenario it belongs to."""

    scenario: str
    payload: dict[str, Any]
    expect_accepted: bool = True


def _base_start_time(steps: int, interval_minutes: int = 5) -> datetime:
    """Return a UTC start timestamp so all valid readings end just before now."""
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    return now - timedelta(minutes=steps * interval_minutes)


def generate_normal_sales(
    sensor_id: str = "ESP32-SIM-01",
    start_time: datetime | None = None,
    steps: int = 24,
    start_weight_g: float = 9500.0,
    drop_per_step_g: float = 35.0,
) -> list[SimulatedEvent]:
    """Steady weight depletion matching normal customer purchases."""
    t0 = start_time or _base_start_time(steps)
    events: list[SimulatedEvent] = []
    for i in range(steps):
        ts = (t0 + timedelta(minutes=5 * i)).isoformat()
        weight = max(0.0, round(start_weight_g - i * drop_per_step_g, 2))
        events.append(
            SimulatedEvent(
                scenario="normal_sales",
                payload={"sensor_id": sensor_id, "timestamp": ts, "weight_g": weight, "is_simulated": 1},
            )
        )
    return events


def generate_restock(
    sensor_id: str = "ESP32-SIM-02",
    start_time: datetime | None = None,
    steps: int = 24,
    restock_step: int = 10,
    restock_add_g: float = 4000.0,
) -> list[SimulatedEvent]:
    """Steady sales followed by a large upward restock jump, then normal sales again."""
    t0 = start_time or _base_start_time(steps)
    events: list[SimulatedEvent] = []
    weight = 5200.0
    for i in range(steps):
        if i == restock_step:
            weight += restock_add_g
        elif i > 0:
            weight = max(0.0, weight - 25.0)
        ts = (t0 + timedelta(minutes=5 * i)).isoformat()
        events.append(
            SimulatedEvent(
                scenario="restock",
                payload={"sensor_id": sensor_id, "timestamp": ts, "weight_g": round(weight, 2), "is_simulated": 1},
            )
        )
    return events


def generate_slow_sales(
    sensor_id: str = "ESP32-SIM-04",
    start_time: datetime | None = None,
    steps: int = 24,
    start_weight_g: float = 8800.0,
    drop_per_step_g: float = 3.0,
) -> list[SimulatedEvent]:
    """Sharp drop in depletion rate (3 g per 5 min = 36 g/hr vs expected 500 g/hr)."""
    t0 = start_time or _base_start_time(steps)
    events: list[SimulatedEvent] = []
    for i in range(steps):
        ts = (t0 + timedelta(minutes=5 * i)).isoformat()
        weight = max(0.0, round(start_weight_g - i * drop_per_step_g, 2))
        events.append(
            SimulatedEvent(
                scenario="slow_sales",
                payload={"sensor_id": sensor_id, "timestamp": ts, "weight_g": weight, "is_simulated": 1},
            )
        )
    return events


def generate_missing_readings(
    sensor_id: str = "ESP32-SIM-03",
    start_time: datetime | None = None,
    steps: int = 24,
    skip_steps: tuple[int, ...] = (8, 9, 10),
    start_weight_g: float = 7600.0,
    drop_per_step_g: float = 30.0,
) -> list[SimulatedEvent]:
    """Normal depletion with skipped 5-minute intervals simulating temporary Wi-Fi drops."""
    t0 = start_time or _base_start_time(steps)
    events: list[SimulatedEvent] = []
    for i in range(steps):
        if i in skip_steps:
            continue
        ts = (t0 + timedelta(minutes=5 * i)).isoformat()
        weight = max(0.0, round(start_weight_g - i * drop_per_step_g, 2))
        events.append(
            SimulatedEvent(
                scenario="missing_readings",
                payload={"sensor_id": sensor_id, "timestamp": ts, "weight_g": weight, "is_simulated": 1},
            )
        )
    return events


def generate_bad_values(duplicate_timestamp: str, sensor_id: str = "ESP32-SIM-01") -> list[SimulatedEvent]:
    """Deliberately invalid payloads to verify API validation rejects bad data."""
    valid_past_ts = (datetime.now(timezone.utc) - timedelta(minutes=2)).isoformat()
    future_ts = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
    return [
        SimulatedEvent(
            scenario="bad_values_missing",
            payload={"sensor_id": sensor_id, "timestamp": valid_past_ts, "is_simulated": 1},
            expect_accepted=False,
        ),
        SimulatedEvent(
            scenario="bad_values_negative",
            payload={"sensor_id": sensor_id, "timestamp": valid_past_ts, "weight_g": -50.0, "is_simulated": 1},
            expect_accepted=False,
        ),
        SimulatedEvent(
            scenario="bad_values_future",
            payload={"sensor_id": sensor_id, "timestamp": future_ts, "weight_g": 5000.0, "is_simulated": 1},
            expect_accepted=False,
        ),
        SimulatedEvent(
            scenario="bad_values_duplicate",
            payload={"sensor_id": sensor_id, "timestamp": duplicate_timestamp, "weight_g": 9499.0, "is_simulated": 1},
            expect_accepted=False,
        ),
    ]


def build_all_scenarios(steps: int = 24) -> list[SimulatedEvent]:
    """Build the complete SIMULATED multi-sensor stream across all five scenarios."""
    start = _base_start_time(steps)
    normal = generate_normal_sales(start_time=start, steps=steps)
    restock = generate_restock(start_time=start, steps=steps)
    slow = generate_slow_sales(start_time=start, steps=steps)
    missing = generate_missing_readings(start_time=start, steps=steps)
    bad = generate_bad_values(duplicate_timestamp=normal[0].payload["timestamp"])
    return normal + restock + slow + missing + bad


def run_simulation(client: httpx.Client, events: list[SimulatedEvent], delay_seconds: float = 0.02) -> dict[str, int]:
    """Send SIMULATED events to POST /readings and return accepted/rejected counts."""
    summary = {"accepted": 0, "rejected": 0, "unexpected": 0}
    for event in events:
        resp = client.post("/readings", json=event.payload)
        was_accepted = resp.status_code == 201
        if was_accepted:
            summary["accepted"] += 1
        else:
            summary["rejected"] += 1

        if was_accepted != event.expect_accepted:
            summary["unexpected"] += 1
            print(
                f"[SIMULATED][WARN] scenario={event.scenario} expected_accepted={event.expect_accepted} "
                f"got={resp.status_code} detail={resp.text}"
            )

        if delay_seconds > 0:
            time.sleep(delay_seconds)

    print(
        f"[SIMULATED] Simulation finished: total={len(events)}, "
        f"accepted={summary['accepted']}, rejected={summary['rejected']}, unexpected={summary['unexpected']}"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SIMULATED ESP32 shelf weight sensor streams.")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="FastAPI base URL")
    parser.add_argument("--steps", type=int, default=24, help="Number of 5-minute ticks per sensor")
    parser.add_argument("--delay", type=float, default=0.02, help="Wall-clock pause between requests (seconds)")
    args = parser.parse_args()

    events = build_all_scenarios(steps=args.steps)
    print(f"[SIMULATED] Sending {len(events)} accelerated 5-minute events to {args.url} ...")
    with httpx.Client(base_url=args.url, timeout=10.0) as client:
        run_simulation(client, events, delay_seconds=args.delay)


if __name__ == "__main__":
    main()
