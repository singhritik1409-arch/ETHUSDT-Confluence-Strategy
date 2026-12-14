#!/usr/bin/env python3
"""
strategy.py
-----------
ETHUSDT perpetual, 3-minute bars.

Every strategy component built across this research session, combined into one
CONFLUENCE ensemble. Each component casts a vote (+1 long / -1 short / 0), the
votes are summed, and a trade is taken only when the score reaches a threshold.

Components
    1. FRVP          volume profile: POC / VAH / VAL, value-area mean reversion
    2. Order blocks  last opposing candle before a displacement move
    3. Support/Res   clustered swing pivots with a minimum touch count
    4. RSI(2)        short-term pullback extreme
    5. Trend MA      200-bar regime bias
    6. Volume spike  participation confirmation (gate)
    7. Efficiency R  Kaufman ratio: mean reversion needs a choppy tape (gate)

Risk management (from the v2 work)
    - ATR stop, target at POC or the far value-area edge
    - cost-per-R filter: reject any trade whose round-trip cost exceeds
      MAX_COST_R of the risked amount
    - net reward:risk enforced AFTER costs
    - breakeven stop at +1R, time stop, drawdown throttle

Honest framing
    This is run at several confluence thresholds and ALL of them are reported.
    Nothing is selected on profitability. The cost hurdle is printed alongside,
    because on 3-minute bars it is the dominant term and the reader should see
    it next to the returns rather than have to derive it.

Run:
    python fetch_eth3m.py      # once
    python strategy.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "data", "ETHUSDT_3m.csv")

# ============================== CONFIG =================================
START_CAPITAL = 10_000.0
RISK_PER_TRADE = 0.01
TAKER_FEE = 0.0005            # 0.05% per side (Binance futures taker)
SLIPPAGE = 0.0002             # 0.02% per side
ROUND_TRIP = 2 * TAKER_FEE + 2 * SLIPPAGE

# component parameters
FRVP_LOOKBACK = 100
FRVP_BINS = 50
VALUE_AREA = 0.70
OB_DISPLACE = 1.5             # displacement move, in ATR, that defines an order block
OB_SCAN = 6                   # bars allowed for the displacement to complete
OB_EXPIRY = 200               # an unmitigated order block goes stale after this
PIVOT_BARS = 5
SR_LOOKBACK = 300
SR_STRIDE = 10                # recompute S/R every N bars, forward-fill between
TOUCH_PCT = 0.0025
MIN_TOUCHES = 2
RSI_LEN = 2
RSI_LONG = 10                 # RSI below this = oversold; above 100-this = overbought
TREND_MA = 200
VOL_SMA = 20
VOL_SPIKE = 1.2
ER_PERIOD = 50
ER_MAX = 0.35                 # above this the tape is trending, not fadeable

# risk management
ATR_PERIOD = 14
ATR_SL_MULT = 1.5
MIN_RR = 1.5
MAX_COST_R = 0.15             # round-trip cost must stay under 15% of risk
BE_TRIGGER = 1.0
MAX_HOLD = 40                 # bars (40 x 3m = 2 hours)
THROTTLE_DD = 0.10
THROTTLE_FACTOR = 0.5

CONFLUENCE_LEVELS = [2, 3, 4, 5]
BARS_PER_YEAR = 365 * 480
# =======================================================================


# ============================ INDICATORS ===============================
def load():
    df = pd.read_csv(CSV)
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
    return df.set_index("datetime").sort_index()


def atr_series(df):
    prev = df["close"].shift()
    tr = pd.concat([df["high"] - df["low"],
                    (df["high"] - prev).abs(),
                    (df["low"] - prev).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / ATR_PERIOD, adjust=False, min_periods=ATR_PERIOD).mean()


def rsi_series(c):
    d = c.diff()
    gain = d.clip(lower=0).ewm(alpha=1 / RSI_LEN, adjust=False).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1 / RSI_LEN, adjust=False).mean()
    return (100 - 100 / (1 + gain / loss.replace(0, np.nan))).fillna(50.0)


# ---------------------------- 1. FRVP ----------------------------------
def distribute_volume(lows, highs, vols, edges):
    lo, hi = lows[:, None], highs[:, None]
    overlap = np.clip(np.minimum(hi, edges[None, 1:]) - np.maximum(lo, edges[None, :-1]),
                      0.0, None)
    span = highs - lows
    ok = span > 0
    frac = np.zeros_like(overlap)
    frac[ok] = overlap[ok] / span[ok][:, None]
    bv = (frac * vols[:, None]).sum(axis=0)
    if (~ok).any():
        idx = np.clip(np.searchsorted(edges, lows[~ok], side="right") - 1, 0, FRVP_BINS - 1)
        np.add.at(bv, idx, vols[~ok])
    return bv


def value_area(bv, edges):
    total = bv.sum()
    if total <= 0:
        return np.nan, np.nan, np.nan
    p = int(np.argmax(bv))
    target = VALUE_AREA * total
    lo_i = hi_i = p
    acc = bv[p]
    while acc < target:
        up = bv[hi_i + 1] if hi_i + 1 < FRVP_BINS else -1.0
        dn = bv[lo_i - 1] if lo_i - 1 >= 0 else -1.0
        if up < 0 and dn < 0:
            break
        if up >= dn:
            hi_i += 1; acc += up
        else:
            lo_i -= 1; acc += dn
    return (edges[p] + edges[p + 1]) / 2.0, edges[hi_i + 1], edges[lo_i]


def compute_frvp(high, low, volume):
    n = len(high)
    poc = np.full(n, np.nan); vah = np.full(n, np.nan); val = np.full(n, np.nan)
    for i in range(FRVP_LOOKBACK - 1, n):
        s = slice(i - FRVP_LOOKBACK + 1, i + 1)
        lo_w, hi_w = low[s].min(), high[s].max()
        if hi_w <= lo_w:
            continue
        edges = np.linspace(lo_w, hi_w, FRVP_BINS + 1)
        poc[i], vah[i], val[i] = value_area(
            distribute_volume(low[s], high[s], volume[s], edges), edges)
    return poc, vah, val


# ------------------------- 2. Order blocks -----------------------------
def compute_order_blocks(o, h, l, c, atr):
    """
    Bullish OB : the last DOWN candle before price rises >= OB_DISPLACE x ATR
                 within OB_SCAN bars. Zone = that candle's [low, high].
    Bearish OB : mirror image.

    Causality: an order block formed at bar i is only KNOWN once the
    displacement completes at bar i+OB_SCAN, so it is published from that bar
    onward, never retroactively at i. Definition fixed BEFORE testing, as the
    concept has many variants and shopping between them is how you fool
    yourself.
    """
    n = len(c)
    bull_lo = np.full(n, np.nan); bull_hi = np.full(n, np.nan)
    bear_lo = np.full(n, np.nan); bear_hi = np.full(n, np.nan)

    pending_bull = None   # (lo, hi, published_bar)
    pending_bear = None

    for i in range(1, n - OB_SCAN):
        a = atr[i]
        if not np.isfinite(a) or a <= 0:
            continue
        fwd_hi = h[i + 1:i + 1 + OB_SCAN].max()
        fwd_lo = l[i + 1:i + 1 + OB_SCAN].min()

        if c[i] < o[i] and (fwd_hi - c[i]) >= OB_DISPLACE * a:
            pending_bull = (l[i], h[i], i + OB_SCAN)
        if c[i] > o[i] and (c[i] - fwd_lo) >= OB_DISPLACE * a:
            pending_bear = (l[i], h[i], i + OB_SCAN)

        if pending_bull and i >= pending_bull[2]:
            lo_, hi_, pub = pending_bull
            if i - pub > OB_EXPIRY or l[i] < lo_:
                pending_bull = None
            else:
                bull_lo[i], bull_hi[i] = lo_, hi_
        if pending_bear and i >= pending_bear[2]:
            lo_, hi_, pub = pending_bear
            if i - pub > OB_EXPIRY or h[i] > hi_:
                pending_bear = None
            else:
                bear_lo[i], bear_hi[i] = lo_, hi_

    return bull_lo, bull_hi, bear_lo, bear_hi


# ----------------------- 3. Support / resistance -----------------------
def find_level(vals, close, side):
    if len(vals) == 0:
        return np.nan
    cands = vals[vals < close] if side == "support" else vals[vals > close]
    best, bd = np.nan, None
    for c0 in cands:
        cl = vals[np.abs(vals - c0) / c0 <= TOUCH_PCT]
        if len(cl) < MIN_TOUCHES:
            continue
        lvl = cl.mean()
        if (side == "support" and lvl >= close) or (side == "resistance" and lvl <= close):
            continue
        d = abs(close - lvl)
        if bd is None or d < bd:
            best, bd = lvl, d
    return best


def compute_sr(h, l, c):
    """Clustered pivot levels, recomputed every SR_STRIDE bars and held between."""
    n = len(c)
    k = PIVOT_BARS
    ph, pl = [], []
    for i in range(k, n - k):
        if h[i] == h[i - k:i + k + 1].max():
            ph.append(i)
        if l[i] == l[i - k:i + k + 1].min():
            pl.append(i)
    ph = np.array(ph, dtype=int); pl = np.array(pl, dtype=int)
    ph_v, pl_v = h[ph], l[pl]

    sup = np.full(n, np.nan); res = np.full(n, np.nan)
    for t in range(TREND_MA, n, SR_STRIDE):
        lo_m = (pl <= t - PIVOT_BARS) & (pl >= t - SR_LOOKBACK)
        hi_m = (ph <= t - PIVOT_BARS) & (ph >= t - SR_LOOKBACK)
        sup[t] = find_level(pl_v[lo_m], c[t], "support")
        res[t] = find_level(ph_v[hi_m], c[t], "resistance")
    return (pd.Series(sup).ffill().to_numpy(), pd.Series(res).ffill().to_numpy())


# =========================== CONFLUENCE ================================
def build_votes(df):
    """Each component votes +1 long / -1 short / 0. Returns (df, votes)."""
    c = df["close"]; h = df["high"]; l = df["low"]; o = df["open"]

    df["atr"] = atr_series(df)
    df["rsi"] = rsi_series(c)
    df["sma"] = c.rolling(TREND_MA).mean()
    df["vol_sma"] = df["volume"].rolling(VOL_SMA).mean()

    net = (c - c.shift(ER_PERIOD)).abs()
    path = c.diff().abs().rolling(ER_PERIOD).sum()
    df["er"] = (net / path.replace(0, np.nan)).fillna(1.0)

    print("  [1/3] FRVP volume profile...")
    poc, vah, val = compute_frvp(h.to_numpy(), l.to_numpy(), df["volume"].to_numpy())
    df["poc"], df["vah"], df["val"] = poc, vah, val

    print("  [2/3] order blocks...")
    bull_lo, bull_hi, bear_lo, bear_hi = compute_order_blocks(
        o.to_numpy(), h.to_numpy(), l.to_numpy(), c.to_numpy(), df["atr"].to_numpy())

    print("  [3/3] support / resistance...")
    sup, res = compute_sr(h.to_numpy(), l.to_numpy(), c.to_numpy())
    df["sup"], df["res"] = sup, res

    v = pd.DataFrame(index=df.index)
    inside = (c > df["val"]) & (c < df["vah"])
    v["frvp"] = np.where((l < df["val"]) & inside, 1,
                np.where((h > df["vah"]) & inside, -1, 0))
    v["ob"] = np.where((l <= bull_hi) & (c >= bull_lo), 1,
              np.where((h >= bear_lo) & (c <= bear_hi), -1, 0))
    v["sr"] = np.where(np.isfinite(sup) & ((c - sup) / c <= 0.004), 1,
              np.where(np.isfinite(res) & ((res - c) / c <= 0.004), -1, 0))
    v["rsi"] = np.where(df["rsi"] < RSI_LONG, 1,
               np.where(df["rsi"] > 100 - RSI_LONG, -1, 0))
    v["trend"] = np.where(c > df["sma"], 1, np.where(c < df["sma"], -1, 0))

    # gates - not votes: both must hold for any trade
    df["gate_vol"] = df["volume"] > VOL_SPIKE * df["vol_sma"]
    df["gate_er"] = df["er"] <= ER_MAX

    v["score"] = v[["frvp", "ob", "sr", "rsi", "trend"]].sum(axis=1)
    return df, v


# ============================ BACKTEST =================================
def backtest(df, v, min_conf):
    o, h, l, c = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    atr = df["atr"].to_numpy()
    poc, vah, val = (df[k].to_numpy() for k in ("poc", "vah", "val"))
    gate = (df["gate_vol"] & df["gate_er"]).to_numpy()
    score = v["score"].to_numpy()
    idx = df.index
    n = len(df)

    cash = START_CAPITAL
    equity = np.full(n, START_CAPITAL)
    peak = START_CAPITAL
    trades = []
    pos = None
    pending = None
    rejected_cost = 0

    for i in range(max(TREND_MA, FRVP_LOOKBACK, ER_PERIOD), n):
        # 1) fill
        if pending is not None and pos is None:
            side = pending["side"]
            entry = o[i] * (1 + SLIPPAGE) if side == 1 else o[i] * (1 - SLIPPAGE)
            sd = abs(entry - pending["sl"])
            tp = pending["tp"]
            cost_px = entry * ROUND_TRIP
            if sd > 0 and np.isfinite(tp):
                tpd = (tp - entry) if side == 1 else (entry - tp)
                net_rr = (tpd - cost_px) / (sd + cost_px) if tpd > 0 else -1
                if cost_px / sd > MAX_COST_R or net_rr < MIN_RR:
                    rejected_cost += 1
                else:
                    risk = RISK_PER_TRADE * (THROTTLE_FACTOR
                                             if cash < peak * (1 - THROTTLE_DD) else 1.0)
                    qty = min(cash * risk / sd, cash / (entry * (1 + TAKER_FEE)))
                    if qty > 0:
                        fee = TAKER_FEE * qty * entry
                        cash -= fee
                        pos = dict(side=side, i=i, t=idx[i], entry=entry,
                                   sl=pending["sl"], tp=tp, sd=sd, qty=qty,
                                   fee=fee, be=False)
            pending = None

        # 2) exit
        if pos is not None:
            s = pos["side"]
            px, why = None, None
            if s == 1:
                if o[i] <= pos["sl"]: px, why = o[i] * (1 - SLIPPAGE), "SL gap"
                elif o[i] >= pos["tp"]: px, why = o[i] * (1 - SLIPPAGE), "TP gap"
                elif l[i] <= pos["sl"]: px, why = pos["sl"] * (1 - SLIPPAGE), "SL"
                elif h[i] >= pos["tp"]: px, why = pos["tp"] * (1 - SLIPPAGE), "TP"
            else:
                if o[i] >= pos["sl"]: px, why = o[i] * (1 + SLIPPAGE), "SL gap"
                elif o[i] <= pos["tp"]: px, why = o[i] * (1 + SLIPPAGE), "TP gap"
                elif h[i] >= pos["sl"]: px, why = pos["sl"] * (1 + SLIPPAGE), "SL"
                elif l[i] <= pos["tp"]: px, why = pos["tp"] * (1 + SLIPPAGE), "TP"
            if px is None and i - pos["i"] >= MAX_HOLD:
                px = c[i] * (1 - SLIPPAGE) if s == 1 else c[i] * (1 + SLIPPAGE)
                why = "time"
            if px is not None:
                xfee = TAKER_FEE * pos["qty"] * px
                pnl = s * pos["qty"] * (px - pos["entry"]) - pos["fee"] - xfee
                cash += pnl
                trades.append(dict(side="long" if s == 1 else "short",
                                   entry_time=pos["t"], exit_time=idx[i],
                                   entry=pos["entry"], exit=px, pnl=pnl,
                                   reason=why, year=idx[i].year))
                pos = None

        # 3) breakeven arm (after the exit check, so it cannot close same bar)
        if pos is not None and not pos["be"]:
            trig = BE_TRIGGER * pos["sd"]
            buf = pos["entry"] * ROUND_TRIP
            if pos["side"] == 1 and h[i] >= pos["entry"] + trig:
                pos["sl"] = max(pos["sl"], pos["entry"] + buf); pos["be"] = True
            elif pos["side"] == -1 and l[i] <= pos["entry"] - trig:
                pos["sl"] = min(pos["sl"], pos["entry"] - buf); pos["be"] = True

        # 4) mark
        equity[i] = (cash + pos["side"] * pos["qty"] * (c[i] - pos["entry"])
                     if pos is not None else cash)
        peak = max(peak, equity[i])

        # 5) signal
        if pos is None and pending is None and i < n - 1 and gate[i]:
            if score[i] >= min_conf:
                pending = dict(side=1, sl=l[i] - ATR_SL_MULT * atr[i],
                               tp=poc[i] if poc[i] > c[i] else vah[i])
            elif score[i] <= -min_conf:
                pending = dict(side=-1, sl=h[i] + ATR_SL_MULT * atr[i],
                               tp=poc[i] if poc[i] < c[i] else val[i])

    return trades, equity, rejected_cost


def metrics(trades, equity, days):
    pnl = np.array([t["pnl"] for t in trades]) if trades else np.array([])
    eq = equity
    peak = np.maximum.accumulate(eq)
    dd = ((eq / peak) - 1).min() * 100
    rets = np.diff(eq) / eq[:-1]
    sd = rets.std(ddof=1) if len(rets) > 1 else 0
    sharpe = (rets.mean() / sd) * np.sqrt(BARS_PER_YEAR) if sd > 0 else np.nan
    gp = pnl[pnl > 0].sum() if len(pnl) else 0
    gl = -pnl[pnl < 0].sum() if len(pnl) else 0
    return {
        "trades": len(pnl),
        "trades/day": len(pnl) / days if days else 0,
        "win %": (pnl > 0).mean() * 100 if len(pnl) else np.nan,
        "PF": gp / gl if gl > 0 else np.nan,
        "net $": eq[-1] - START_CAPITAL,
        "return %": (eq[-1] / START_CAPITAL - 1) * 100,
        "maxDD %": dd,
        "Sharpe": sharpe,
    }


def main():
    if not os.path.exists(CSV):
        raise SystemExit(f"missing {CSV} - run fetch_eth3m.py first")
    df = load()
    days = (df.index[-1] - df.index[0]).total_seconds() / 86400
    print(f"[data] {len(df):,} 3-minute bars, {df.index[0].date()} -> "
          f"{df.index[-1].date()} ({days:.0f} days)")

    print("[build] computing components...")
    df, v = build_votes(df)

    counts = {k: int((v[k] != 0).sum()) for k in ("frvp", "ob", "sr", "rsi", "trend")}
    print(f"[build] non-zero votes: {counts}")
    print(f"[build] gates passed: volume {int(df['gate_vol'].sum()):,}, "
          f"ER {int(df['gate_er'].sum()):,}, both "
          f"{int((df['gate_vol'] & df['gate_er']).sum()):,}")

    atr_pct = (df["atr"] / df["close"]).median()
    print("\n" + "=" * 92)
    print("COST HURDLE  (the dominant term on 3-minute bars)")
    print("=" * 92)
    print(f"  median 3m ATR      : {atr_pct * 100:.3f}% of price")
    print(f"  round-trip cost    : {ROUND_TRIP * 100:.3f}% "
          f"(taker {TAKER_FEE*100:.2f}% + slip {SLIPPAGE*100:.2f}%, both sides)")
    print(f"  HURDLE             : {ROUND_TRIP / atr_pct:.2f} ATR per trade to break even")
    print("=" * 92)

    rows = {}
    curves = {}
    all_trades = {}
    for mc in CONFLUENCE_LEVELS:
        trades, eq, rej = backtest(df, v, mc)
        m = metrics(trades, eq, days)
        m["cost-rejected"] = rej
        rows[f"score >= {mc}"] = m
        curves[f"score >= {mc}"] = pd.Series(eq, index=df.index)
        all_trades[mc] = trades
        print(f"[run] confluence >= {mc}: {m['trades']:,} trades "
              f"({m['trades/day']:.2f}/day), {m['return %']:+.1f}%, "
              f"{rej:,} rejected by the cost filter")

    out = pd.DataFrame(rows)
    print("\n" + "=" * 92)
    print("RESULTS AT EVERY CONFLUENCE LEVEL  (all reported, none selected)")
    print("=" * 92)
    print(out.to_string(float_format=lambda x: f"{x:,.2f}"))
    print("=" * 92)

    best_n = max(all_trades, key=lambda k: len(all_trades[k]))
    if all_trades[best_n]:
        pd.DataFrame(all_trades[best_n]).to_csv(
            os.path.join(HERE, "trades_eth_3m.csv"), index=False)
        print(f"[trades] most active level (score>={best_n}) written to trades_eth_3m.csv")

    fig, ax = plt.subplots(figsize=(13, 6))
    for name, eq in curves.items():
        ax.plot(eq.index, eq.values, lw=1.1, label=name)
    ax.axhline(START_CAPITAL, color="grey", ls=":", lw=1)
    ax.set_title("ETHUSDT 3m — confluence ensemble "
                 "(FRVP + order blocks + S/R + RSI + trend)")
    ax.set_ylabel("Equity ($)")
    ax.legend(); ax.grid(alpha=0.3)
    fig.tight_layout()
    p = os.path.join(HERE, "eth_3m_confluence.png")
    fig.savefig(p, dpi=140)
    print(f"[chart] saved -> {p}")


if __name__ == "__main__":
    main()