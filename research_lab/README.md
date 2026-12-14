# Multi-Market Quantitative Research Lab

This branch starts a separate research track for three markets:

1. **Crypto derivatives:** BTC/ETH perpetuals and futures.
2. **Indian markets:** NIFTY/BANK NIFTY futures first; options only after reliable option-chain and contract data are available.
3. **International futures:** CME index, energy, metals, and agricultural contracts using exchange-specific tick values, multipliers, sessions, and roll calendars.

This is a research and benchmarking framework, not a live trading bot. It deliberately does not claim to contain the "most profitable" strategy from GitHub: public repositories rarely provide independently verified, comparable, survivorship-bias-free returns.

## Open-source systems reviewed

| Project | Focus | License verified from repository LICENSE | Intended use here |
|---|---|---|---|
| [Freqtrade](https://github.com/freqtrade/freqtrade) | Crypto bot, backtests, hyperopt, dry-run | GPL-3.0 | Benchmark crypto workflow; do not copy code into this repo without GPL review |
| [Jesse](https://github.com/jesse-ai/jesse) | Crypto research/backtesting | MIT | Study multi-timeframe research workflow; attribution required if code is reused |
| [NautilusTrader](https://github.com/nautechsystems/nautilus_trader) | Event-driven multi-asset backtesting and execution | LGPL-3.0 | Future high-fidelity execution/backtest engine |
| [LEAN](https://github.com/QuantConnect/Lean) | Multi-asset algorithmic trading engine | Apache-2.0 | Reference for brokerage/asset abstractions and event-driven design |
| [Qlib](https://github.com/microsoft/qlib) | ML quantitative research | MIT | Later cross-sectional/ML research, not an out-of-box futures strategy |
| [Hummingbot](https://github.com/hummingbot/hummingbot) | Market making and exchange connectors | Apache-2.0 | Crypto execution/market-making reference |
| [FinRL-Trading](https://github.com/AI4Finance-Foundation/FinRL-Trading) | Reinforcement-learning trading research | Apache-2.0 | Research reference only; RL requires strict leakage and overfit controls |

The code in this folder is an original baseline implementation. It does not copy strategy source files from these projects. Check each upstream repository's current license and notices before reusing any code.

## Baseline strategies

- **Donchian trend breakout:** long/short breakout signal with a lagged position.
- **Rolling z-score mean reversion:** contrarian signal with an explicit neutral zone.

These are deliberately simple baselines. They are not advertised as profitable and should be compared with buy-and-hold, cash, and simple momentum benchmarks.

## Input data

CSV columns: `timestamp,open,high,low,close,volume`.

Use UTC timestamps for crypto. For NSE and CME, preserve the exchange timezone and session calendar in the dataset metadata; convert carefully rather than assuming all markets share the same trading day.

Contract-specific metadata must be supplied separately:
- tick size and tick value;
- contract multiplier / lot size;
- quote and settlement currency;
- trading hours and holidays;
- expiry and roll schedule;
- commissions, spread, slippage, and (for perpetuals) funding.

The included bar-return engine is a research baseline. It is not a substitute for an exchange-specific futures/options simulator. Options require timestamped option-chain quotes, strike/expiry selection, bid/ask spreads, Greeks, expiry settlement and exercise rules.

## Run

From the repository root:

```bash
python -m pip install -r requirements.txt
python -m research_lab.backtest --csv path/to/ohlcv.csv --strategy donchian --cost-bps 2 --slippage-bps 1
python -m research_lab.backtest --csv path/to/ohlcv.csv --strategy mean_reversion --cost-bps 2 --slippage-bps 1
```

Use `--bars-per-year` appropriate to the timeframe and exchange calendar. Example: 252 for daily equity bars; intraday/futures bars need a carefully computed annual bar count.

## Validation gate before any paper/live use

1. Verify data continuity, timestamps, duplicate bars, corporate actions, contract rolls, and survivorship.
2. Keep a final untouched out-of-sample period.
3. Use walk-forward testing and nested parameter selection; do not optimize on the final test set.
4. Include fees, bid/ask spread, slippage, funding, exchange fees, and futures roll effects.
5. Test parameter stability, multiple instruments, multiple regimes, and trade-level attribution.
6. Report CAGR, volatility, Sharpe/Sortino, max drawdown, Calmar, profit factor, turnover, exposure, trade count, and benchmark-relative results.
7. Stress costs and execution assumptions; compare with simple baselines.
8. Paper trade and reconcile simulated fills before considering live execution.

**No live orders, exchange API keys, or broker connections are included.**
