"""Original, transparent baseline signal generators.

Signals are calculated from completed bars. The backtest applies each signal
on the following bar to avoid using a close before it has occurred.
"""
from __future__ import annotations

import pandas as pd


def donchian_breakout(
    close: pd.Series,
    entry_window: int = 55,
    exit_window: int = 20,
) -> pd.Series:
    """Return {-1, 0, +1} trend signals from prior-window channel breaks."""
    if entry_window < 2 or exit_window < 1 or exit_window >= entry_window:
        raise ValueError("Require entry_window >= 2 and 1 <= exit_window < entry_window")
    prior_high = close.shift(1).rolling(entry_window, min_periods=entry_window).max()
    prior_low = close.shift(1).rolling(entry_window, min_periods=entry_window).min()
    exit_high = close.shift(1).rolling(exit_window, min_periods=exit_window).max()
    exit_low = close.shift(1).rolling(exit_window, min_periods=exit_window).min()

    signal = pd.Series(0.0, index=close.index)
    state = 0.0
    for i in range(len(close)):
        px = close.iloc[i]
        if pd.isna(prior_high.iloc[i]) or pd.isna(prior_low.iloc[i]):
            signal.iloc[i] = 0.0
            continue
        if state == 0 and px > prior_high.iloc[i]:
            state = 1.0
        elif state == 0 and px < prior_low.iloc[i]:
            state = -1.0
        elif state == 1 and px < exit_low.iloc[i]:
            state = 0.0
        elif state == -1 and px > exit_high.iloc[i]:
            state = 0.0
        signal.iloc[i] = state
    return signal.rename("signal")


def zscore_mean_reversion(
    close: pd.Series,
    window: int = 30,
    entry_z: float = 2.0,
    exit_z: float = 0.5,
) -> pd.Series:
    """Contrarian signal: fade large deviations and exit near the mean."""
    if window < 5 or entry_z <= exit_z or exit_z < 0:
        raise ValueError("Require window >= 5 and entry_z > exit_z >= 0")
    mean = close.rolling(window, min_periods=window).mean()
    std = close.rolling(window, min_periods=window).std(ddof=0).replace(0, pd.NA)
    z = (close - mean) / std

    signal = pd.Series(0.0, index=close.index)
    state = 0.0
    for i, value in enumerate(z):
        if pd.isna(value):
            signal.iloc[i] = 0.0
            continue
        if state == 0 and value >= entry_z:
            state = -1.0
        elif state == 0 and value <= -entry_z:
            state = 1.0
        elif state == 1 and value >= -exit_z:
            state = 0.0
        elif state == -1 and value <= exit_z:
            state = 0.0
        signal.iloc[i] = state
    return signal.rename("signal")
