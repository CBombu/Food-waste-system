"""API tests for logging and listing planting outcomes."""

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.app import app
from backend.database import Base, get_db
from backend.seed_db import seed_simulated_data


class TestPlantingOutcomesAPI(unittest.TestCase):
    """Verify POST and GET /advisory/outcomes validation and persistence."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "test_outcomes.db"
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

    def test_log_and_list_planting_outcome(self) -> None:
        farmers = self.client.get("/advisory/farmers").json()
        farmer_id = farmers[0]["id"]

        created = self.client.post(
            "/advisory/outcomes",
            json={
                "farmer_id": farmer_id,
                "planted_crop": "Beans",
                "planted_date": "2026-12-03",
                "actual_yield_kg": 420.5,
                "notes": "SIMULATED pilot entry",
                "is_simulated": 1,
            },
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["planted_crop"], "Beans")

        listed = self.client.get(f"/advisory/outcomes?farmer_id={farmer_id}")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()), 1)
        self.assertEqual(listed.json()[0]["actual_yield_kg"], 420.5)

    def test_rejects_unknown_farmer_and_negative_yield(self) -> None:
        bad_farmer = self.client.post(
            "/advisory/outcomes",
            json={
                "farmer_id": 9999,
                "planted_crop": "Beans",
                "planted_date": "2026-12-03",
            },
        )
        self.assertEqual(bad_farmer.status_code, 404)

        bad_yield = self.client.post(
            "/advisory/outcomes",
            json={
                "farmer_id": 1,
                "planted_crop": "Beans",
                "planted_date": "2026-12-03",
                "actual_yield_kg": -10.0,
            },
        )
        self.assertEqual(bad_yield.status_code, 422)


if __name__ == "__main__":
    unittest.main()
