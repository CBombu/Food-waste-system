"""Unit and API tests for SIMULATED farmer profiles and ranked crop matching."""

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.app import app
from backend.crop_advisory.crop_calendar import FilteredCropCandidate
from backend.crop_advisory.matching import rank_crops_for_farmer
from backend.database import Base, get_db
from backend.seed_db import seed_simulated_data


class TestFarmerMatching(unittest.TestCase):
    """Verify farmer matching, rotation bonus, non-mandatory flag, and mock SMS."""

    def test_ranks_2_to_3_viable_options_with_reasons_and_simulated_sms(self) -> None:
        candidates = [
            FilteredCropCandidate(
                item="Carrot",
                market="Dambulla",
                scarcity_score=70.0,
                scarcity_flag=True,
                scarcity_reason="High",
                eligibility="VIABLE",
                filter_reason="All cool zones",
                growing_duration_days="110",
                seasons=("Maha", "Yala"),
                source_urls=("https://doa.gov.lk/hordi-crop-carrot/",),
            ),
            FilteredCropCandidate(
                item="Beans",
                market="Dambulla",
                scarcity_score=65.0,
                scarcity_flag=True,
                scarcity_reason="Medium-high",
                eligibility="VIABLE",
                filter_reason="Badulla Mar-Apr",
                growing_duration_days="45-60",
                seasons=("Maha", "Yala"),
                source_urls=("https://doa.gov.lk/hordi-crop-bean/",),
            ),
            FilteredCropCandidate(
                item="Tomato",
                market="Dambulla",
                scarcity_score=50.0,
                scarcity_flag=True,
                scarcity_reason="Medium",
                eligibility="VIABLE",
                filter_reason="All except upcountry wet",
                growing_duration_days="UNKNOWN",
                seasons=("Maha", "Yala"),
                source_urls=("https://doa.gov.lk/hordi-crop-tomato/",),
            ),
            FilteredCropCandidate(
                item="Pumpkin",
                market="Dambulla",
                scarcity_score=95.0,
                scarcity_flag=True,
                scarcity_reason="Highest score but EXCLUDED in Maha",
                eligibility="EXCLUDED",
                filter_reason="Outside Yala window",
                growing_duration_days="75-80",
                seasons=("Yala",),
                source_urls=("https://doa.gov.lk/hordi-crop-pumpkin/",),
            ),
        ]

        # Farmer already grew Carrot -> Beans gets rotation bonus (+15 vs +5) and beats Carrot!
        recs = rank_crops_for_farmer(
            farmer_name="Kamal Perera [SIMULATED]",
            district="Badulla",
            land_extent_acres=1.5,
            irrigation_type="irrigated",
            past_crops="Carrot, Cabbage",
            filtered_candidates=candidates,
            max_suggestions=3,
            is_simulated=1,
        )
        self.assertEqual(len(recs), 3)
        self.assertEqual([r.rank for r in recs], [1, 2, 3])
        self.assertNotIn("Pumpkin", [r.crop_name for r in recs])
        self.assertEqual(recs[0].crop_name, "Beans")
        self.assertTrue(all(r.non_mandatory for r in recs))
        self.assertTrue(all("[SIMULATED]" in r.mock_sms_text for r in recs))
        self.assertTrue(all("final planting decision remains with the farmer" in r.reason for r in recs))


class TestFarmerAdvisoryAPI(unittest.TestCase):
    """Verify /advisory/farmers and /advisory/farmers/{id}/recommendations."""

    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tmpdir.name) / "test_farmers.db"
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

    def test_list_farmers_and_get_recommendations(self) -> None:
        farmers = self.client.get("/advisory/farmers")
        self.assertEqual(farmers.status_code, 200)
        self.assertEqual(len(farmers.json()), 5)
        self.assertTrue(all("[SIMULATED]" in f["name"] for f in farmers.json()))

        first_id = farmers.json()[0]["id"]
        recs = self.client.get(f"/advisory/farmers/{first_id}/recommendations?month=3&limit=3")
        self.assertEqual(recs.status_code, 200)
        body = recs.json()
        self.assertGreaterEqual(len(body["recommendations"]), 2)
        self.assertLessEqual(len(body["recommendations"]), 3)
        self.assertTrue(all(r["non_mandatory"] for r in body["recommendations"]))

        missing = self.client.get("/advisory/farmers/9999/recommendations")
        self.assertEqual(missing.status_code, 404)


if __name__ == "__main__":
    unittest.main()
