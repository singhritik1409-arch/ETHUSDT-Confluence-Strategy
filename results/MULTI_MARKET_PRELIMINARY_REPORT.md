# Preliminary Multi-Market Holdout Report

**Run date:** 14 December 2026  
**Workflow:** GitHub Actions — Multi-market historical research  
**Run:** [GitHub Actions run #3](https://github.com/singhritik1409-arch/ETHUSDT-Confluence-Strategy/actions/runs/49348273103)

## Method

- Daily OHLCV bars from public data sources.
- Chronological split: first 70% for development/warm-up; final 30% scored as holdout.
- Fixed, predeclared strategies: Donchian breakout (55-bar entry / 20-bar exit) and rolling z-score mean reversion (30-bar window, 2.0 entry / 0.5 exit).
- Cost scenarios: 4 bps and 7 bps per unit of position turnover, including 2 bps slippage.
- Signals from completed daily bars are applied from the next bar.
- Crypto annualization: 365 daily bars; exchange-session markets: 252 daily bars.
- No parameter optimization was performed.

## Holdout snapshot

All returns below are cumulative holdout returns, not annualized returns. Max drawdown is calculated on the holdout equity curve. Sharpe is annualized using the daily-bar convention above.

| Dataset / instrument proxy | Strategy | Cost scenario | Holdout return | Max drawdown | Annualized Sharpe |
|---|---|---:|---:|---:|---:|
| ETH-USD spot proxy | Donchian breakout | 4 bps | +125.11% | -45.80% | 0.819 |
| Gold continuous futures proxy | Donchian breakout | 4 bps | +36.40% | -22.65% | 0.674 |
| S&P 500 E-mini continuous proxy | Mean reversion | 4 bps | +13.80% | -10.34% | 0.450 |
| NIFTY 50 cash index | Mean reversion | 4 bps | +10.64% | -12.00% | 0.443 |
| EUR futures continuous proxy | Donchian breakout | 4 bps | +2.94% | -11.81% | 0.222 |
| Crude oil continuous futures proxy | Donchian breakout | 4 bps | -3.20% | -36.03% | 0.148 |
| NASDAQ-100 E-mini continuous proxy | Mean reversion | 4 bps | -5.46% | -20.11% | -0.042 |
| Bitcoin spot proxy | Donchian breakout | 4 bps | -6.77% | -52.96% | 0.133 |
| BANK NIFTY cash index | Mean reversion | 4 bps | -1.06% | -18.76% | 0.028 |

The 7 bps scenario was also evaluated and is present in the downloadable workflow artifact. Higher assumed costs generally reduced performance.

## Data coverage and important limitations

- **Crypto:** Binance USD-M Futures returned HTTP 451 in the hosted runner. Yahoo Finance BTC-USD and ETH-USD spot histories were used as explicitly labelled fallbacks. These are not perpetual futures and do not include funding, liquidation, leverage, or futures basis.
- **India:** Yahoo Finance `^NSEI` and `^NSEBANK` cash-index histories were used. These are not NSE futures. They do not model expiry, lot size, contract rolls, brokerage, exchange fees, STT, GST, stamp duty, or slippage from actual futures order books.
- **CME:** Yahoo Finance continuous futures symbols were used as proxies. They do not reconstruct individual listed contracts, exchange-specific roll rules, tick values, margin, commissions, or session-level fills. Crude oil data was trimmed through the last non-positive OHLC observation because simple percentage returns are not valid across zero/negative prices.
- **Execution model:** This is a close-to-close, daily-bar baseline with simplified turnover costs. It is not an order-book or intraday fill simulator.
- **Holdout period:** The final 30% of each dataset, approximately April 2024–December 2026 for most symbols. Data histories differ by instrument.
- **Risk:** Several positive-return combinations still experienced large drawdowns. A positive holdout return is not proof of a durable edge.

## Interpretation

The highest observed cumulative return in this preliminary run was the ETH spot-proxy Donchian baseline, but it also experienced a 45.8% maximum drawdown. The gold Donchian baseline returned 36.4% with a 22.7% drawdown. These results are candidates for further investigation only—not recommendations, not a profitability ranking, and not evidence that either strategy will work on actual futures contracts.

## Required next validation

1. Obtain licensed, contract-level NSE and CME futures data with actual expiry/roll schedules and instrument specifications.
2. Obtain exchange-accurate crypto perpetual data, including funding and realistic fees.
3. Re-run with tick/contract-aware position sizing, realistic spreads and slippage, and contract-specific transaction costs.
4. Add walk-forward windows and an untouched final test period after all design choices are frozen.
5. Add benchmark comparisons and stress tests across volatility regimes.
6. Paper trade only after the above checks; no live orders are enabled by this repository.

## Reproducibility

The full daily datasets, manifest, per-strategy holdout equity files, and summary CSV are attached to the workflow artifact:

[Download multi-market historical research artifact](https://github.com/singhritik1409-arch/ETHUSDT-Confluence-Strategy/actions/runs/49348273103)

