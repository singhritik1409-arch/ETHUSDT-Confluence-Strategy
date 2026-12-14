# Gold and Bitcoin: Multi-Lookback Donchian Ensemble + Volatility Targeting

**Workflow:** [Run #1 — successful](https://github.com/singhritik1409-arch/ETHUSDT-Confluence-Strategy/actions/runs/49353024522)  
**Branch:** `multi-market-research`  
**Data:** Yahoo Finance GC=F continuous-futures proxy and BTC-USD spot proxy  
**Status:** Completed historical research; not live-trading validation.

## Execution verification

GitHub Actions completed successfully. The job's setup, dependency installation, daily data download, ensemble research, and artifact upload steps all completed with success. The run produced a 1.06 MB artifact containing downloaded proxy data, metrics, calendar-year returns, regime analysis, equity curves, methodology, and component signals.

## Headline metrics — 10 bps per side

| Asset | Strategy | CAGR | Sharpe | Volatility | Max drawdown | Time exposed | Average exposure |
|---|---|---:|---:|---:|---:|---:|---:|
| Gold | Equal-weight Donchian ensemble | 3.80% | 0.406 | 10.56% | -22.90% | 50.2% | 0.362x |
| Gold | Vol-targeted ensemble (10%) | 3.18% | 0.509 | 6.59% | -17.02% | 50.2% | 0.244x |
| Gold | SMA 200 | 7.36% | 0.546 | 15.10% | -40.12% | 69.6% | 0.696x |
| Gold | Buy and hold | 10.50% | 0.637 | 18.31% | -44.80% | 100.0% | 1.000x |
| BTC | Equal-weight Donchian ensemble | 48.71% | 1.268 | 36.52% | -44.84% | 50.6% | 0.360x |
| BTC | Vol-targeted ensemble (25%) | 26.70% | 1.475 | 17.01% | -22.16% | 50.6% | 0.181x |
| BTC | SMA 200 | 54.82% | 1.118 | 50.45% | -69.70% | 58.1% | 0.581x |
| BTC | Buy and hold | 46.10% | 0.907 | 65.84% | -83.38% | 100.0% | 1.000x |

Time exposed is the percentage of observations with a non-zero position. Average exposure is the average position fraction and is more informative for the volatility-scaled strategy.

## Chronological split results — 10 bps per side

| Asset | Strategy | Sample | CAGR | Sharpe | Max drawdown |
|---|---|---|---:|---:|---:|
| Gold | Equal-weight ensemble | Design 60% | 3.81% | 0.424 | -17.97% |
| Gold | Equal-weight ensemble | Validation 20% | 1.08% | 0.165 | -14.05% |
| Gold | Equal-weight ensemble | Final holdout 20% | 6.58% | 0.546 | -15.02% |
| Gold | Vol-targeted ensemble | Design 60% | 3.01% | 0.502 | -10.99% |
| Gold | Vol-targeted ensemble | Validation 20% | 1.86% | 0.311 | -11.78% |
| Gold | Vol-targeted ensemble | Final holdout 20% | 5.05% | 0.709 | -7.51% |
| BTC | Equal-weight ensemble | Design 60% | 78.74% | 1.568 | -44.84% |
| BTC | Equal-weight ensemble | Validation 20% | 22.74% | 0.884 | -22.95% |
| BTC | Equal-weight ensemble | Final holdout 20% | 3.77% | 0.284 | -28.54% |
| BTC | Vol-targeted ensemble | Design 60% | 41.07% | 1.916 | -13.11% |
| BTC | Vol-targeted ensemble | Validation 20% | 17.03% | 1.137 | -11.28% |
| BTC | Vol-targeted ensemble | Final holdout 20% | -0.62% | 0.013 | -22.16% |

The BTC final holdout is a material warning: the vol-targeted ensemble's full-sample Sharpe is not representative of its final 20% period. Its final holdout CAGR was -0.62%, with Sharpe 0.013. The equal-weight BTC ensemble's final holdout CAGR was only 3.77%. Do not select either as a proven BTC edge from the full-sample statistics.

## Interpretation

- **Gold:** Volatility targeting reduced the ensemble's maximum drawdown from 22.90% to 17.02% and volatility from 10.56% to 6.59%, but reduced CAGR to 3.18%. SMA 200 and buy-and-hold had higher CAGR and Sharpe in the full sample, with larger drawdowns.
- **BTC:** Volatility targeting reduced full-sample drawdown from 44.84% to 22.16% and raised full-sample Sharpe from 1.268 to 1.475, but lowered CAGR from 48.71% to 26.70%. Its final holdout performance was essentially flat to negative, which undermines confidence in the full-sample result.
- **No strategy is approved for live deployment.** The final holdout should remain untouched; any next iteration must be evaluated on a new forward period.

## Methodology and limitations

- Equal-weight average of binary long-only Donchian 20/10, 55/20 and 100/20 states.
- Trailing 30-day close-to-close realized volatility; targets of 10% Gold and 25% BTC; exposure capped at 1.0x, with no leverage.
- Signal at completed close; position applied from next open; open-to-next-open returns.
- Cost sensitivity tested at 0, 2.5, 5, 10 and 20 bps per side; tables above use 10 bps.
- Gold is a Yahoo GC=F continuous-futures proxy, not contract-level COMEX data with reconstructed rolls.
- BTC is Yahoo BTC-USD spot, not BTCUSDT perpetual futures. Funding, basis, exchange fees, liquidation and exchange-specific execution are excluded.
- Flat turnover costs are assumptions, not measured fills. Results are sensitive to sample period and proxy choice.

## Reproducibility

The workflow artifact contains the raw downloaded data and full CSV outputs. [Download the workflow artifact](https://github.com/singhritik1409-arch/ETHUSDT-Confluence-Strategy/actions/runs/49353024522).
