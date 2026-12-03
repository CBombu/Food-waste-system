"""Unit and API tests for reorder suggestions, spoilage-risk flags, and mock alerts."""

import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.alerts import AlertConfig, evaluate_alerts_for_sensor
from backend.app import app
from backend.database import Base, get_db
from backend.depletion import compute_depletion_metrics
from backend.seed_db import seed_simulated_data
from simulator.sensor_sim import build_all_scenarios, run_simulation


class TestAlertDecisionEngine(unittest.TestCase):
    """Verify reorder suggestion, spoilage-risk thresholds, and mock payloads."""

    def test_reorder_suggestion_within_lead_time(self) -> None:
        # 1000 g -> 800 g -> 600 g (200 g/hr), 600 g left => 3.0 hours to stock-out
        # Supplier lead time = 12 hours => reorder MUST trigger, never auto-order
        metrics = compute_depletion_metrics(
            [
                ("2026-12-03T09:00:00+00:00", 1000.0),
                ("2026-12-03T10:00:00+00:00", 800.0),
                ("2026-12-03T11:00:00+00:00", 600.0),
            ],
            unit_weight_g=100.0,
        )
        alerts = evaluate_alerts_for_sensor(
            sensor_id="ESP32-SIM-01",
            shelf_code="S1-TRAY-01",
            product_id=1,
            product_name="Carrot [SIMULATED]",
            category="vegetable",
            supplier_lead_time_hours=12.0,
            expected_sales_rate_g_per_hr=250.0,
            metrics=metrics,
            is_simulated=1,
        )
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].alert_type, "REORDER_SUGGESTION")
        self.assertIn("no automatic order placed", alerts[0].reason.lower())
        mock_payload = json.loads(alerts[0].mock_channel_payload)
        self.assertEqual(mock_payload["mode"], "MOCK_ONLY")
        self.assertTrue(mock_payload["simulated"])
        self.assertIn("[SIMULATED]", mock_payload["sms_text"])

    def test_spoilage_risk_with_configurable_threshold(self) -> None:
        # Observed 60 g/hr vs expected 400 g/hr (15% of expected)
        metrics = compute_depletion_metrics(
            [
                ("2026-12-03T09:00:00+00:00", 8000.0),
                ("2026-12-03T10:00:00+00:00", 7940.0),
                ("2026-12-03T11:00:00+00:00", 7880.0),
            ],
            unit_weight_g=100.0,
        )
        # Default threshold 0.25 (100 g/hr cutoff) -> triggers SPOILAGE_RISK
        default_alerts = evaluate_alerts_for_sensor(
            sensor_id="ESP32-SIM-01",
            shelf_code="S1-TRAY-01",
            product_id=1,
            product_name="Carrot [SIMULATED]",
            category="vegetable",
            supplier_lead_time_hours=24.0,
            expected_sales_rate_g_per_hr=400.0,
            metrics=metrics,
            is_simulated=1,
            config=AlertConfig(spoilage_ratio_threshold=0.25),
        )
        self.assertEqual([a.alert_type for a in default_alerts], ["SPOILAGE_RISK"])

        # Stricter threshold 0.10 (40 g/hr cutoff) -> 60 g/hr does not trigger
        relaxed_alerts = evaluate_alerts_for_sensor(
            sensor_id="ESP32-SIM-01",
            shelf_code="S1-TRAY-01",
            product_id=1,
            product_name="Carrot [SIMULATED]",
            category="vegetable",
            supplier_lead_time_hours=24.0,
            expected_sales_rate_g_per_hr=400.0,
            metrics=metrics,
            is_simulated=1,
            config=AlertConfig(spoilage_ratio_threshold=0.10),
        )
        self.assertEqual(relaxed_alerts, [])

    def test_insufficient_data_produces_no_false_alerts(self) -> None:
        metrics = compute_depletion_metrics([("2026-12-03T09:00:00+00:00", 1000.0)], unit_weight_g=100.0)
        alerts = evaluate_alerts_for_sensor(
            sensor_id="ESP32-SIM-01",
            shelf_code="S1-TRAY-01",
            product_id=1,
            product_name="Carrot [SIMULATED]",
            category="vegetable",
            supplier_lead_time_hours=24.0,
            expected_sales_rate_g_per_hr=400.0,
            metrics=metrics,
            is_simulated=1,
        )
        self.assertEqual(alerts, [])


class TestAlertAPI(unittest.TestCase):
    """Verify alert evaluation and listing endpoints with SIMULATED scenarios."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "test_alerts.db"
        self.engine = create_engine(
            f"sqlite:///{db_path.as_posix()}",
            connect_args={"check_same_thread": False},
        )

        @event.listens_for(self.engine, "connect")
        def _fk_pragma(conn, _rec) -> None:
            cur = conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()

        Base.metadata.create_all(bind=self.engine)
        TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        with TestingSession() as db:
            seed_simulated_data(db)

        def override_get_db():
            db = TestingSession()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        self.engine.dispose()
        self.tmpdir.cleanup()

    def test_evaluate_flags_slow_banana_and_reorder_carrot(self) -> None:
        events = build_all_scenarios(steps=24)
        run_simulation(self.client, events, delay_seconds=0.0)

        # In 24 steps of 5 min:
        # - ESP32-SIM-01 (Carrot): ~8700g at ~420g/hr => ~20.7h left <= 24h lead time => REORDER_SUGGESTION
        # - ESP32-SIM-04 (Banana): 36g/hr vs 500g/hr expected => SPOILAGE_RISK
        resp = self.client.post("/analytics/alerts/evaluate", json={})
        self.assertEqual(resp.status_code, 200)
        created = resp.json()
        pairs = {(a["sensor_id"], a["alert_type"]) for a in created}
        self.assertIn(("ESP32-SIM-01", "REORDER_SUGGESTION"), pairs)
        self.assertIn(("ESP32-SIM-04", "SPOILAGE_RISK"), pairs)

        # Re-evaluating on unchanged readings should not duplicate identical alerts
        second = self.client.post("/analytics/alerts/evaluate", json={})
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json(), [])

        listed = self.client.get("/analytics/alerts")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()), len(created))


if __name__ == "__main__":
    unittest.main()
