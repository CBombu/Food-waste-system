"""Unit and API tests for official DOA crop calendar and natural-cycle filter."""

import unittest

from fastapi.testclient import TestClient

from backend.app import app
from backend.crop_advisory.crop_calendar import (
    CROP_CALENDAR,
    apply_natural_cycle_filter,
)
from backend.crop_advisory.scarcity import ScarcityResult


def _mock_scarcity(item: str, score: float) -> ScarcityResult:
    return ScarcityResult(
        item=item,
        market="Dambulla",
        price_type="Wholesale",
        as_of_week="2026-06-08",
        latest_price_lkr=300.0,
        baseline_price_lkr=150.0,
        forward_4_8w_baseline_lkr=160.0,
        ratio_to_baseline=2.0,
        excess_4w_trend_pct=25.0,
        scarcity_score=score,
        scarcity_flag=score >= 40.0,
        reason="Test scarcity entry",
    )


class TestNaturalCycleFilter(unittest.TestCase):
    """Verify DOA metadata honesty (UNKNOWNs) and post-scarcity filtering."""

    def test_all_doa_urls_are_official_domain(self) -> None:
        for entry in CROP_CALENDAR.values():
            self.assertTrue(len(entry.source_urls) >= 1)
            for url in entry.source_urls:
                self.assertTrue(url.startswith("https://doa.gov.lk/"), f"Non-DOA URL: {url}")

        self.assertEqual(CROP_CALENDAR["Lime"].seasons, ("UNKNOWN",))
        self.assertEqual(CROP_CALENDAR["Lime"].growing_duration_days, "UNKNOWN")
        self.assertEqual(CROP_CALENDAR["Brinjal"].seasons, ("UNKNOWN",))

    def test_filter_preserves_scarcity_order_and_respects_district_and_month(self) -> None:
        ranked = [
            _mock_scarcity("Potato (Imp)", 90.0),      # Imported -> EXCLUDED
            _mock_scarcity("Beans", 80.0),             # Badulla Nov -> VIABLE
            _mock_scarcity("Pumpkin", 70.0),           # Yala only -> EXCLUDED in Nov (Maha)
            _mock_scarcity("Lime", 60.0),              # Unknown DOA calendar -> UNKNOWN
        ]
        res = apply_natural_cycle_filter(ranked, district="Badulla", target_month=11)
        self.assertEqual([r.item for r in res], ["Potato (Imp)", "Beans", "Pumpkin", "Lime"])
        by_item = {r.item: r for r in res}
        self.assertEqual(by_item["Potato (Imp)"].eligibility, "EXCLUDED")
        self.assertEqual(by_item["Beans"].eligibility, "VIABLE")
        self.assertEqual(by_item["Pumpkin"].eligibility, "EXCLUDED")
        self.assertEqual(by_item["Lime"].eligibility, "UNKNOWN")

        # Beans in Anuradhapura (not in Badulla/Nuwara Eliya/Matale/Kandy) must be EXCLUDED
        anura = apply_natural_cycle_filter([_mock_scarcity("Beans", 80.0)], district="Anuradhapura", target_month=11)
        self.assertEqual(anura[0].eligibility, "EXCLUDED")

    def test_viable_crops_endpoint(self) -> None:
        with TestClient(app) as client:
            resp = client.get("/advisory/viable-crops?district=Badulla&month=3&market=Dambulla&type=Wholesale")
            self.assertEqual(resp.status_code, 200)
            items = resp.json()
            self.assertGreater(len(items), 5)
            # Scarcity scores remain sorted descending after filter
            scores = [x["scarcity_score"] for x in items]
            self.assertEqual(scores, sorted(scores, reverse=True))
            # Check Beans is VIABLE in Badulla in March (Yala Mar-Apr)
            beans = next(x for x in items if x["item"] == "Beans")
            self.assertEqual(beans["eligibility"], "VIABLE")


if __name__ == "__main__":
    unittest.main()
