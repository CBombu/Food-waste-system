"""API tests for product registration and weight reading validation."""

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.app import app
from backend.database import Base, get_db
from backend.seed_db import seed_simulated_data


class TestShelfMonitoringAPI(unittest.TestCase):
    """Test FastAPI endpoints against an isolated temporary SQLite database."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "test_api.db"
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

    def test_docs_and_health(self) -> None:
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")

        docs = self.client.get("/docs")
        self.assertEqual(docs.status_code, 200)
        self.assertIn("Swagger UI", docs.text)

        report = self.client.get("/analytics/weekly-report", headers={"Origin": "http://localhost:5173"})
        self.assertEqual(report.status_code, 200)
        self.assertEqual(report.json()["mode"], "SIMULATED")
        self.assertEqual(report.headers.get("access-control-allow-origin"), "http://localhost:5173")

    def test_register_and_list_product(self) -> None:
        payload = {
            "name": "Cabbage [SIMULATED]",
            "category": "vegetable",
            "unit_weight_g": 450.0,
            "supplier_lead_time_hours": 24.0,
            "expected_sales_rate_g_per_hr": 250.0,
            "is_simulated": 1,
        }
        created = self.client.post("/products", json=payload)
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["name"], "Cabbage [SIMULATED]")

        listed = self.client.get("/products")
        self.assertEqual(listed.status_code, 200)
        names = [p["name"] for p in listed.json()]
        self.assertIn("Cabbage [SIMULATED]", names)

    def test_accepts_valid_reading(self) -> None:
        ts = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        resp = self.client.post(
            "/readings",
            json={"sensor_id": "ESP32-SIM-01", "timestamp": ts, "weight_g": 9600.0, "is_simulated": 1},
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.json()["weight_g"], 9600.0)

    def test_rejects_missing_negative_duplicate_future_and_unknown(self) -> None:
        past_ts = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()

        # 1. Missing field (weight_g omitted)
        missing = self.client.post("/readings", json={"sensor_id": "ESP32-SIM-01", "timestamp": past_ts})
        self.assertEqual(missing.status_code, 422)

        # 2. Negative weight
        negative = self.client.post(
            "/readings",
            json={"sensor_id": "ESP32-SIM-01", "timestamp": past_ts, "weight_g": -10.0},
        )
        self.assertEqual(negative.status_code, 422)
        self.assertIn("cannot be negative", negative.text)

        # 3. Future timestamp
        future_ts = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
        future = self.client.post(
            "/readings",
            json={"sensor_id": "ESP32-SIM-01", "timestamp": future_ts, "weight_g": 5000.0},
        )
        self.assertEqual(future.status_code, 422)
        self.assertIn("future", future.text.lower())

        # 4. Unknown sensor
        unknown = self.client.post(
            "/readings",
            json={"sensor_id": "UNKNOWN-99", "timestamp": past_ts, "weight_g": 5000.0},
        )
        self.assertEqual(unknown.status_code, 404)
        self.assertIn("not registered", unknown.text)

        # 5. Duplicate reading (same sensor_id + timestamp)
        first = self.client.post(
            "/readings",
            json={"sensor_id": "ESP32-SIM-01", "timestamp": past_ts, "weight_g": 9500.0},
        )
        self.assertEqual(first.status_code, 201)
        dup = self.client.post(
            "/readings",
            json={"sensor_id": "ESP32-SIM-01", "timestamp": past_ts, "weight_g": 9400.0},
        )
        self.assertEqual(dup.status_code, 409)
        self.assertIn("Duplicate", dup.text)


if __name__ == "__main__":
    unittest.main()
