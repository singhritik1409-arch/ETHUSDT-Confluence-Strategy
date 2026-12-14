"""Gold Donchian robustness study on daily OHLCV proxy data.

The signal is formed from completed daily closes and applied at the next
session's open. P&L is marked open-to-next-open. Costs are charged per side
on changes in position. This is still a continuous-contract proxy study:
it is not a substitute for individual GC contract data, roll-aware fills,
or exchange-grade tick/settlement records.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / "data/research/cme_gold_continuous_proxy.csv"
OUT = ROOT / "results/gold_donchian"
OUT.mkdir(parents=True, exist_ok=True)

VARIANTS = [
    ("20_10", 20, 10),
    ("20_20", 20, 20),
    ("55_20", 55, 20),
    ("55_ exit10", 55, 10),
    ("50_20", 50, 20),
    ("100_20", 100, 20),
]


def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    needed = {"timestamp", "open", "high", "low", "close", "volume"}
    missing = needed - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="raise")
    df = df.sort_values("timestamp").drop_duplicates("timestamp").set_index("timestamp")
    for col in ("open", "high", "low", "close", "volume"):
        df[col] = pd.to_numeric(df[col], errors="raise")
    df = df.dropna(subset=["open", "high", "low", "close"])
    if (df[["open", "high", "low", "close"]] <= 0).any().any():
        raise ValueError("Gold OHLC must be positive for percentage-return tests")
    if (df["high"] < df[["open", "close", "low"]].max(axis=1)).any():
        raise ValueError("Invalid OHLC: high below another price")
    if (df["low"] > df[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError("Invalid OHLC: low above another price")
    return df


def channel_signal(close: pd.Series, entry: int, exit_: int, side: str = "long") -> pd.Series:
    if entry < 2 or exit_ < 1:
        raise ValueError("Invalid channel lengths")
    prior_high = close.shift(1).rolling(entry, min_periods=entry).max()
    prior_low = close.shift(1).rolling(entry, min_periods=entry).min()
    exit_high = close.shift(1).rolling(exit_, min_periods=exit_).max()
    exit_low = close.shift(1).rolling(exit_, min_periods=exit_).min()
    signal = pd.Series(0.0, index=close.index)
    state = 0.0
    for i in range(len(close)):
        if pd.isna(prior_high.iloc[i]) or pd.isna(prior_low.iloc[i]):
            signal.iloc[i] = 0.0
            continue
        px = close.iloc[i]
        if state == 0:
            if px > prior_high.iloc[i]:
                state = 1.0
            elif side == "long_short" and px < prior_low.iloc[i]:
                state = -1.0
        elif state == 1.0 and px < exit_low.iloc[i]:
            state = 0.0
        elif state == -1.0 and px > exit_high.iloc[i]:
            state = 0.0
        signal.iloc[i] = state
    return signal


def metrics(returns: pd.Series, position: pd.Series, bars_per_year: int = 252) -> dict:
    returns = returns.fillna(0.0)
    equity = (1 + returns).cumprod()
    dd = equity / equity.cummax() - 1
    vol = returns.std(ddof=1)
    gains = returns[returns > 0].sum()
    losses = -returns[returns < 0].sum()
    years = len(returns) / bars_per_year
    cagr = equity.iloc[-1] ** (1 / years) - 1 if years > 0 and equity.iloc[-1] > 0 else np.nan
    return {
        "total_return_pct": round((equity.iloc[-1] - 1) * 100, 3),
        "cagr_pct": round(cagr * 100, 3) if np.isfinite(cagr) else None,
        "annualized_vol_pct": round(vol * np.sqrt(bars_per_year) * 100, 3) if pd.notna(vol) else None,
        "sharpe": round(returns.mean() / vol * np.sqrt(bars_per_year), 3) if pd.notna(vol) and vol > 0 else None,
        "max_drawdown_pct": round(dd.min() * 100, 3),
        "profit_factor_daily": round(gains / losses, 3) if losses > 0 else None,
        "exposure_pct": round((position.abs() > 0).mean() * 100, 2),
        "avg_abs_position": round(position.abs().mean(), 3),
    }


def simulate(df: pd.DataFrame, entry: int, exit_: int, side: str, cost_bps_side: float,
             vol_target: float | None = None, cap: float = 1.0) -> tuple[pd.DataFrame, dict]:
    signal = channel_signal(df["close"], entry, exit_, side)
    # Signal after close t is executed at open t+1; forward return is open[t+1]/open[t]-1.
    raw_position = signal.shift(1).fillna(0.0)
    if vol_target is not None:
        trailing_vol = df["close"].pct_change().rolling(20, min_periods=20).std(ddof=1) * np.sqrt(252)
        scale_at_signal = (vol_target / trailing_vol).clip(upper=cap).replace([np.inf, -np.inf], np.nan).fillna(0.0)
        position = raw_position * scale_at_signal.shift(1).fillna(0.0)
    else:
        position = raw_position.clip(-cap, cap)
    forward_returns = (df["open"].shift(-1) / df["open"] - 1).replace([np.inf, -np.inf], np.nan).fillna(0.0)
    turnover = position.diff().abs().fillna(position.abs())
    net = position * forward_returns - turnover * (cost_bps_side / 10_000.0)
    frame = pd.DataFrame({
        "close": df["close"], "signal_at_close": signal, "position_next_open": position,
        "forward_open_return": forward_returns, "turnover": turnover,
        "net_return": net, "equity": (1 + net).cumprod()
    }, index=df.index)
    return frame, metrics(net, position)


def trade_log(frame: pd.DataFrame) -> pd.DataFrame:
    pos = frame["position_next_open"]
    rows = []
    active = False
    start = None
    side = 0
    equity_start = 1.0
    trade_equity = 1.0
    for ts, row in frame.iterrows():
        p = float(row["position_next_open"])
        if not active and p != 0:
            active, start, side, trade_equity = True, ts, int(np.sign(p)), 1.0
        if active:
            trade_equity *= 1 + float(row["net_return"])
        next_p = pos.shift(-1).loc[ts] if ts != frame.index[-1] else 0.0
        if active and (p == 0 or pd.isna(next_p) or np.sign(next_p) != side):
            rows.append({"entry_bar": start, "exit_bar": ts, "side": "long" if side > 0 else "short",
                         "trade_return_pct": round((trade_equity - 1) * 100, 3)})
            active = False
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=DEFAULT_DATA)
    args = parser.parse_args()
    df = load_data(args.csv)
    all_rows = []
    trade_frames = []
    yearly_rows = []
    for label, entry, exit_ in VARIANTS:
        for side in ("long", "long_short"):
            for cost in (0.0, 1.0, 2.5, 5.0):
                frame, m = simulate(df, entry, exit_, side, cost)
                all_rows.append({"variant": label, "entry": entry, "exit": exit_, "side": side,
                                 "cost_bps_per_side": cost, **m})
                if cost == 2.5:
                    trades = trade_log(frame)
                    if not trades.empty:
                        trades.insert(0, "variant", label)
                        trades.insert(1, "side_mode", side)
                        trade_frames.append(trades)
                    yr = frame["net_return"].groupby(frame.index.year).apply(lambda x: (1 + x).prod() - 1)
                    for year, ret in yr.items():
                        yearly_rows.append({"variant": label, "side_mode": side, "year": int(year),
                                            "return_pct": round(ret * 100, 3)})
    # Buy-and-hold baseline with the same next-open return convention.
    bh = (df["open"].shift(-1) / df["open"] - 1).fillna(0.0)
    all_rows.append({"variant": "buy_hold", "entry": None, "exit": None, "side": "long",
                     "cost_bps_per_side": 0.0, **metrics(bh, pd.Series(1.0, index=df.index))})

    # Chronological fixed-rule walk-forward blocks: no tuning in test blocks.
    wf_rows = []
    n = len(df)
    for test_start in range(int(n * 0.50), n, 756):
        test_end = min(test_start + 756, n)
        if test_end - test_start < 126:
            continue
        # Compute full-history signal to preserve only information available by each date;
        # score only this contiguous, forward test block.
        sub = df.iloc[max(0, test_start - 250):test_end]
        for label, entry, exit_ in (("20_10", 20, 10), ("55_20", 55, 20)):
            frame, _ = simulate(sub, entry, exit_, "long", 2.5)
            offset = test_start - max(0, test_start - 250)
            scored = frame.iloc[offset:]
            m = metrics(scored["net_return"], scored["position_next_open"])
            wf_rows.append({"test_start": str(df.index[test_start].date()),
                            "test_end": str(df.index[test_end - 1].date()),
                            "variant": label, **m})
    # 10% volatility-targeted versions for fixed 20/10 and 55/20.
    vol_rows = []
    for label, entry, exit_ in (("20_10", 20, 10), ("55_20", 55, 20)):
        for cap in (0.5, 1.0):
            frame, m = simulate(df, entry, exit_, "long", 2.5, vol_target=0.10, cap=cap)
            vol_rows.append({"variant": label, "vol_target_pct": 10, "max_leverage": cap, **m})
    pd.DataFrame(all_rows).to_csv(OUT / "variant_cost_sensitivity.csv", index=False)
    pd.DataFrame(wf_rows).to_csv(OUT / "walk_forward_blocks.csv", index=False)
    pd.DataFrame(vol_rows).to_csv(OUT / "volatility_sizing.csv", index=False)
    pd.DataFrame(yearly_rows).to_csv(OUT / "calendar_year_returns.csv", index=False)
    if trade_frames:
        pd.concat(trade_frames, ignore_index=True).to_csv(OUT / "trade_log.csv", index=False)
    methodology = {
        "dataset": str(args.csv), "rows": len(df), "start": str(df.index.min()),
        "end": str(df.index.max()), "variants": [{"name": x[0], "entry": x[1], "exit": x[2]} for x in VARIANTS],
        "sides": ["long", "long_short"], "cost_bps_per_side": [0, 1, 2.5, 5],
        "execution": "signal from close t; enter/exit at open t+1; mark open-to-next-open",
        "walk_forward": "fixed 20/10 and 55/20, contiguous 3-year test blocks beginning after first 50% history; no parameter fitting",
        "volatility_sizing": "20-session trailing close-return volatility; 10% annual target; position cap 0.5x or 1.0x",
        "limitations": [
            "Yahoo GC=F continuous futures proxy; individual contract mapping and actual roll fills not reconstructed",
            "no exchange settlement prices, bid/ask quotes, intraday stop fills, commissions, margin funding or taxes",
            "per-side bps costs are sensitivity assumptions, not broker-verified GC execution costs",
            "one contract has 100 troy ounces and minimum tick $0.10/oz = $10 per contract; micro gold differs",
            "close-based breakout is intentionally delayed to next open to avoid lookahead"
        ]
    }
    (OUT / "methodology.json").write_text(json.dumps(methodology, indent=2))
    print(f"Gold bars: {len(df)} | {df.index.min().date()} to {df.index.max().date()}")
    print(pd.DataFrame(all_rows).to_string(index=False))


if __name__ == "__main__":
    main()
