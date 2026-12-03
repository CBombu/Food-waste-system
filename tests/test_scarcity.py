"""Unit and API tests for 4-to-8-week scarcity scoring."""

import unittest

import pandas as pd
from fastapi.testclient import TestClient

from backend.app import app
from backend.crop_advisory.scarcity import compute_scarcity_ranking


class TestScarcityEngine(unittest.TestCase):
    """Verify scarcity scoring, explainable reasons, and zero future leakage."""

    def _synthetic_daily_prices(self) -> pd.DataFrame:
        # 2 prior years (2021, 2022) with flat Rs 100/kg baseline for both Carrot and Pumpkin,
        # plus 2023 weeks 7-10 where Carrot surges to Rs 220/kg while Pumpkin stays at Rs 95/kg,
        # plus extreme 2024 data that must NOT leak into 2023.
        rows = []
        for yr in (2021, 2022):
            for wk_day in ("02-15", "02-22", "03-01", "03-08", "04-05", "04-12"):
                rows.append((f"{yr}-{wk_day}", "Carrot", "Wholesale", "Dambulla", 100.0))
                rows.append((f"{yr}-{wk_day}", "Pumpkin", "Wholesale", "Dambulla", 100.0))

        # 2023: Carrot surges (120 -> 150 -> 190 -> 220); Pumpkin stays calm (100 -> 98 -> 96 -> 95)
        for dt, price in [("2023-02-13", 120.0), ("2023-02-20", 150.0), ("2023-02-27", 190.0), ("2023-03-06", 220.0)]:
            rows.append((dt, "Carrot", "Wholesale", "Dambulla", price))
        for dt, price in [("2023-02-13", 100.0), ("2023-02-20", 98.0), ("2023-02-27", 96.0), ("2023-03-06", 95.0)]:
            rows.append((dt, "Pumpkin", "Wholesale", "Dambulla", price))

        # Future 2024 spike for Pumpkin (must NOT leak into as_of_date="2023-03-10")
        rows.append(("2024-03-04", "Pumpkin", "Wholesale", "Dambulla", 9999.0))
        return pd.DataFrame(rows, columns=["Date", "Item", "Type", "Market", "Price"])

    def test_surging_crop_scores_higher_than_calm_crop(self) -> None:
        df = self._synthetic_daily_prices()
        ranked = compute_scarcity_ranking(df, as_of_date="2023-03-10", market="Dambulla", price_type="Wholesale")
        self.assertEqual(len(ranked), 2)
        self.assertEqual(ranked[0].item, "Carrot")
        self.assertTrue(ranked[0].scarcity_flag)
        self.assertGreater(ranked[0].scarcity_score, 50.0)
        self.assertEqual(ranked[1].item, "Pumpkin")
        self.assertFalse(ranked[1].scarcity_flag)
        self.assertLess(ranked[1].scarcity_score, 10.0)

    def test_zero_future_data_leakage(self) -> None:
        df_with_future = self._synthetic_daily_prices()
        df_no_future = df_with_future[df_with_future["Date"] <= "2023-03-10"].copy()

        r1 = compute_scarcity_ranking(df_with_future, as_of_date="2023-03-10")
        r2 = compute_scarcity_ranking(df_no_future, as_of_date="2023-03-10")
        self.assertEqual(r1, r2)

    def test_scarcity_api_endpoint_on_real_csv(self) -> None:
        with TestClient(app) as client:
            resp = client.get("/advisory/scarcity?market=Dambulla&type=Wholesale&as_of_date=2024-01-22&limit=5")
            self.assertEqual(resp.status_code, 200)
            items = resp.json()
            self.assertEqual(len(items), 5)
            # Scores must be descending and include plain-English reason
            scores = [x["scarcity_score"] for x in items]
            self.assertEqual(scores, sorted(scores, reverse=True))
            self.assertTrue(all("seasonal norm" in x["reason"] for x in items))


if __name__ == "__main__":
    unittest.main()
