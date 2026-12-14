import unittest

import numpy as np
import pandas as pd

from research_lab.strategies import donchian_breakout, zscore_mean_reversion
from research_lab.backtest import run_backtest


class StrategyTests(unittest.TestCase):
    def test_signal_is_bounded(self):
        close = pd.Series(np.linspace(100, 200, 150))
        signal = donchian_breakout(close, entry_window=10, exit_window=5)
        self.assertTrue(set(signal.dropna().unique()).issubset({-1.0, 0.0, 1.0}))

    def test_mean_reversion_signal_is_bounded(self):
        close = pd.Series(100 + np.sin(np.arange(200) / 4) * 5)
        signal = zscore_mean_reversion(close, window=20, entry_z=1.5, exit_z=0.5)
        self.assertTrue(set(signal.dropna().unique()).issubset({-1.0, 0.0, 1.0}))

    def test_backtest_applies_signal_with_one_bar_lag(self):
        idx = pd.date_range("2024-01-01", periods=80, freq="D", tz="UTC")
        close = pd.Series(np.linspace(100, 140, len(idx)), index=idx)
        df = pd.DataFrame({
            "open": close, "high": close * 1.01, "low": close * 0.99,
            "close": close, "volume": 1000
        }, index=idx)
        result, metrics = run_backtest(df, "donchian", bars_per_year=252)
        self.assertEqual(float(result["position_next_bar"].iloc[0]), 0.0)
        self.assertIn("max_drawdown_pct", metrics)

    def test_costs_reduce_or_preserve_returns(self):
        idx = pd.date_range("2024-01-01", periods=100, freq="D", tz="UTC")
        close = pd.Series(100 + np.arange(100) * 0.5, index=idx)
        df = pd.DataFrame({
            "open": close, "high": close * 1.01, "low": close * 0.99,
            "close": close, "volume": 1000
        }, index=idx)
        no_cost, _ = run_backtest(df, "donchian", 0, 0)
        with_cost, _ = run_backtest(df, "donchian", 5, 5)
        self.assertLessEqual(with_cost["net_return"].sum(), no_cost["net_return"].sum())


if __name__ == "__main__":
    unittest.main()
