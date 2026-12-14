"""Gold and Bitcoin trend-rule comparison: Donchian vs 200-day moving average.

Daily close signals are executed at next open; returns are open-to-next-open.
This is a transparent proxy-data research baseline, not contract-level execution.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data/research"
OUT=ROOT/"results/gold_btc_trend_comparison"
OUT.mkdir(parents=True,exist_ok=True)

def load(path):
    d=pd.read_csv(path)
    d["timestamp"]=pd.to_datetime(d.timestamp,utc=True)
    d=d.sort_values("timestamp").drop_duplicates("timestamp").set_index("timestamp")
    for c in ["open","high","low","close"]: d[c]=pd.to_numeric(d[c],errors="coerce")
    d=d.dropna(subset=["open","high","low","close"])
    d=d[(d[["open","high","low","close"]]>0).all(axis=1)]
    return d

def calc_metrics(r,p,bpy):
    r=r.fillna(0); eq=(1+r).cumprod(); dd=eq/eq.cummax()-1
    sd=r.std(ddof=1); yrs=len(r)/bpy
    cagr=eq.iloc[-1]**(1/yrs)-1 if yrs and eq.iloc[-1]>0 else np.nan
    return {"total_return_pct":round((eq.iloc[-1]-1)*100,2),
      "cagr_pct":round(cagr*100,2) if np.isfinite(cagr) else None,
      "vol_pct":round(sd*np.sqrt(bpy)*100,2) if pd.notna(sd) else None,
      "sharpe":round(r.mean()/sd*np.sqrt(bpy),3) if pd.notna(sd) and sd>0 else None,
      "max_drawdown_pct":round(dd.min()*100,2),
      "exposure_pct":round((p.abs()>0).mean()*100,1)}

def signal(d,kind):
    c=d.close
    if kind=="Donchian_55_20":
        hi=c.shift(1).rolling(55).max(); lo=c.shift(1).rolling(20).min()
        s=pd.Series(0.,index=c.index); state=0.
        for i in range(len(c)):
            if pd.isna(hi.iloc[i]) or pd.isna(lo.iloc[i]): s.iloc[i]=0; continue
            if state==0 and c.iloc[i]>hi.iloc[i]: state=1.
            elif state==1 and c.iloc[i]<lo.iloc[i]: state=0.
            s.iloc[i]=state
        return s
    if kind=="Donchian_100_20":
        hi=c.shift(1).rolling(100).max(); lo=c.shift(1).rolling(20).min()
        s=pd.Series(0.,index=c.index); state=0.
        for i in range(len(c)):
            if pd.isna(hi.iloc[i]) or pd.isna(lo.iloc[i]): s.iloc[i]=0; continue
            if state==0 and c.iloc[i]>hi.iloc[i]: state=1.
            elif state==1 and c.iloc[i]<lo.iloc[i]: state=0.
            s.iloc[i]=state
        return s
    if kind=="SMA_200":
        return (c>c.rolling(200,min_periods=200).mean()).astype(float)
    if kind=="Buy_Hold": return pd.Series(1.,index=c.index)
    raise ValueError(kind)

def run():
    specs={
      "gold_GC_continuous_proxy":("cme_gold_continuous_proxy.csv",252),
      "bitcoin_BTC_USD_spot_proxy":("bitcoin_BTC_USD_spot_proxy.csv",365),
    }
    rows=[]; yearly=[]; curves=[]
    for asset,(filename,bpy) in specs.items():
        path=DATA/filename
        if not path.exists():
            rows.append({"asset":asset,"error":f"Missing {path}"}); continue
        d=load(path)
        if len(d)<300:
            rows.append({"asset":asset,"error":f"Insufficient bars: {len(d)}"}); continue
        fwd=(d.open.shift(-1)/d.open-1).replace([np.inf,-np.inf],np.nan).fillna(0)
        for strat in ["Donchian_55_20","Donchian_100_20","SMA_200","Buy_Hold"]:
            sig=signal(d,strat)
            pos=sig.shift(1).fillna(0)
            turnover=pos.diff().abs().fillna(pos.abs())
            for bps in [0,2.5,5,10]:
                net=pos*fwd-turnover*bps/10000
                m=calc_metrics(net,pos,bpy)
                rows.append({"asset":asset,"strategy":strat,"cost_bps_per_side":bps,
                  "bars":len(d),"start":str(d.index.min().date()),"end":str(d.index.max().date()),**m})
                eq=(1+net).cumprod()
                for year,rr in net.groupby(net.index.year):
                    yearly.append({"asset":asset,"strategy":strat,"cost_bps_per_side":bps,
                      "year":int(year),"return_pct":round(((1+rr).prod()-1)*100,2)})
                if bps==5:
                    curves.append(pd.DataFrame({"timestamp":d.index,"asset":asset,"strategy":strat,
                      "net_return":net.values,"equity":eq.values,"position":pos.values}))
    pd.DataFrame(rows).to_csv(OUT/"strategy_comparison.csv",index=False)
    pd.DataFrame(yearly).to_csv(OUT/"calendar_year_returns.csv",index=False)
    if curves: pd.concat(curves).to_csv(OUT/"equity_curves_5bps.csv",index=False)
    (OUT/"methodology.json").write_text(json.dumps({
      "signals":"Close-based; execute at next open; open-to-next-open return",
      "rules":"Long-only Donchian 55/20, Donchian 100/20, 200-day SMA filter, buy-and-hold",
      "costs_bps_per_side":[0,2.5,5,10],
      "annualization":"252 daily bars gold, 365 daily bars BTC",
      "limitations":"Gold Yahoo continuous GC proxy; BTC Yahoo spot proxy. No contract roll reconstruction, funding, futures basis, intraday stops, order book or exchange fees. Buy-and-hold has no initial/exit cost beyond turnover model.",
      "no_optimization":True},indent=2))
    print(pd.DataFrame(rows).to_string(index=False))
if __name__=="__main__": run()
