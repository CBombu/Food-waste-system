"""End-to-end pytest scenarios for Component A using labelled SIMULATED data."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.app import app
from backend.database import Base, get_db
from backend.seed_db import seed_simulated_data
from simulator.sensor_sim import (
    generate_bad_values,
    generate_missing_readings,
    generate_normal_sales,
    generate_restock,
    generate_slow_sales,
    run_simulation,
)


@pytest.fixture()
def sim_client(tmp_path: Path):
    """Provide a FastAPI TestClient backed by a fresh seeded temporary SQLite DB."""
    db_path = tmp_path / "e2e_test.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _fk_pragma(conn, _rec) -> None:
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    with TestingSession() as db:
        seed_simulated_data(db, include_readings=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


def test_scenario_normal_sales_well_above_lead_time(sim_client: TestClient) -> None:
    """Normal sales with plenty of stock left should not raise reorder or spoilage alerts."""
    # Seeded ESP32-SIM-01 starts at 10000 g; start at 9900 g and drop 20 g per 5 min (240 g/hr = 60% of expected 400 g/hr)
    # Remaining ~9680 g at ~234 g/hr gives > 40h left (> 24h lead time) with zero upward restock jumps.
    events = generate_normal_sales(sensor_id="ESP32-SIM-01", steps=12, start_weight_g=9900.0, drop_per_step_g=20.0)
    summary = run_simulation(sim_client, events, delay_seconds=0.0)
    assert summary == {"accepted": 12, "rejected": 0, "unexpected": 0}

    status = sim_client.get("/sensors/ESP32-SIM-01/status").json()
    assert status["status"] == "ok"
    assert status["is_simulated"] == 1
    assert status["restock_intervals_ignored"] == 0
    assert status["hours_until_stockout"] > 24.0

    alerts = sim_client.post("/analytics/alerts/evaluate", json={}).json()
    carrot_alerts = [a for a in alerts if a["sensor_id"] == "ESP32-SIM-01"]
    assert carrot_alerts == []


def test_scenario_normal_sales_triggers_reorder_inside_lead_time(sim_client: TestClient) -> None:
    """When projected stock-out falls within supplier lead time, suggest reorder (no auto-order)."""
    events = generate_normal_sales(sensor_id="ESP32-SIM-01", steps=12, start_weight_g=4000.0, drop_per_step_g=35.0)
    run_simulation(sim_client, events, delay_seconds=0.0)

    alerts = sim_client.post("/analytics/alerts/evaluate", json={}).json()
    carrot_alerts = [a for a in alerts if a["sensor_id"] == "ESP32-SIM-01"]
    assert len(carrot_alerts) == 1
    assert carrot_alerts[0]["alert_type"] == "REORDER_SUGGESTION"
    assert "no automatic order placed" in carrot_alerts[0]["reason"].lower()


def test_scenario_restock_is_ignored_in_depletion_rate(sim_client: TestClient) -> None:
    """An upward restock jump (+4000 g) must be ignored so depletion rate stays positive."""
    events = generate_restock(sensor_id="ESP32-SIM-02", steps=24, restock_step=10, restock_add_g=4000.0)
    summary = run_simulation(sim_client, events, delay_seconds=0.0)
    assert summary["accepted"] == 24

    status = sim_client.get("/sensors/ESP32-SIM-02/status").json()
    assert status["status"] == "ok"
    assert status["restock_intervals_ignored"] >= 1
    # 25 g per 5 min = 300 g/hr (the initial 8:00 seeded reading at 6000->5200 is also a depleting step)
    assert status["depletion_rate_g_per_hr"] > 0


def test_scenario_slow_sales_flags_spoilage_risk(sim_client: TestClient) -> None:
    """Sharp drop in depletion rate for soft fruit (Banana) triggers SPOILAGE_RISK."""
    events = generate_slow_sales(sensor_id="ESP32-SIM-04", steps=24, start_weight_g=8800.0, drop_per_step_g=3.0)
    run_simulation(sim_client, events, delay_seconds=0.0)

    alerts = sim_client.post("/analytics/alerts/evaluate", json={}).json()
    banana_alerts = [a for a in alerts if a["sensor_id"] == "ESP32-SIM-04"]
    assert len(banana_alerts) == 1
    assert banana_alerts[0]["alert_type"] == "SPOILAGE_RISK"
    assert "spoilage" in banana_alerts[0]["reason"].lower()


def test_scenario_missing_readings_handles_gaps_and_insufficient_data(sim_client: TestClient) -> None:
    """Skipped 5-minute ticks still compute accurate hourly rate; 1 reading stays insufficient data."""
    # Before sending stream, ESP32-SIM-03 has only 1 seeded reading -> insufficient data
    before = sim_client.get("/sensors/ESP32-SIM-03/status").json()
    assert before["status"] == "insufficient data"
    assert before["projected_stockout_at"] is None

    events = generate_missing_readings(sensor_id="ESP32-SIM-03", steps=24, skip_steps=(8, 9, 10))
    summary = run_simulation(sim_client, events, delay_seconds=0.0)
    assert summary["accepted"] == 21

    after = sim_client.get("/sensors/ESP32-SIM-03/status").json()
    assert after["status"] == "ok"
    assert after["depletion_rate_g_per_hr"] > 0


def test_scenario_bad_values_are_all_rejected(sim_client: TestClient) -> None:
    """Missing weight, negative weight, future timestamp, and duplicate reading must all be rejected."""
    valid = generate_normal_sales(sensor_id="ESP32-SIM-01", steps=2)
    bad = generate_bad_values(duplicate_timestamp=valid[0].payload["timestamp"], sensor_id="ESP32-SIM-01")
    summary = run_simulation(sim_client, valid + bad, delay_seconds=0.0)
    assert summary == {"accepted": 2, "rejected": 4, "unexpected": 0}
