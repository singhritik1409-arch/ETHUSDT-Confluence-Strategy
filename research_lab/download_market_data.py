"""Download public daily research datasets.

NSE symbols below are cash-index proxies, not NSE futures. Yahoo continuous
futures symbols are research proxies and do not replace exchange contract data.
Crypto data uses Binance USD-M perpetual klines.
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "research"
BINANCE = "https://fapi.binance.com"

YAHOO_UNIVERSE = {
    "india_nifty50_cash_index_proxy": "^NSEI",
    "india_banknifty_cash_index_proxy": "^NSEBANK",
    "cme_es_continuous_proxy": "ES=F",
    "cme_nq_continuous_proxy": "NQ=F",
    "cme_gold_continuous_proxy": "GC=F",
    "cme_crude_continuous_proxy": "CL=F",
    "cme_eur_futures_continuous_proxy": "6E=F",
}


def yahoo_daily(symbol: str, start: str) -> pd.DataFrame:
    raw = yf.download(symbol, start=start, interval="1d", auto_adjust=False,
                      progress=False, actions=False, threads=False)
    if raw.empty:
        raise RuntimeError(f"No Yahoo Finance data returned for {symbol}")
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    raw = raw.rename(columns={c: str(c).lower().replace(" ", "_") for c in raw.columns})
    raw.index.name = "timestamp"
    raw = raw.reset_index()
    date_col = "timestamp" if "timestamp" in raw else raw.columns[0]
    out = pd.DataFrame({
        "timestamp": pd.to_datetime(raw[date_col], utc=True),
        "open": raw["open"], "high": raw["high"], "low": raw["low"],
        "close": raw["close"],
        "volume": raw["volume"] if "volume" in raw else 0,
    })
    return out.dropna(subset=["open", "high", "low", "close"]).sort_values("timestamp")


def binance_daily(symbol: str, start: str) -> pd.DataFrame:
    start_ms = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
    end_ms = int(pd.Timestamp.now(tz="UTC").timestamp() * 1000)
    rows = []
    session = requests.Session()
    while start_ms < end_ms:
        response = session.get(
            f"{BINANCE}/fapi/v1/klines",
            params={"symbol": symbol, "interval": "1d", "startTime": start_ms, "limit": 1500},
            timeout=30,
        )
        response.raise_for_status()
        batch = response.json()
        if not batch:
            break
        rows.extend(batch)
        next_start = int(batch[-1][0]) + 1
        if next_start <= start_ms:
            break
        start_ms = next_start
        time.sleep(0.1)
    if not rows:
        raise RuntimeError(f"No Binance USD-M futures data returned for {symbol}")
    df = pd.DataFrame(rows, columns=[
        "open_time", "open", "high", "low", "close", "volume", "close_time",
        "quote_volume", "trades", "taker_base", "taker_quote", "ignore"])
    out = pd.DataFrame({
        "timestamp": pd.to_datetime(df["open_time"], unit="ms", utc=True),
        "open": df["open"].astype(float), "high": df["high"].astype(float),
        "low": df["low"].astype(float), "close": df["close"].astype(float),
        "volume": df["volume"].astype(float),
    })
    return out.drop_duplicates("timestamp").sort_values("timestamp")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2018-01-01")
    args = parser.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    manifest = []
    universe = {**YAHOO_UNIVERSE,
                "crypto_btcusdt_binance_usdm_perpetual": "BTCUSDT",
                "crypto_ethusdt_binance_usdm_perpetual": "ETHUSDT"}
    for name, symbol in universe.items():
        try:
            source_label = "Binance USD-M perpetual futures"
            proxy_label = "Binance USD-M perpetual"
            if name.startswith("crypto_"):
                try:
                    frame = binance_daily(symbol, args.start)
                except Exception as binance_error:
                    # Some hosted runners/geographies receive HTTP 451 from Binance.
                    # Fall back to Yahoo spot history and label it explicitly.
                    yahoo_symbol = "BTC-USD" if symbol == "BTCUSDT" else "ETH-USD"
                    print(f"[WARN] Binance unavailable for {symbol}: {binance_error}; using {yahoo_symbol} spot proxy")
                    frame = yahoo_daily(yahoo_symbol, args.start)
                    name = name.replace("_binance_usdm_perpetual", "_yahoo_spot_proxy")
                    symbol = yahoo_symbol
                    source_label = "Yahoo Finance spot history"
                    proxy_label = "Yahoo spot proxy, not perpetual futures"
            else:
                frame = yahoo_daily(symbol, args.start)
                if name == "cme_crude_continuous_proxy":
                    # CL continuous series contains the April 2020 negative-price
                    # episode; simple percentage returns are invalid across zero.
                    nonpositive = frame.loc[(frame[["open", "high", "low", "close"]] <= 0).any(axis=1), "timestamp"]
                    if not nonpositive.empty:
                        last_nonpositive = nonpositive.max()
                        frame = frame.loc[frame["timestamp"] > last_nonpositive].copy()
                        print(f"[INFO] Trimmed {symbol} through last non-positive close ({last_nonpositive})")
            path = DATA / f"{name}.csv"
            frame.to_csv(path, index=False)
            manifest.append({
                "dataset": name, "source_symbol": symbol, "rows": len(frame),
                "first_timestamp": str(frame["timestamp"].min()),
                "last_timestamp": str(frame["timestamp"].max()),
                "path": str(path.relative_to(ROOT)),
                "source": source_label if name.startswith("crypto_") else "Yahoo Finance",
                "proxy_warning": (proxy_label if name.startswith("crypto_")
                                  else "NSE cash index, not futures" if name.startswith("india_")
                                  else "Yahoo continuous-futures symbol; contract rolls/specifications not independently reconstructed"
                                  if name.startswith("cme_") else "Daily price proxy"),
            })
            print(f"[OK] {name}: {len(frame):,} rows")
        except Exception as exc:
            manifest.append({"dataset": name, "source_symbol": symbol, "error": str(exc)})
            print(f"[WARN] {name}: {exc}")
    pd.DataFrame(manifest).to_csv(DATA / "manifest.csv", index=False)
    successes = sum("error" not in row for row in manifest)
    if successes == 0:
        raise SystemExit("No datasets downloaded successfully")


if __name__ == "__main__":
    main()
