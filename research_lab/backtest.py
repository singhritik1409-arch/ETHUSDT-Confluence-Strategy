"""Simple, transparent OHLCV close-to-close baseline backtester.

This is not an exchange execution simulator. Signals are shifted one bar;
turnover costs are charged when target exposure changes. Contract multipliers,
funding, roll costs and market-specific calendars need separate modeling.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from .strategies import donchian_breakout, zscore_mean_reversion


def load_ohlcv(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="raise")
    df = df.sort_values("timestamp").drop_duplicates("timestamp").set_index("timestamp")
    for col in ("open", "high", "low", "close", "volume"):
        df[col] = pd.to_numeric(df[col], errors="raise")
    if (df[["open", "high", "low", "close"]] <= 0).any().any():
        raise ValueError("OHLC prices must be positive")
    if (df["volume"] < 0).any():
        raise ValueError("Volume cannot be negative")
    if (df["high"] < df[["open", "close", "low"]].max(axis=1)).any():
        raise ValueError("Found high below open/close/low")
    if (df["low"] > df[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError("Found low above open/close/high")
    return df


def run_backtest(
    df: pd.DataFrame,
    strategy: str,
    cost_bps: float = 2.0,
    slippage_bps: float = 1.0,
    bars_per_year: int = 252,
) -> tuple[pd.DataFrame, dict]:
    if cost_bps < 0 or slippage_bps < 0 or bars_per_year <= 0:
        raise ValueError("Costs must be non-negative and bars_per_year positive")
    if len(df) < 5:
        raise ValueError("At least five bars are required")

    if strategy == "donchian":
        signal = donchian_breakout(df["close"])
    elif strategy == "mean_reversion":
        signal = zscore_mean_reversion(df["close"])
    else:
        raise ValueError("strategy must be 'donchian' or 'mean_reversion'")

    # Signal from completed bar t is held from bar t+1.
    position = signal.shift(1).fillna(0.0)
    asset_returns = df["close"].pct_change().fillna(0.0)
    turnover = position.diff().abs().fillna(position.abs())
    one_way_cost = (cost_bps + slippage_bps) / 10_000.0
    net_returns = position * asset_returns - turnover * one_way_cost

    equity = (1.0 + net_returns).cumprod()
    drawdown = equity / equity.cummax() - 1.0
    n = len(net_returns)
    years = n / bars_per_year
    total_return = float(equity.iloc[-1] - 1.0)
    cagr = float(equity.iloc[-1] ** (1.0 / years) - 1.0) if years > 0 and equity.iloc[-1] > 0 else float("nan")
    vol = float(net_returns.std(ddof=1) * np.sqrt(bars_per_year))
    sharpe = float(net_returns.mean() / net_returns.std(ddof=1) * np.sqrt(bars_per_year)) if net_returns.std(ddof=1) > 0 else float("nan")
    gains = float(net_returns[net_returns > 0].sum())
    losses = float(-net_returns[net_returns < 0].sum())
    metrics = {
        "strategy": strategy,
        "bars": n,
        "total_return_pct": round(total_return * 100, 3),
        "cagr_pct": round(cagr * 100, 3) if np.isfinite(cagr) else None,
        "annualized_volatility_pct": round(vol * 100, 3),
        "sharpe": round(sharpe, 3) if np.isfinite(sharpe) else None,
        "max_drawdown_pct": round(float(drawdown.min()) * 100, 3),
        "profit_factor": round(gains / losses, 3) if losses > 0 else None,
        "exposure_pct": round(float((position != 0).mean()) * 100, 2),
        "turnover_units": round(float(turnover.sum()), 3),
        "cost_bps_per_turnover": cost_bps + slippage_bps,
    }
    result = pd.DataFrame({
        "close": df["close"],
        "signal": signal,
        "position_next_bar": position,
        "asset_return": asset_returns,
        "turnover": turnover,
        "net_return": net_returns,
        "equity": equity,
        "drawdown": drawdown,
    })
    return result, metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", required=True, help="CSV with timestamp,open,high,low,close,volume")
    parser.add_argument("--strategy", choices=["donchian", "mean_reversion"], default="donchian")
    parser.add_argument("--cost-bps", type=float, default=2.0)
    parser.add_argument("--slippage-bps", type=float, default=1.0)
    parser.add_argument("--bars-per-year", type=int, default=252)
    parser.add_argument("--output", default="research_backtest.csv")
    args = parser.parse_args()

    df = load_ohlcv(args.csv)
    result, metrics = run_backtest(df, args.strategy, args.cost_bps, args.slippage_bps, args.bars_per_year)
    result.to_csv(args.output)
    print(pd.Series(metrics).to_string())
    print(f"Saved bar-level results to {args.output}")


if __name__ == "__main__":
    main()
