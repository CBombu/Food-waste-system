"""Unit and API tests for depletion rate, restock ignoring, and stock-out projection."""

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.app import app
from backend.database import Base, get_db
from backend.depletion import compute_depletion_metrics
from backend.seed_db import seed_simulated_data
from simulator.sensor_sim import build_all_scenarios, run_simulation


class TestDepletionEngine(unittest.TestCase):
    """Verify hand-calculated depletion math and edge cases."""

    def test_worked_hand_calculated_example_with_restock(self) -> None:
        # Worked example (1-hour intervals, unit_weight_g = 100 g):
        # 09:00 -> 1000 g
        # 10:00 ->  800 g  (dropped 200 g in 1 hr)
        # 11:00 -> 1800 g  (RESTOCK +1000 g -> ignored!)
        # 12:00 -> 1600 g  (dropped 200 g in 1 hr)
        # Total depleting loss = 400 g over 2 hr => rate = 200 g/hr = 2.0 units/hr
        # Remaining = 1600 g = 16.0 units => stock-out in 8.0 hours (20:00Z)
        readings = [
            ("2026-12-03T09:00:00+00:00", 1000.0),
            ("2026-12-03T10:00:00+00:00", 800.0),
            ("2026-12-03T11:00:00+00:00", 1800.0),
            ("2026-12-03T12:00:00+00:00", 1600.0),
        ]
        m = compute_depletion_metrics(readings, unit_weight_g=100.0)
        self.assertEqual(m.status, "ok")
        self.assertEqual(m.latest_weight_g, 1600.0)
        self.assertEqual(m.estimated_units, 16.0)
        self.assertEqual(m.depletion_rate_g_per_hr, 200.0)
        self.assertEqual(m.depletion_rate_units_per_hr, 2.0)
        self.assertEqual(m.hours_until_stockout, 8.0)
        self.assertEqual(m.projected_stockout_at, "2026-12-03T20:00:00+00:00")
        self.assertEqual(m.restock_intervals_ignored, 1)
        self.assertEqual(m.depleting_intervals_used, 2)

    def test_insufficient_data_cases(self) -> None:
        # 0 readings
        empty = compute_depletion_metrics([], unit_weight_g=100.0)
        self.assertEqual(empty.status, "insufficient data")
        self.assertIsNone(empty.projected_stockout_at)

        # 1 reading only
        one = compute_depletion_metrics([("2026-12-03T09:00:00+00:00", 1000.0)], unit_weight_g=100.0)
        self.assertEqual(one.status, "insufficient data")
        self.assertEqual(one.estimated_units, 10.0)
        self.assertIsNone(one.projected_stockout_at)

        # Only a restock interval
        restock_only = compute_depletion_metrics(
            [("2026-12-03T09:00:00+00:00", 1000.0), ("2026-12-03T10:00:00+00:00", 2500.0)],
            unit_weight_g=100.0,
        )
        self.assertEqual(restock_only.status, "insufficient data")
        self.assertEqual(restock_only.restock_intervals_ignored, 1)

        # Flat weight (0 depletion)
        flat = compute_depletion_metrics(
            [
                ("2026-12-03T09:00:00+00:00", 1000.0),
                ("2026-12-03T10:00:00+00:00", 1000.0),
                ("2026-12-03T11:00:00+00:00", 1000.0),
            ],
            unit_weight_g=100.0,
        )
        self.assertEqual(flat.status, "insufficient data")
        self.assertIsNone(flat.projected_stockout_at)

    def test_ignores_long_overnight_gap(self) -> None:
        # 20-hour offline/overnight gap should not dilute the live 200 g/hr rate
        readings = [
            ("2026-12-02T12:00:00+00:00", 5000.0),
            ("2026-12-03T08:00:00+00:00", 4800.0),  # 20h gap -> ignored
            ("2026-12-03T09:00:00+00:00", 4600.0),  # 1h -> 200 g/hr
            ("2026-12-03T10:00:00+00:00", 4400.0),  # 1h -> 200 g/hr
        ]
        m = compute_depletion_metrics(readings, unit_weight_g=100.0)
        self.assertEqual(m.status, "ok")
        self.assertEqual(m.depletion_rate_g_per_hr, 200.0)
        self.assertEqual(m.depleting_intervals_used, 2)


class TestDepletionAPI(unittest.TestCase):
    """Verify /analytics/stock and /sensors/{sensor_id}/status endpoints."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "test_depletion.db"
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

    def test_stock_endpoints_with_simulated_stream(self) -> None:
        # Initially each seeded sensor has only 1 reading -> insufficient data
        initial = self.client.get("/analytics/stock")
        self.assertEqual(initial.status_code, 200)
        self.assertTrue(all(item["status"] == "insufficient data" for item in initial.json()))

        # Send SIMULATED scenario stream
        events = build_all_scenarios(steps=12)
        run_simulation(self.client, events, delay_seconds=0.0)

        after = self.client.get("/analytics/stock")
        self.assertEqual(after.status_code, 200)
        by_id = {item["sensor_id"]: item for item in after.json()}
        self.assertEqual(by_id["ESP32-SIM-01"]["status"], "ok")
        self.assertGreater(by_id["ESP32-SIM-01"]["depletion_rate_g_per_hr"], 0)
        self.assertGreaterEqual(by_id["ESP32-SIM-02"]["restock_intervals_ignored"], 1)

        single = self.client.get("/sensors/ESP32-SIM-02/status")
        self.assertEqual(single.status_code, 200)
        self.assertEqual(single.json()["product_name"], "Beans [SIMULATED]")

        missing = self.client.get("/sensors/DOES-NOT-EXIST/status")
        self.assertEqual(missing.status_code, 404)


if __name__ == "__main__":
    unittest.main()
