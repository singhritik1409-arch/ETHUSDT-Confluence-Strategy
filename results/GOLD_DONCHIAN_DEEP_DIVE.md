# Gold Donchian Deep-Dive — Preliminary Research Report

**Research run:** 14 December 2026  
**Workflow:** [Gold Donchian deep-dive v2](https://github.com/singhritik1409-arch/ETHUSDT-Confluence-Strategy/actions/runs/49350283068)  
**Dataset:** Yahoo Finance `GC=F` continuous-futures proxy  
**Coverage:** 6,598 daily bars, 30 August 2000 – 14 December 2026

## Executive summary

The gold Donchian study shows a consistent distinction between a long-only trend filter and a symmetric long/short system:

- Long-only Donchian variants were positive over the full sample, but all materially lagged passive gold exposure in CAGR and Sharpe.
- The classic 20/10 and 55/20 variants reduced the full-sample maximum drawdown versus buy-and-hold, at the cost of much lower return.
- Shorting gold through the tested symmetric channel rules generally reduced results. Only the slower 100/20 variant was positive long/short in the full sample.
- Fixed 20/10 and 55/20 rules had mixed results in chronological forward test blocks. Their stronger recent block should not be treated as proof of a durable edge.
- Volatility targeting reduced drawdowns and improved some risk-adjusted metrics, but did not close the return gap with buy-and-hold.

**Conclusion:** Donchian channels may be useful as a gold trend-exposure/risk-control overlay in this proxy test. This evidence does not establish a superior standalone gold strategy or justify live deployment.

## Methodology

### Data and execution assumptions

- Public daily OHLCV history downloaded from Yahoo Finance ticker `GC=F`.
- The strategy signal is computed from completed daily closes.
- A signal at close t is executed at the next session's open.
- P&L is measured open-to-next-open, avoiding same-close look-ahead.
- Costs are tested at 0, 1, 2.5 and 5 basis points per side, charged on changes in exposure.
- No parameter optimization was used for the 20/10 and 55/20 walk-forward block tests.
- Long-only and long/short versions were evaluated.

### Variants tested

| Label | Entry channel | Exit channel |
|---|---:|---:|
| 20/10 | 20 sessions | 10 sessions |
| 20/20 | 20 | 20 |
| 55/20 | 55 | 20 |
| 55/10 | 55 | 10 |
| 50/20 | 50 | 20 |
| 100/20 | 100 | 20 |

Additional tests included calendar-year returns, trade-level records, volatility targeting at 10% annualized with maximum position caps of 0.5x and 1.0x, and chronological 3-year test blocks for fixed 20/10 and 55/20.

## Full-sample results — long-only, 2.5 bps per side

| Strategy | Cumulative return | CAGR | Annualized vol | Sharpe | Max drawdown | Exposure |
|---|---:|---:|---:|---:|---:|---:|
| Donchian 20/10 | +148.09% | 3.53% | 11.80% | 0.353 | -23.76% | 41.25% |
| Donchian 20/20 | +276.39% | 5.19% | 13.58% | 0.441 | -29.75% | 54.27% |
| Donchian 55/20 | +187.64% | 4.12% | 11.65% | 0.405 | -22.75% | 37.25% |
| Donchian 55/10 | +98.70% | 2.66% | 10.18% | 0.309 | -18.46% | 28.13% |
| Donchian 50/20 | +190.22% | 4.15% | 11.75% | 0.405 | -23.64% | 38.39% |
| Donchian 100/20 | +264.77% | 5.07% | 10.69% | 0.516 | -25.72% | 30.15% |
| Passive buy-and-hold | +1,271.41% | 10.52% | 18.31% | 0.638 | -44.80% | 100.00% |

Buy-and-hold is shown without an entry/exit cost deduction. All strategy rows use the stated 2.5 bps per-side assumption. This makes the comparison slightly conservative for the strategy, but it does not change the large CAGR gap.

### Interpretation

- 100/20 had the strongest Sharpe among the tested Donchian variants (0.516), but still below passive exposure (0.638).
- 55/20 had a 22.75% maximum drawdown compared with 44.80% for passive exposure, but CAGR was 4.12% versus 10.52%.
- 20/10 was materially weaker than 20/20 and 100/20 in this sample.
- The lower drawdowns partly reflect being out of the market for long periods, not necessarily better timing skill.

## Long/short results

At 2.5 bps per side:

| Strategy | Cumulative return | CAGR | Sharpe | Max drawdown |
|---|---:|---:|---:|---:|
| 20/10 long/short | -53.49% | -2.88% | -0.107 | -67.76% |
| 20/20 long/short | -11.64% | -0.47% | 0.060 | -48.22% |
| 55/20 long/short | -24.02% | -1.04% | 0.004 | -49.25% |
| 55/10 long/short | -38.35% | -1.83% | -0.077 | -52.49% |
| 50/20 long/short | -22.82% | -0.98% | 0.010 | -50.41% |
| 100/20 long/short | +135.11% | +3.32% | 0.317 | -32.84% |

The tested symmetric short side was a drag for five of the six channel settings. This argues against assuming that a gold long-only breakout should automatically be converted into a symmetric long/short strategy.

## Walk-forward blocks

The fixed rules were evaluated in contiguous forward test blocks, beginning after the first half of the history. No parameter was refit inside these blocks.

| Test block | 20/10 return | 20/10 Sharpe | 55/20 return | 55/20 Sharpe |
|---|---:|---:|---:|---:|
| 31 Oct 2013 – 1 Nov 2016 | -1.27% | -0.003 | +0.21% | 0.053 |
| 2 Nov 2016 – 6 Nov 2019 | +8.03% | 0.362 | +4.08% | 0.220 |
| 7 Nov 2019 – 7 Nov 2022 | -13.48% | -0.366 | +0.51% | 0.070 |
| 8 Nov 2022 – 7 Nov 2025 | +21.54% | 0.584 | +53.68% | 1.100 |
| 10 Nov 2025 – 14 Dec 2026 | +10.38% | 0.556 | +4.56% | 0.307 |

The 2019–2022 period was difficult for 20/10, while 55/20 was close to flat. Both performed better in the 2022–2025 block. The final block is shorter than three years and should not be compared as if it were a full three-year sample.

## Volatility-targeting sensitivity

At 2.5 bps per side and a 10% annualized volatility target:

| Strategy | Maximum position | CAGR | Realized vol | Sharpe | Max drawdown |
|---|---:|---:|---:|---:|---:|
| 20/10 | 0.5x | 1.87% | 5.40% | 0.370 | -12.36% |
| 20/10 | 1.0x | 3.13% | 7.50% | 0.448 | -18.90% |
| 55/20 | 0.5x | 2.29% | 5.37% | 0.449 | -11.54% |
| 55/20 | 1.0x | 3.69% | 7.39% | 0.528 | -16.56% |

Volatility scaling improved drawdown control in this simplified model. It also reduced CAGR, and the achieved volatility remained below the nominal target because the position was frequently flat or capped.

## Trade distribution

At 2.5 bps per side, the trade log reports:

| Strategy | Closed trades | Winning trades | Median trade | Worst trade | Best trade |
|---|---:|---:|---:|---:|---:|
| 20/10 long | 151 | 41.1% | -0.69% | -6.16% | +15.75% |
| 55/20 long | 68 | 52.9% | +0.73% | -8.63% | +30.60% |
| 100/20 long | 48 | 62.5% | +2.40% | -7.17% | +30.60% |

The 55/20 and 100/20 variants made fewer trades than 20/10 and had higher observed win rates in this proxy. The results remain dependent on the continuous contract series and the simplified trade accounting.

## Contract and data limitations

The Yahoo `GC=F` history is a continuous-futures proxy, not a reconstructed sequence of individually listed COMEX contracts. Roll adjustments and the exact executable price at each roll are not independently verified. The backtest does not include actual bid/ask spreads, intraday stop fills, brokerage commissions, exchange fees, margin financing, taxes, or slippage measured from order-book data.

For context, CME specifies the standard Gold (GC) contract as 100 troy ounces, quoted in U.S. dollars per troy ounce, with a minimum price fluctuation of $0.10 per ounce, equal to $10 per contract tick. Micro Gold (MGC) is 10 troy ounces with a $1 tick value. Contract size and tick value matter for translating a percentage-return signal into real contract P&L and risk. See [CME Gold contract specifications](https://www.cmegroup.com/markets/metals/precious/gold/specs) and [CME Metals Product Guide](https://www.cmegroup.com/markets/metals/metals-product-guide).

Academic work has examined channel and moving-average trend rules across commodity futures and highlights the importance of roll construction and robustness checks. See the study [Trend-following trading strategies in commodity futures: A re-examination](https://www.sciencedirect.com/science/article/pii/S037842660900199X).

## Research decision

Do not treat any tested variant as ready for live trading. The current evidence is most consistent with a **long-only trend filter that trades less frequently and experiences lower drawdowns than passive exposure, while giving up substantial long-run return**.

The next research stage should:
1. Obtain individual GC contract data with volume/open-interest-based roll selection and verified roll fills.
2. Rebuild P&L in dollars per contract using the 100 oz GC and 10 oz MGC multipliers and $10/$1 tick values.
3. Model bid/ask, commissions, exchange fees, margin, gap risk and realistic stop execution.
4. Compare 55/20 and 100/20 against passive gold and a 200-day moving-average filter on a new, untouched test period.
5. Test robustness across GC and MGC, and separately validate the strategy on a different gold venue before considering paper trading.

## Reproducibility files

The workflow artifact contains:
- Original daily proxy data.
- `variant_cost_sensitivity.csv`
- `walk_forward_blocks.csv`
- `volatility_sizing.csv`
- `calendar_year_returns.csv`
- `trade_log.csv`
- `methodology.json`

[Download the Gold Donchian research artifact](https://github.com/singhritik1409-arch/ETHUSDT-Confluence-Strategy/actions/runs/49350283068)

**Research status:** Preliminary. Hypothetical backtest results are not forecasts or investment recommendations.
