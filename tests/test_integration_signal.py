"""Integration tests for anonymised SIMULATED Component A -> Component B demand signal."""

import inspect
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.app import app
from backend.crop_advisory import backtest as backtest_module
from backend.crop_advisory.demand_signal import compute_anonymised_demand_signals
from backend.crop_advisory.scarcity import compute_scarcity_ranking
from backend.database import Base, get_db
from backend.models import Aisle, Product, Reading, Sensor, Shelf, Store
from backend.seed_db import seed_simulated_data


class TestRetailToFarmerSignal(unittest.TestCase):
    """Verify anonymisation, SIMULATED label, live boost, and backtest isolation."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.db_path = Path(self.tmpdir.name) / "test_signal.db"
        self.engine = create_engine(
            f"sqlite:///{self.db_path}",
            connect_args={"check_same_thread": False},
        )
        self.addCleanup(self.engine.dispose)

        @event.listens_for(self.engine, "connect")
        def _fk_on(dbapi_conn, _rec):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)

        with self.SessionLocal() as db:
            seed_simulated_data(db)
            product = Product(
                name="Carrot [SIMULATED]",
                category="root",
                unit_weight_g=120.0,
                supplier_lead_time_hours=12.0,
                expected_sales_rate_g_per_hr=400.0,
                is_simulated=1,
            )
            db.add(product)
            db.flush()

            # Two distinct private stores/aisles/shelves/sensors for the same vegetable
            for idx in (1, 2):
                store = Store(name=f"Private Store {idx}", location=f"Secret City {idx}")
                db.add(store)
                db.flush()
                aisle = Aisle(store_id=store.id, name=f"Private Aisle {idx}")
                db.add(aisle)
                db.flush()
                shelf = Shelf(
                    aisle_id=aisle.id,
                    code=f"SHELF-SECRET-{idx}",
                    qr_rfid_tag=f"TAG-SECRET-{idx}",
                )
                db.add(shelf)
                db.flush()

                sensor_id = f"ESP32-PRIVATE-{idx}"
                db.add(
                    Sensor(
                        sensor_id=sensor_id,
                        shelf_id=shelf.id,
                        product_id=product.id,
                        status="active",
                        is_simulated=1,
                    )
                )
                db.flush()

                t0 = datetime(2026, 3, 1, 8, 0, tzinfo=timezone.utc)
                # Two 1-hour drops of 1000 g each => 1000 g/hr (2.5x expected 400 g/hr)
                for hour_offset, weight_g in ((0, 8000.0), (1, 7000.0), (2, 6000.0)):
                    db.add(
                        Reading(
                            sensor_id=sensor_id,
                            timestamp=(t0 + timedelta(hours=hour_offset)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                            weight_g=weight_g,
                            is_simulated=1,
                        )
                    )
            db.commit()

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.addCleanup(app.dependency_overrides.clear)

    def test_signal_is_anonymised_aggregated_and_marked_simulated(self) -> None:
        with TestClient(app) as client:
            resp = client.get("/advisory/demand-signal")
            self.assertEqual(resp.status_code, 200)
            items = resp.json()

        carrot_signals = [s for s in items if s["item"] == "Carrot"]
        self.assertEqual(len(carrot_signals), 1)
        sig = carrot_signals[0]
        self.assertEqual(sig["sensor_count"], 2)
        self.assertEqual(sig["label"], "SIMULATED")
        self.assertEqual(sig["is_simulated"], 1)
        self.assertGreater(sig["demand_ratio"], 1.0)
        self.assertGreater(sig["demand_boost_pts"], 0.0)

        raw_json = json.dumps(items)
        for forbidden in (
            "Private Store",
            "Secret City",
            "Private Aisle",
            "SHELF-SECRET",
            "TAG-SECRET",
            "ESP32-PRIVATE",
            "store_id",
            "store_name",
            "shelf_id",
            "shelf_code",
            "sensor_id",
        ):
            self.assertNotIn(forbidden, raw_json)

    def test_simulated_signal_boosts_live_scarcity_and_farmer_recommendations(self) -> None:
        # Synthetic prices where Carrot sits below 100 so boost is always observable
        rows = []
        for yr in (2021, 2022):
            for wk_day in ("02-15", "02-22", "03-01", "03-08"):
                rows.append((f"{yr}-{wk_day}", "Carrot", "Wholesale", "Dambulla", 100.0))
        for dt, price in [("2023-02-13", 100.0), ("2023-02-20", 105.0), ("2023-02-27", 110.0), ("2023-03-06", 120.0)]:
            rows.append((dt, "Carrot", "Wholesale", "Dambulla", price))
        df = pd.DataFrame(rows, columns=["Date", "Item", "Type", "Market", "Price"])

        with self.SessionLocal() as db:
            signals = {s.item: s for s in compute_anonymised_demand_signals(db)}

        no_sig = compute_scarcity_ranking(df, as_of_date="2023-03-10", market="Dambulla")
        with_sig = compute_scarcity_ranking(
            df,
            as_of_date="2023-03-10",
            market="Dambulla",
            demand_signals=signals,
        )
        self.assertEqual(len(no_sig), 1)
        self.assertEqual(len(with_sig), 1)
        self.assertAlmostEqual(
            with_sig[0].scarcity_score - no_sig[0].scarcity_score,
            signals["Carrot"].demand_boost_pts,
            places=1,
        )
        self.assertIn("SIMULATED retail demand signal", with_sig[0].reason)

        with TestClient(app) as client:
            farmers_resp = client.get("/advisory/farmers")
            self.assertEqual(farmers_resp.status_code, 200)
            farmer_id = farmers_resp.json()[0]["id"]
            rec_with = client.get(
                f"/advisory/farmers/{farmer_id}/recommendations?month=3&market=Dambulla&as_of_date=2024-06-03&include_simulated_demand=true"
            )
            self.assertEqual(rec_with.status_code, 200)
            recs = rec_with.json()["recommendations"]
            self.assertTrue(2 <= len(recs) <= 3)

    def test_backtest_module_strictly_excludes_simulated_demand_signal(self) -> None:
        source = inspect.getsource(backtest_module)
        self.assertNotIn("demand_signal", source)
        self.assertNotIn("retail_demand_signal", source)
        self.assertNotIn("Session", source)


if __name__ == "__main__":
    unittest.main()
