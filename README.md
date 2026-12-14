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
