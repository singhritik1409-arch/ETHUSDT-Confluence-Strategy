#!/usr/bin/env python3
"""
fetch_eth3m.py
--------------
Downloads ETHUSDT USDT-M perpetual 3-minute bars from Binance and caches them
as CSV. Public endpoint, no API key.

3-minute bars are 480/day, so two years is ~350,000 rows. The download pages
1500 at a time and takes a couple of minutes; after that the CSV is reused.

Run:
    python fetch_eth3m.py
"""
import os
import time

import pandas as pd
import requests

FAPI = "https://fapi.binance.com"
SYMBOL = "ETHUSDT"
INTERVAL = "3m"
DAYS = 730
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
OUT = os.path.join(DATA_DIR, f"{SYMBOL}_{INTERVAL}.csv")

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "eth-3m-research/1.0"})


def get(path, params, tries=5):
    for attempt in range(tries):
        r = SESSION.get(FAPI + path, params=params, timeout=30)
        if r.status_code == 200:
            return r.json()
        if r.status_code in (418, 429):
            time.sleep(2 ** attempt)
            continue
        raise RuntimeError(f"{path} -> HTTP {r.status_code}: {r.text[:200]}")
    raise RuntimeError(f"{path} failed after {tries} attempts")


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(OUT):
        df = pd.read_csv(OUT)
        print(f"[data] cached: {len(df):,} rows -> {OUT}")
        return

    end_ms = int(pd.Timestamp.now(tz="UTC").timestamp() * 1000)
    cursor = end_ms - DAYS * 86_400_000
    rows = []
    while cursor < end_ms:
        batch = get("/fapi/v1/klines", {"symbol": SYMBOL, "interval": INTERVAL,
                                        "startTime": cursor, "limit": 1500})
        if not batch:
            break
        rows.extend(batch)
        nxt = batch[-1][0] + 1
        if nxt <= cursor:
            break
        cursor = nxt
        print(f"  {len(rows):,} bars", end="\r")
        time.sleep(0.10)
    print()

    df = pd.DataFrame(rows, columns=[
        "open_time", "open", "high", "low", "close", "volume", "close_time",
        "quote_volume", "trades", "tb_base", "tb_quote", "ignore"])
    df["datetime"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df = df[["datetime", "open", "high", "low", "close", "volume"]]
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = df[c].astype(float)
    df = df.drop_duplicates("datetime").sort_values("datetime").reset_index(drop=True)
    df.to_csv(OUT, index=False)
    print(f"[data] saved {len(df):,} rows -> {OUT}")
    print(f"[data] range {df['datetime'].iloc[0]} -> {df['datetime'].iloc[-1]}")


if __name__ == "__main__":
    main()