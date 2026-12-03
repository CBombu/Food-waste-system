"""Unit tests for the leak-free historical backtest and classification metrics."""

import unittest

import pandas as pd

from backend.crop_advisory.backtest import (
    compute_classification_metrics,
    run_historical_backtest,
)


class TestHistoricalBacktest(unittest.TestCase):
    """Verify metric math and walk-forward backtest execution without leakage."""

    def test_classification_metrics_exact_counts(self) -> None:
        y_true = [True, True, False, False, True]
        y_pred = [True, False, True, False, True]
        m = compute_classification_metrics("test", y_true, y_pred)
        self.assertEqual((m.tp, m.fp, m.fn, m.tn), (2, 1, 1, 1))
        self.assertAlmostEqual(m.precision, 2 / 3, places=3)
        self.assertAlmostEqual(m.recall, 2 / 3, places=3)
        self.assertAlmostEqual(m.false_alarm_rate, 0.5, places=3)

    def test_walk_forward_backtest_runs_on_synthetic_multiyear_series(self) -> None:
        rows = []
        # 2 prior baseline years (2021, 2022) + test year 2023 (16 weekly dates)
        for yr in (2021, 2022):
            for dt in pd.date_range(f"{yr}-01-04", periods=20, freq="7D"):
                rows.append((dt.strftime("%Y-%m-%d"), "Carrot", "Wholesale", "Dambulla", 100.0))

        # 2023 rises from 110 -> 200 across 16 weeks (triggers surge 4-8w ahead early on)
        for i, dt in enumerate(pd.date_range("2023-01-02", periods=16, freq="7D")):
            price = 110.0 + i * 10.0
            rows.append((dt.strftime("%Y-%m-%d"), "Carrot", "Wholesale", "Dambulla", price))

        df = pd.DataFrame(rows, columns=["Date", "Item", "Type", "Market", "Price"])
        records_df, sc_m, nv_m, item_df = run_historical_backtest(df, min_prior_years=2)

        self.assertGreater(len(records_df), 0)
        self.assertEqual(sc_m.evaluated_weeks, len(records_df))
        self.assertEqual(nv_m.evaluated_weeks, len(records_df))
        self.assertEqual(list(item_df["item"]), ["Carrot"])


if __name__ == "__main__":
    unittest.main()
