"""Unit tests for the SIMULATED ESP32 sensor simulator and API integration."""

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.app import app
from backend.database import Base, get_db
from backend.models import Reading
from backend.seed_db import seed_simulated_data
from simulator.sensor_sim import build_all_scenarios, run_simulation


class TestSensorSimulator(unittest.TestCase):
    """Verify all 5 SIMULATED scenarios and end-to-end API ingestion."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "test_sim.db"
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
        self.TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        with self.TestingSession() as db:
            seed_simulated_data(db)

        def override_get_db():
            db = self.TestingSession()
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

    def test_build_all_scenarios_contains_expected_patterns(self) -> None:
        events = build_all_scenarios(steps=24)
        scenarios = {e.scenario for e in events}
        self.assertTrue(
            {
                "normal_sales",
                "restock",
                "slow_sales",
                "missing_readings",
                "bad_values_missing",
                "bad_values_negative",
                "bad_values_future",
                "bad_values_duplicate",
            }.issubset(scenarios)
        )

        # Restock scenario must include an upward jump (+4000 g)
        restock_weights = [e.payload["weight_g"] for e in events if e.scenario == "restock"]
        self.assertGreater(max(b - a for a, b in zip(restock_weights, restock_weights[1:])), 3000.0)

        # Missing readings skips 3 out of 24 ticks -> 21 readings
        missing_events = [e for e in events if e.scenario == "missing_readings"]
        self.assertEqual(len(missing_events), 21)

        # Every simulated payload has is_simulated == 1
        self.assertTrue(all(e.payload.get("is_simulated") == 1 for e in events))

    def test_run_simulation_stores_valid_and_rejects_bad_values(self) -> None:
        events = build_all_scenarios(steps=12)
        # 12 + 12 + 12 + 9 (missing skips steps 8,9,10) = 45 valid + 4 bad = 49 total
        summary = run_simulation(self.client, events, delay_seconds=0.0)
        self.assertEqual(summary["accepted"], 45)
        self.assertEqual(summary["rejected"], 4)
        self.assertEqual(summary["unexpected"], 0)

        with self.TestingSession() as db:
            # 4 initial seeded readings + 45 simulated readings = 49
            total_rows = db.query(Reading).count()
            sim_rows = db.query(Reading).filter(Reading.is_simulated == 1).count()
            self.assertEqual(total_rows, 49)
            self.assertEqual(sim_rows, 49)


if __name__ == "__main__":
    unittest.main()
