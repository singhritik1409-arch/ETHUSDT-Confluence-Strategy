# Upstream Open-Source Review

Review date: 14 December 2026.

This is a shortlist of research platforms, not a ranking of profitable strategies.

| Repository | Role in research plan | License observed in upstream LICENSE | Caution |
|---|---|---|---|
| https://github.com/freqtrade/freqtrade | Crypto backtesting, hyperparameter optimization, dry-run | GPL-3.0 | Copyleft obligations; do not copy code casually |
| https://github.com/jesse-ai/jesse | Crypto multi-timeframe backtesting | MIT | Preserve copyright/license notice when reusing code |
| https://github.com/nautechsystems/nautilus_trader | Event-driven multi-asset simulation | LGPL-3.0 | Review LGPL requirements for linked/modified components |
| https://github.com/QuantConnect/Lean | Multi-asset engine and brokerage abstractions | Apache-2.0 | Preserve license and NOTICE requirements |
| https://github.com/microsoft/qlib | ML signal research | MIT | ML results require leakage and selection-bias controls |
| https://github.com/hummingbot/hummingbot | Market-making/execution architecture | Apache-2.0 | Not a directional strategy profitability source |
| https://github.com/AI4Finance-Foundation/FinRL-Trading | Reinforcement-learning research | Apache-2.0 | RL is particularly vulnerable to overfitting and unrealistic fills |

## Why no "most profitable" strategy was imported

No comparable, independently audited performance record was established across these repositories. A strategy with a high displayed backtest return may have hidden leverage, selective dates, unrealistic fills, survivorship bias, or parameter overfitting. This repository therefore starts with transparent baseline algorithms and requires reproducible out-of-sample evidence before accepting any third-party strategy.

## Proposed integration sequence

1. Crypto: reproduce a Freqtrade/Jesse strategy in a separate adapter and compare it against the original ETHUSDT confluence strategy.
2. Indian index futures: use timestamped NSE futures data, actual lot/tick specs, expiry and roll logic, and full transaction taxes/fees.
3. CME futures: use contract-specific tick values, multipliers, sessions, expiry and continuous-contract roll adjustments.
4. Options: separate project phase requiring option-chain bid/ask data and contract-level P&L, not underlying OHLCV proxy data.
5. Multi-asset portfolio: normalize risk by volatility and contract value, then model correlated drawdowns and portfolio margin constraints.

All upstream code reuse must be accompanied by the exact license text, copyright notices, and attribution required by that repository.
