"""Unit tests for weekly price aggregation and zero-leakage seasonal baseline."""

import unittest
from pathlib import Path

import pandas as pd

from backend.crop_advisory.baseline import (
    DEFAULT_PRICE_CSV,
    build_weekly_series,
    compute_past_only_baseline,
    load_processed_prices,
)


class TestWeeklyPriceAndBaseline(unittest.TestCase):
    """Verify weekly aggregation, past-only calculation, and no future leakage."""

    def _sample_daily_df(self) -> pd.DataFrame:
        # Three prior years (2020, 2021, 2022) in ISO week 10, plus target 2023 week 10
        # and a deliberately extreme future 2024 week 10 that must NEVER leak into 2023.
        rows = [
            ("2020-03-02", "Carrot", "Wholesale", "Dambulla", 100.0),
            ("2020-03-03", "Carrot", "Wholesale", "Dambulla", 120.0),  # week median = 110.0
            ("2021-03-08", "Carrot", "Wholesale", "Dambulla", 140.0),  # week median = 140.0
            ("2022-03-07", "Carrot", "Wholesale", "Dambulla", 160.0),  # week median = 160.0
            ("2023-03-06", "Carrot", "Wholesale", "Dambulla", 280.0),  # target week
            ("2024-03-04", "Carrot", "Wholesale", "Dambulla", 99999.0),  # future extreme
        ]
        return pd.DataFrame(rows, columns=["Date", "Item", "Type", "Market", "Price"])

    def test_weekly_median_and_past_only_baseline(self) -> None:
        daily = self._sample_daily_df()
        weekly = build_weekly_series(daily)
        res = compute_past_only_baseline(weekly, week_window=1)

        # First year (2020) has no prior years -> insufficient baseline
        row_2020 = res[res["iso_year"] == 2020].iloc[0]
        self.assertEqual(row_2020["weekly_price_lkr"], 110.0)
        self.assertEqual(row_2020["status"], "insufficient baseline")
        self.assertEqual(row_2020["prior_years_count"], 0)

        # 2023 uses ONLY 2020 (110), 2021 (140), 2022 (160) -> median = 140.0
        row_2023 = res[res["iso_year"] == 2023].iloc[0]
        self.assertEqual(row_2023["status"], "ok")
        self.assertEqual(row_2023["prior_years_count"], 3)
        self.assertEqual(row_2023["baseline_price_lkr"], 140.0)
        self.assertEqual(row_2023["ratio_to_baseline"], 2.0)

    def test_zero_future_data_leakage(self) -> None:
        daily = self._sample_daily_df()

        # Baseline computed with full dataset vs truncated at 2023-12-31
        full_baseline = compute_past_only_baseline(build_weekly_series(daily))
        past_only = compute_past_only_baseline(build_weekly_series(daily, as_of_date="2023-12-31"))

        b_full_2023 = full_baseline[full_baseline["iso_year"] <= 2023].reset_index(drop=True)
        b_past_2023 = past_only.reset_index(drop=True)
        pd.testing.assert_frame_equal(b_full_2023, b_past_2023)

    def test_real_processed_csv_smoke(self) -> None:
        self.assertTrue(Path(DEFAULT_PRICE_CSV).exists())
        daily = load_processed_prices()
        carrot = daily[(daily["Item"] == "Carrot") & (daily["Market"] == "Dambulla") & (daily["Type"] == "Wholesale")]
        weekly = build_weekly_series(carrot)
        res = compute_past_only_baseline(weekly)

        self.assertGreater(len(res), 400)
        self.assertTrue((res[res["iso_year"] == 2016]["status"] == "insufficient baseline").all())
        recent = res[res["iso_year"] >= 2020]
        self.assertTrue((recent["status"] == "ok").all())
        self.assertTrue((recent["prior_years_count"] >= 2).all())


class TestBaselineAPI(unittest.TestCase):
    """Verify /advisory/baseline FastAPI endpoint."""

    def test_baseline_endpoint_carrot_dambulla(self) -> None:
        from fastapi.testclient import TestClient
        from backend.app import app

        with TestClient(app) as client:
            resp = client.get("/advisory/baseline?item=Carrot&market=Dambulla&type=Wholesale&as_of_date=2024-01-31&limit=5")
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertEqual(len(data), 5)
            self.assertTrue(all(row["week_start"] <= "2024-01-31" for row in data))
            self.assertEqual(data[-1]["status"], "ok")


if __name__ == "__main__":
    unittest.main()
