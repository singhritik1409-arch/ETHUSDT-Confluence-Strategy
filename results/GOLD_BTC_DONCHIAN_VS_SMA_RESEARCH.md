# Gold and Bitcoin: Donchian vs 200-Day Moving Average — Research Report

**Research date:** 14 December 2026  
**GitHub Actions run:** [Gold and Bitcoin trend-rule comparison](https://github.com/singhritik1409-arch/ETHUSDT-Confluence-Strategy/actions/runs/49351726445)  
**Data:** Yahoo Finance daily GC=F continuous-futures proxy and BTC-USD spot proxy  
**Status:** Preliminary historical research; not live-trading validation.

## Executive findings

1. **Gold:** The 200-day moving-average filter outperformed both tested Donchian rules on CAGR and Sharpe in this sample. Donchian 55/20 and 100/20 had materially lower drawdowns and lower exposure than buy-and-hold, but lagged the 200-day SMA and passive gold on CAGR.
2. **Bitcoin:** The 200-day SMA produced the highest CAGR in this test, but the 100/20 Donchian rule had a much smaller maximum drawdown and nearly the same Sharpe. Donchian 55/20 had the highest Sharpe among the tested Bitcoin rules, with high drawdown risk remaining.
3. **Risk-adjusted view:** Trend filters materially reduced BTC's historical drawdown versus buy-and-hold, but none eliminated severe crypto losses.
4. **No single winner is established:** The test uses one proxy series per asset, one fixed signal convention and no independent final holdout chosen after strategy design. Results need independent replication.

## 1. Research design

### Rules

- **Donchian 55/20:** Enter long after a close above the prior 55-session high; exit after a close below the prior 20-session low.
- **Donchian 100/20:** Enter long after a close above the prior 100-session high; exit below the prior 20-session low.
- **SMA 200:** Hold long when close is above its 200-session simple moving average; otherwise remain in cash.
- **Buy-and-hold:** Continuous long exposure.

All rules are long-only. Signals are computed from the completed daily close, executed at the next session open, and marked open-to-next-open. This avoids using the same close for both signal and fill.

### Cost assumptions

Costs are charged on position turnover at 0, 2.5, 5 and 10 basis points per side. The headline comparison below uses 5 bps per side. These are sensitivity assumptions, not verified broker fees or measured spreads.

### Data windows

- Gold GC=F proxy: 6,598 bars, 30 August 2000 to 14 December 2026; annualization 252 bars.
- Bitcoin BTC-USD spot proxy: 4,472 bars, 17 September 2014 to 14 December 2026; annualization 365 bars.

## 2. Gold results

At 5 bps per side:

| Rule | CAGR | Sharpe | Volatility | Max drawdown | Exposure |
|---|---:|---:|---:|---:|---:|
| Donchian 55/20 | 3.98% | 0.394 | 11.64% | -23.21% | 37.3% |
| Donchian 100/20 | 4.97% | 0.507 | 10.69% | -26.10% | 30.1% |
| 200-day SMA | 7.77% | 0.571 | 15.10% | -38.51% | 69.6% |
| Buy-and-hold | 10.50% | 0.637 | 18.31% | -44.80% | 100.0% |

### Interpretation

- The 200-day SMA was the strongest of the tested timing rules by CAGR and Sharpe.
- Donchian 100/20 was more defensive: approximately 30% exposure and 26.1% maximum drawdown, but only 4.97% CAGR.
- Donchian 55/20 was slightly more defensive on exposure and drawdown, but had the weakest CAGR of the three filters.
- Buy-and-hold still had the highest CAGR and Sharpe, at the cost of the largest drawdown.

This makes the 200-day SMA a useful benchmark for the Donchian rules. It does not prove that the SMA will continue to outperform.

## 3. Bitcoin results

At 5 bps per side:

| Rule | CAGR | Sharpe | Volatility | Max drawdown | Exposure |
|---|---:|---:|---:|---:|---:|
| Donchian 55/20 | 47.07% | 1.167 | 39.80% | -56.71% | 36.9% |
| Donchian 100/20 | 41.87% | 1.118 | 37.51% | -42.32% | 29.4% |
| 200-day SMA | 55.30% | 1.124 | 50.44% | -69.59% | 58.1% |
| Buy-and-hold | 46.10% | 0.907 | 65.84% | -83.38% | 100.0% |

### Interpretation

- The 200-day SMA delivered the highest CAGR, but its maximum drawdown remained severe at approximately 69.6%.
- Donchian 55/20 had the highest Sharpe of these four rules, but suffered a 56.7% drawdown.
- Donchian 100/20 had a lower Sharpe than 55/20, but the lowest drawdown among the tested strategies at 42.3%.
- Buy-and-hold had a similar CAGR to Donchian 55/20 but a much worse drawdown and Sharpe.

For Bitcoin, the choice depends on whether the priority is historical growth, risk-adjusted return or drawdown containment. A 42% drawdown is still large and can be difficult to tolerate.

## 4. Transaction-cost sensitivity

The workflow also tested 0, 2.5, 5 and 10 bps per side.

At 10 bps per side:
- Gold Donchian 100/20 CAGR was 4.78%, compared with 4.97% at 2.5 bps.
- Gold 200-day SMA CAGR was 7.36%, compared with 7.98% at 2.5 bps.
- BTC Donchian 55/20 CAGR was 46.61%, compared with 47.30% at 2.5 bps.
- BTC 200-day SMA CAGR was 54.82%, compared with 55.54% at 2.5 bps.

These simplified costs are small relative to the historical price moves. Actual futures and perpetual execution costs can be materially different, particularly in volatile or illiquid periods.

## 5. External research review

The following papers provide context; they are not proof that the exact rules tested here will work prospectively.

### Bitcoin trend following

- **Zarattini, Pagani and Barbon, “Catching Crypto Trends: A Tactical Approach for Bitcoin and Altcoins” (2025).** Proposes an ensemble of Donchian models with different lookbacks and volatility-based sizing. The authors report net-of-fees results and a survivorship-bias-free crypto universe. This supports testing ensembles rather than selecting a single lookback after observing results. [SSRN research paper](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5209907) | [PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)
- **Deprez and Frömmel, “Are simple technical trading rules profitable in bitcoin markets?” (International Review of Economics & Finance, June 2024).** Tests 75,360 rules, transaction costs and data-mining controls. Its broad design is a reminder that rule selection must account for multiple testing and out-of-sample performance. [Journal article](https://www.sciencedirect.com/science/article/pii/S1059056024003010)
- **Grobys et al., “Cryptocurrency momentum has (not) its moments” (2025).** Finds severe tail risk in crypto momentum and reports that volatility management can mitigate momentum crashes. [Open-access article](https://link.springer.com/article/10.1007/s11408-025-00474-9)
- **Han, Kang and Ryu, “Time-Series and Cross-Sectional Momentum in the Cryptocurrency Market: A Comprehensive Analysis under Realistic Assumptions.”** Reports stronger evidence for time-series momentum than cross-sectional momentum when transaction costs and daily price fluctuations are considered. [Research PDF](https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/918729/Time_Series_and_Cross_Sectional_Momentum_in_the_Cryptocurrency_Market_with_IA.pdf)

### Gold and commodity futures trend rules

- **Szakmary, Shen and Sharma (2010), “Trend-following trading strategies in commodity futures: A re-examination.”** Finds positive net excess returns for channel and moving-average rules across many commodity markets in its long historical sample. [Journal article](https://www.sciencedirect.com/science/article/pii/S037842660900199X)
- **Han and Kong (2021), “A trend factor in commodity futures markets.”** Studies short-, intermediate- and long-run moving-average information in commodity futures and reports economically meaningful trend-factor results. [Journal article](https://onlinelibrary.wiley.com/doi/10.1002/fut.22291)
- **Han, Hu and Yang (2016), “Are there exploitable trends in commodity futures prices?”** Reports evidence for moving-average timing in commodity-futures portfolios, while noting that individual-market results can be inconsistent. [Journal article](https://www.sciencedirect.com/science/article/abs/pii/S0378426616300450)

## 6. What this research does not establish

- GC=F is a Yahoo continuous-futures proxy. This study does not reconstruct individual COMEX contracts, roll dates, roll fills or settlement-price history.
- BTC-USD is a spot-price proxy, not BTCUSDT perpetual futures. It excludes funding, basis, liquidation mechanics, leverage and exchange-specific fees.
- There is no order-book simulation, intraday stop-fill model, bid/ask spread reconstruction, market impact or exchange outage modelling.
- The cost assumptions are simple turnover charges, not a full implementation shortfall model.
- Strategy parameters were fixed for this comparison, but this single historical comparison is not a fully independent final holdout after all research decisions.
- CAGR and Sharpe are highly sensitive to the start/end dates and the extreme long-run appreciation of BTC.

## 7. Research conclusions and next tests

### Gold
Use the 200-day SMA as a serious benchmark in the next stage. Keep Donchian 100/20 as a lower-exposure alternative to test, not as a proven superior system. Donchian 55/20 was less compelling in this full-sample comparison.

### Bitcoin
Carry forward Donchian 55/20, Donchian 100/20 and SMA 200 as three distinct risk/return profiles. Next test:
1. A multi-lookback Donchian ensemble (for example 20/10, 55/20 and 100/20).
2. Volatility targeting and maximum-risk caps.
3. A separate untouched test period and rolling walk-forward evaluation.
4. BTCUSDT perpetual data with funding, fees, spread and liquidation-aware position sizing.
5. Bull, bear, sideways and high-volatility regime breakdowns.
6. Sensitivity to one-day execution delay and worse-than-assumed slippage.

### Gold
Next test:
1. Contract-level GC and MGC data with transparent roll rules.
2. 200-day SMA against 55/20 and 100/20 using the same contract and execution model.
3. Volatility targeting and risk caps.
4. Separate regime analysis and an untouched final test period.

**Bottom line:** This comparison suggests that the 200-day SMA deserves further attention in gold, while BTC shows a meaningful trade-off between the growth of SMA 200 and the lower drawdown of Donchian 100/20. Neither market has a validated live strategy yet.

## Reproducibility

The workflow artifact includes raw downloaded proxy data, summary metrics at all cost levels, annual returns, equity curves and methodology:

[Download Gold and Bitcoin comparison artifact](https://github.com/singhritik1409-arch/ETHUSDT-Confluence-Strategy/actions/runs/49351726445)
