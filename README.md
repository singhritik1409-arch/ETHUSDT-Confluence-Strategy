# ETHUSDT 3-Minute Confluence Strategy

Experimental Python backtest for ETHUSDT USDT-margined perpetual futures on 3-minute candles. It combines five directional votes—Fixed Range Volume Profile (FRVP), order blocks, clustered support/resistance, RSI(2), and a 200-bar trend moving average—with volume and efficiency-ratio gates.

> **Experimental research only.** The supplied historical trade log and equity chart show weak/negative results. This project does not claim a profitable edge and is not suitable for live trading without independent validation.

## Components

1. FRVP: rolling volume distribution, POC, VAH, and VAL.
2. Order blocks: last opposing candle before a defined displacement, published after the confirmation window.
3. Support/resistance: clustered swing pivots with minimum touch requirements.
4. RSI(2): short-term overbought/oversold vote.
5. Trend: 200-bar simple moving average regime vote.
6. Gates: volume-spike and Kaufman efficiency-ratio filters.
7. Risk controls: ATR stop, reward/risk and transaction-cost hurdles, breakeven logic, time stop, and drawdown throttle.

## Files

- `strategy.py` — signal construction, backtest engine, metrics, and chart generation.
- `fetch_eth3m.py` — downloads public ETHUSDT 3-minute futures klines from Binance; no API key required.
- `results/trades_eth_3m.csv` — supplied historical trade log (21 trades).
- Running `strategy.py` generates `eth_3m_confluence.png` in the project root.

Raw candle data is not included; the downloader creates `data/ETHUSDT_3m.csv` locally.

## Setup

Python 3.10+ recommended.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

```bash
python fetch_eth3m.py
python strategy.py
```

The downloader requests up to 730 days of 3-minute candles from Binance Futures public market data. The backtest prints results for every configured confluence threshold and writes `trades_eth_3m.csv` and `eth_3m_confluence.png` in the project root. The supplied historical trade log is also included under `results/`.

## Supplied trade-log snapshot

The included CSV contains 21 closed trades: 7 winners (33.33% win rate), net P&L of -$725.15, and profit factor approximately 0.49. These figures describe the supplied trade log only; regenerate the backtest from raw data before relying on them.

## Limitations and validation checklist

- Historical simulation does not predict future performance.
- Fees and slippage are assumptions; actual costs vary by venue, tier, order type, funding, and market conditions.
- Three-minute strategies are highly sensitive to spread, latency, fees, slippage, and data quality.
- Independently validate look-ahead bias, intrabar fills, parameter sensitivity, out-of-sample performance, and walk-forward stability.
- Regenerate the supplied trade log from raw data and current code before treating it as reproducible.

## Disclaimer

For education and quantitative research only. Not financial, investment, or trading advice. Leveraged derivatives involve substantial risk, including loss of all capital.


---

# Multi-Market Research: Gold & Bitcoin

The `multi-market-research` branch also contains a separate daily trend-following research programme comparing Donchian breakouts, SMA trend filters, multi-lookback ensembles, and volatility targeting on Gold and Bitcoin proxies.

> **Research status:** exploratory historical backtests only. These results are not a live-trading recommendation and do not establish a robust, deployable edge. The BTC final chronological holdout is particularly weak.

## Research reports

1. [Multi-market preliminary report](results/MULTI_MARKET_PRELIMINARY_REPORT.md)
2. [Gold Donchian deep dive](results/GOLD_DONCHIAN_DEEP_DIVE.md)
3. [Gold and BTC: Donchian versus SMA](results/GOLD_BTC_DONCHIAN_VS_SMA_RESEARCH.md)
4. [Gold and BTC: Donchian ensemble and volatility targeting](results/GOLD_BTC_ENSEMBLE_VOLTARGET_REPORT.md)

## Reproducible research code

- `research_lab/gold_btc_ensemble_voltarget.py` — multi-lookback Donchian ensemble, volatility targeting, chronological design/validation/holdout analysis, and regime diagnostics.
- `.github/workflows/gold-btc-ensemble-voltarget.yml` — GitHub Actions workflow to run the research and retain its outputs as an artifact.

## Latest experiment snapshot

Data proxies:
- Gold: Yahoo Finance `GC=F` continuous-futures proxy, 2000-08-30 to 2026-12-14 (6,598 daily bars).
- Bitcoin: Yahoo Finance `BTC-USD` spot proxy, 2014-09-17 to 2026-12-14 (4,472 daily bars).

Method:
- Equal-weight long-only Donchian state ensemble: 20/10, 55/20, and 100/20.
- Volatility target based on trailing 30-day realized volatility: 10% for Gold and 25% for BTC; maximum exposure 1.0x.
- Signals formed at completed close and applied from the next open; returns measured open-to-next-open.
- Flat transaction-cost sensitivity from 0 to 20 bps per side.
- Chronological 60% design / 20% validation / final 20% holdout.

Full-sample results at 10 bps per side:

| Asset / strategy | CAGR | Sharpe | Volatility | Max drawdown |
|---|---:|---:|---:|---:|
| Gold — equal-weight ensemble | 3.80% | 0.406 | 10.56% | -22.90% |
| Gold — volatility-targeted ensemble | 3.18% | 0.509 | 6.59% | -17.02% |
| Gold — SMA 200 | 7.36% | 0.546 | 15.10% | -40.12% |
| Gold — buy and hold | 10.50% | 0.637 | 18.31% | -44.80% |
| BTC — equal-weight ensemble | 48.71% | 1.268 | 36.52% | -44.84% |
| BTC — volatility-targeted ensemble | 26.70% | 1.475 | 17.01% | -22.16% |
| BTC — SMA 200 | 54.82% | 1.118 | 50.45% | -69.70% |
| BTC — buy and hold | 46.10% | 0.907 | 65.84% | -83.38% |

The most important robustness warning is the final 20% BTC holdout: the equal-weight ensemble returned a 3.77% CAGR and the volatility-targeted ensemble -0.62% CAGR (10 bps per side). The strong full-sample BTC statistics therefore should not be treated as evidence of a stable forward edge.

## Important limitations

- `BTC-USD` is a Yahoo spot proxy, not BTCUSDT perpetual futures. The tests do not model perpetual funding, basis, liquidation, or exchange-specific execution.
- `GC=F` is a Yahoo continuous-futures proxy, not a contract-level COMEX roll and fill reconstruction.
- Transaction costs are simplified flat assumptions; spread, market impact, taxes, margin, and venue-specific fees are not fully modelled.
- Regime-conditioned metrics are descriptive diagnostics; interpret them cautiously, especially where regime observations are non-contiguous.
- No strategy in these reports is validated for live trading. Further independent replication, realistic execution modelling, and genuinely untouched forward testing are required.

## Latest workflow

[Gold/BTC ensemble and volatility-targeting GitHub Actions run](https://github.com/singhritik1409-arch/ETHUSDT-Confluence-Strategy/actions/runs/49353024522)

The run completed successfully. Its artifact contains the downloaded proxy datasets, methodology, metrics, regime metrics, calendar-year returns, component signals, equity curves, and an experiment report. Use the Actions run page to download the artifact ZIP.

