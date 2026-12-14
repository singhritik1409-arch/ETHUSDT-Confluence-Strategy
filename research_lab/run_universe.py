"""Run fixed-parameter, chronological train/holdout research across datasets.

Parameters are predeclared and not optimized. First 70% is the development
period; final 30% is an untouched holdout. No claim of profitability is made.
"""
from __future__ import annotations

from pathlib import Path
import json
import pandas as pd

from .backtest import load_ohlcv, run_backtest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "research"
OUT = ROOT / "results" / "multi_market"
OUT.mkdir(parents=True, exist_ok=True)


def main() -> None:
    rows = []
    for path in sorted(DATA.glob("*.csv")):
        if path.name == "manifest.csv":
            continue
        try:
            df = load_ohlcv(path)
            if len(df) < 300:
                raise ValueError(f"Only {len(df)} bars; require at least 300")
            split = int(len(df) * 0.70)
            # Warm up indicators on pre-holdout history, but score only holdout.
            holdout = df.iloc[split - 250:].copy()
            bars_per_year = 365 if path.stem.startswith("crypto_") else 252
            for strategy in ("donchian", "mean_reversion"):
                for cost in (2.0, 5.0):
                    result, metrics = run_backtest(
                        holdout, strategy=strategy, cost_bps=cost,
                        slippage_bps=2.0, bars_per_year=bars_per_year)
                    scored = result.iloc[250:].copy()
                    if scored.empty:
                        raise ValueError("Insufficient holdout bars after indicator warmup")
                    # Recalculate compounded holdout returns and drawdown on scored bars.
                    equity = (1.0 + scored["net_return"]).cumprod()
                    dd = equity / equity.cummax() - 1.0
                    row = {
                        "dataset": path.stem,
                        "bars_total": len(df),
                        "development_bars": split,
                        "holdout_bars": len(df) - split,
                        "holdout_start": str(df.index[split]),
                        "holdout_end": str(df.index[-1]),
                        "strategy": strategy,
                        "cost_bps_per_turnover": cost + 2.0,
                        "holdout_return_pct": round(float(equity.iloc[-1] - 1) * 100, 3),
                        "holdout_max_drawdown_pct": round(float(dd.min()) * 100, 3),
                        "holdout_exposure_pct": round(float((scored["position_next_bar"] != 0).mean()) * 100, 2),
                        "holdout_sharpe_annualized": (
                            round(float(scored["net_return"].mean() / scored["net_return"].std(ddof=1) * (bars_per_year ** 0.5)), 3)
                            if scored["net_return"].std(ddof=1) > 0 else None),
                        "source_proxy": ("NSE cash index, not futures" if path.stem.startswith("india_")
                                         else "Yahoo continuous futures proxy" if path.stem.startswith("cme_")
                                         else "Yahoo spot proxy, not perpetual futures" if "yahoo_spot_proxy" in path.stem
                                         else "Binance USD-M perpetual futures"),
                    }
                    rows.append(row)
                    scored.assign(equity=equity).to_csv(
                        OUT / f"{path.stem}_{strategy}_cost{int(cost)}_holdout.csv")
        except Exception as exc:
            rows.append({"dataset": path.stem, "error": str(exc)})
    summary = pd.DataFrame(rows)
    summary.to_csv(OUT / "holdout_summary.csv", index=False)
    (OUT / "methodology.json").write_text(json.dumps({
        "split": "chronological 70% development / 30% holdout",
        "strategies": ["donchian", "mean_reversion"],
        "cost_scenarios_bps": [4.0, 7.0],
        "slippage_bps": 2.0,
        "annualization": "365 daily bars for crypto; 252 daily bars for exchange-session markets",
        "warning": "Preliminary bar-close research. Not exchange-accurate futures/options simulation.",
        "parameters_optimized": False
    }, indent=2))
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
