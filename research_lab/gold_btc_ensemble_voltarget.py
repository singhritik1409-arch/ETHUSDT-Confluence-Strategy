"""Multi-lookback Donchian ensemble and volatility targeting for Gold and BTC."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data/research"
OUT=ROOT/"results/gold_btc_ensemble"
OUT.mkdir(parents=True,exist_ok=True)
SPECS={"gold_GC_continuous_proxy":("cme_gold_continuous_proxy.csv",252,0.10),
       "bitcoin_BTC_USD_spot_proxy":("bitcoin_BTC_USD_spot_proxy.csv",365,0.25)}
COSTS=[0,2.5,5,10,20]
MAX_EXPOSURE=1.0
VOL_WINDOW=30
VOL_FLOOR=0.05

def load(path):
 d=pd.read_csv(path); d["timestamp"]=pd.to_datetime(d.timestamp,utc=True)
 d=d.sort_values("timestamp").drop_duplicates("timestamp").set_index("timestamp")
 for c in ["open","high","low","close"]: d[c]=pd.to_numeric(d[c],errors="coerce")
 return d.dropna(subset=["open","high","low","close"]).loc[lambda x:(x[["open","high","low","close"]]>0).all(axis=1)]

def metrics(r,p,bpy):
 r=r.replace([np.inf,-np.inf],np.nan).fillna(0); eq=(1+r).cumprod()
 dd=eq/eq.cummax()-1; sd=r.std(ddof=1); years=len(r)/bpy
 return {"total_return_pct":round((eq.iloc[-1]-1)*100,2),
  "cagr_pct":round((eq.iloc[-1]**(1/years)-1)*100,2) if years and eq.iloc[-1]>0 else None,
  "vol_pct":round(sd*np.sqrt(bpy)*100,2) if pd.notna(sd) else None,
  "sharpe":round(r.mean()/sd*np.sqrt(bpy),3) if pd.notna(sd) and sd>0 else None,
  "max_drawdown_pct":round(dd.min()*100,2),
  "exposure_pct":round((p.abs()>1e-9).mean()*100,1),"avg_exposure":round(p.abs().mean(),3)}

def donchian_state(close,entry,exit_):
 hi=close.shift(1).rolling(entry,min_periods=entry).max()
 lo=close.shift(1).rolling(exit_,min_periods=exit_).min()
 out=pd.Series(0.,index=close.index); state=0.
 for i in range(len(close)):
  if pd.isna(hi.iloc[i]) or pd.isna(lo.iloc[i]): out.iloc[i]=0.; continue
  if state==0 and close.iloc[i]>hi.iloc[i]: state=1.
  elif state==1 and close.iloc[i]<lo.iloc[i]: state=0.
  out.iloc[i]=state
 return out

def make_signals(d,bpy,target_vol):
 c=d.close
 parts=pd.DataFrame({"D20_10":donchian_state(c,20,10),
  "D55_20":donchian_state(c,55,20),"D100_20":donchian_state(c,100,20)},index=c.index)
 ens=parts.mean(axis=1)
 rv=c.pct_change().rolling(VOL_WINDOW,min_periods=VOL_WINDOW).std()*np.sqrt(bpy)
 scale=(target_vol/rv.clip(lower=VOL_FLOOR)).clip(upper=MAX_EXPOSURE).fillna(0.)
 vt=ens*scale
 sma=(c>c.rolling(200,min_periods=200).mean()).astype(float)
 return parts,ens,vt,sma,rv

def evaluate(asset,d,bpy,target_vol):
 parts,ens,vt,sma,rv=make_signals(d,bpy,target_vol)
 fwd=(d.open.shift(-1)/d.open-1).replace([np.inf,-np.inf],np.nan).fillna(0)
 signals={"Ensemble_equal_weight":ens,"Ensemble_vol_targeted":vt,"SMA_200":sma,"Buy_Hold":pd.Series(1.,index=d.index)}
 rows=[]; yearly=[]; regimes=[]; curves=[]
 bull=d.close>d.close.rolling(200,min_periods=200).mean()
 med=rv.expanding(min_periods=VOL_WINDOW).median()
 reg=pd.Series("unknown",index=d.index)
 reg.loc[bull & (rv<=med)]="bull_low_vol"; reg.loc[bull & (rv>med)]="bull_high_vol"
 reg.loc[(~bull) & (rv<=med)]="bear_low_vol"; reg.loc[(~bull) & (rv>med)]="bear_high_vol"
 for name,sig in signals.items():
  pos=sig.shift(1).fillna(0.).clip(0,MAX_EXPOSURE)
  turnover=pos.diff().abs().fillna(pos.abs())
  for bps in COSTS:
   net=pos*fwd-turnover*bps/10000
   rows.append({"asset":asset,"strategy":name,"cost_bps_per_side":bps,
    "target_vol_pct":target_vol*100 if name=="Ensemble_vol_targeted" else None,
    "bars":len(d),"start":str(d.index.min().date()),"end":str(d.index.max().date()),**metrics(net,pos,bpy)})
   for year,rr in net.groupby(net.index.year):
    yearly.append({"asset":asset,"strategy":name,"cost_bps_per_side":bps,"year":int(year),
     "return_pct":round(((1+rr).prod()-1)*100,2)})
   if bps==10:
    curves.append(pd.DataFrame({"timestamp":d.index,"asset":asset,"strategy":name,
     "net_return":net.values,"equity":(1+net).cumprod().values,"position":pos.values}))
    for regime,idx in reg.groupby(reg).groups.items():
     mask=net.index.isin(idx)
     if mask.sum()>20:
      regimes.append({"asset":asset,"strategy":name,"cost_bps_per_side":bps,"regime":regime,
       "observations":int(mask.sum()),**metrics(net.loc[mask],pos.loc[mask],bpy)})
 # Chronological 60/20/20 split; no parameter tuning.
 n=len(d); c1=int(n*.6); c2=int(n*.8)
 for name,sig in signals.items():
  pos=sig.shift(1).fillna(0.).clip(0,MAX_EXPOSURE)
  net=pos*fwd-pos.diff().abs().fillna(pos.abs())*10/10000
  for label,a,b in [("design_60",0,c1),("validation_20",c1,c2),("final_holdout_20",c2,n)]:
   rows.append({"asset":asset,"strategy":name,"cost_bps_per_side":10,"sample":label,
    "bars":b-a,"start":str(d.index[a].date()),"end":str(d.index[b-1].date()),
    **metrics(net.iloc[a:b],pos.iloc[a:b],bpy)})
 return rows,yearly,regimes,curves,parts

def main():
 rows=[]; years=[]; regimes=[]; curves=[]; meta={}
 for asset,(file,bpy,target) in SPECS.items():
  d=load(DATA/file)
  r,y,g,c,parts=evaluate(asset,d,bpy,target); rows+=r; years+=y; regimes+=g; curves+=c
  meta[asset]={"bars":len(d),"start":str(d.index.min().date()),"end":str(d.index.max().date()),
   "annualization":bpy,"target_vol":target,"weights":{"20/10":1/3,"55/20":1/3,"100/20":1/3}}
  parts.to_csv(OUT/f"{asset}_component_signals.csv",index_label="timestamp")
 df=pd.DataFrame(rows); df.to_csv(OUT/"metrics.csv",index=False)
 pd.DataFrame(years).to_csv(OUT/"calendar_year_returns.csv",index=False)
 pd.DataFrame(regimes).to_csv(OUT/"regime_metrics.csv",index=False)
 if curves: pd.concat(curves).to_csv(OUT/"equity_curves_10bps.csv",index=False)
 (OUT/"methodology.json").write_text(json.dumps({"data":meta,
  "ensemble":"Equal-weight average of binary long-only Donchian 20/10, 55/20 and 100/20 states",
  "volatility_targeting":"Trailing 30-day realized volatility; target 10% Gold and 25% BTC; exposure capped at 1.0x; no leverage",
  "execution":"Close signal t, apply at open t+1; open-to-next-open returns",
  "cost_bps_per_side":COSTS,"sample_split":"Chronological 60% design / 20% validation / 20% final holdout",
  "limitations":"Gold Yahoo GC=F continuous proxy; BTC Yahoo BTC-USD spot proxy. No BTC perpetual funding/basis/liquidation, actual COMEX rolls, spread reconstruction, market impact or exchange-specific fees. Flat costs only."},indent=2))
 headline=df[(df.cost_bps_per_side==10)&(~df.get("sample",pd.Series(index=df.index,dtype=object)).notna())]
 lines=["# Gold and Bitcoin: Multi-Lookback Donchian Ensemble + Volatility Targeting",
  "","**Status:** Historical proxy-data experiment; not live validation.","",
  "## Headline results (10 bps per side)","","| Asset | Strategy | CAGR | Sharpe | Max DD | Exposure |",
  "|---|---|---:|---:|---:|---:|"]
 for _,r in headline.iterrows():
  lines.append(f"| {r.asset} | {r.strategy} | {r.get('cagr_pct')}% | {r.get('sharpe')} | {r.get('max_drawdown_pct')}% | {r.get('exposure_pct')}% |")
 lines += ["","## Chronological sample splits","See metrics.csv for design_60, validation_20 and final_holdout_20 rows. The last 20% is a chronological holdout, not to be retuned.",
  "","## Regime analysis","See regime_metrics.csv for bull/bear and low/high-volatility slices.",
  "","## Method and limitations",
  "- Equal-weight ensemble: 20/10, 55/20 and 100/20 Donchian state signals.",
  "- Volatility targets: 10% Gold and 25% BTC; long-only; max exposure 1.0x.",
  "- 30-day trailing close-to-close realized volatility; signals act next open.",
  "- BTC is spot, not BTCUSDT perpetual; funding and basis are not modelled.",
  "- Gold is a continuous-futures proxy, not individually rolled COMEX contracts.",
  "- Flat turnover costs are assumptions, not measured fills. Do not treat this as live-ready.",
  "","## Reproduction","Run python -m research_lab.gold_btc_ensemble_voltarget. Outputs are in results/gold_btc_ensemble/."]
 (OUT/"REPORT.md").write_text("\n".join(lines)+"\n")
 print(df.to_string(index=False))
if __name__=="__main__": main()

# Workflow trigger refresh: ensemble experiment implementation committed.
