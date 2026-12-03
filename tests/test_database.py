"""Unit tests for SQLAlchemy models and database seeding."""

import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models import Reading
from backend.seed_db import seed_simulated_data


class TestDatabaseSchemaAndSeed(unittest.TestCase):
    """Verify table creation, simulated seeding, and constraint enforcement."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "test_food_waste.db"
        self.engine = create_engine(f"sqlite:///{db_path.as_posix()}")

        @event.listens_for(self.engine, "connect")
        def _fk_pragma(conn, _rec) -> None:
            cur = conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()

        Base.metadata.create_all(bind=self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def tearDown(self) -> None:
        self.engine.dispose()
        self.tmpdir.cleanup()

    def test_seed_is_idempotent(self) -> None:
        with self.Session() as db:
            counts_first = seed_simulated_data(db)
            counts_second = seed_simulated_data(db)

        self.assertEqual(counts_first, {"stores": 1, "aisles": 2, "shelves": 4, "products": 4, "sensors": 4, "readings": 4})
        self.assertEqual(counts_second, counts_first)

    def test_rejects_negative_weight_and_duplicate_reading(self) -> None:
        with self.Session() as db:
            seed_simulated_data(db)

            # Negative weight must fail CheckConstraint
            db.add(Reading(sensor_id="ESP32-SIM-01", timestamp="2026-12-03T08:05:00+00:00", weight_g=-5.0, is_simulated=1))
            with self.assertRaises(IntegrityError):
                db.commit()
            db.rollback()

            # Duplicate (sensor_id, timestamp) must fail UniqueConstraint
            existing_ts = db.query(Reading.timestamp).filter(Reading.sensor_id == "ESP32-SIM-01").first()[0]
            db.add(Reading(sensor_id="ESP32-SIM-01", timestamp=existing_ts, weight_g=9500.0, is_simulated=1))
            with self.assertRaises(IntegrityError):
                db.commit()
            db.rollback()


if __name__ == "__main__":
    unittest.main()
