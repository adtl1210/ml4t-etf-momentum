"""Exploratory development-only data/feature check; explicitly NOT an approved backtest input."""
from pathlib import Path
import hashlib, json, sys
import numpy as np
import pandas as pd
import exchange_calendars as xcals

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'outputs/m2_final_20261201'; RAW=BASE/'raw_development'; OUT=BASE/'DIAGNOSTIC_NOT_FOR_BACKTEST'
SYMBOLS=['SPY','QQQ','IWM','IWD','IWF','RSP','MDY','IJR','IJH','IJK','IYR','XLE','XLF','XLK','XLV','XLI','XLP','XLU','XLY','XLB']
FEATURES=['mom_21','mom_63','mom_126','mom_252_skip21','mom_126_vol','rev_5','dist_ma200','rvol_21','rvol_63','rvol_ratio_21_63','mdd_63','beta_spy_126','corr_spy_iwm_63','spy_rvol_pct','cs_rank_mom_126','mom_252_full','downside_63','rvol_126','rel_mom_spy_63','market_breadth_ma200_all20']

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def make_panel():
    receipt=json.loads((BASE/'access_audit.json').read_text())
    if receipt['status']!='COMPLETE' or receipt['success_count']!=20: raise ValueError('Audit incomplete')
    cal=xcals.get_calendar('XNYS',start='2005-01-01',end='2024-01-01')
    sessions=pd.DatetimeIndex(cal.sessions_in_range('2006-01-03','2023-12-29')).tz_localize(None);sessions.name='date'
    parts=[]
    for rec in receipt['records']:
        symbol=rec['symbol'];path=RAW/f'{symbol}_2006_2023.csv'
        if sha(path)!=rec['sha256']:raise ValueError(f'{symbol}: raw hash mismatch')
        if rec['bad_ohlcv_rows'] or rec['missing_nyse_sessions'] or rec['extra_non_nyse']:raise ValueError(f'{symbol}: input quality failure')
        df=pd.read_csv(path,parse_dates=['date']).set_index('date').sort_index()
        if not df.index.equals(sessions):raise ValueError(f'{symbol}: session mismatch')
        cols=['Open','High','Low','Close','Volume','Dividends','Stock Splits']
        if not np.isfinite(df[cols].to_numpy()).all():raise ValueError(f'{symbol}: required action data missing')
        if 'Capital Gains' in df and not np.isfinite(df['Capital Gains'].to_numpy()).all():raise ValueError(f'{symbol}: missing capital gain records')
        out=pd.DataFrame(index=sessions);out['symbol']=symbol
        for k in ['Open','High','Low','Close','Volume']:out[k.lower()]=df[k]
        out['dividend']=df['Dividends'];out['capital_gain']=df['Capital Gains'] if 'Capital Gains' in df else 0.0
        out['split']=df['Stock Splits'];d=out.dividend+out.capital_gain
        out['ret_cc']=(out.close+d)/out.close.shift(1)-1
        out['ret_oo']=(out.open+d)/out.open.shift(1)-1
        out['dollar_volume']=out.close*out.volume;out['cash_rate']=0.0
        parts.append(out.reset_index())
    panel=pd.concat(parts,ignore_index=True).sort_values(['date','symbol'],kind='stable').reset_index(drop=True)
    if panel.date.max()>=pd.Timestamp('2024-01-01'):raise ValueError('Holdout date detected')
    return panel

def compute(panel):
    ret=panel.pivot(index='date',columns='symbol',values='ret_cc').sort_index()
    if not {'SPY','IWM'}.issubset(ret.columns):raise ValueError('SPY and IWM required')
    if ret.iloc[1:].isna().any().any():raise ValueError('Missing return: abort, no stitching')
    tri=(1+ret.fillna(0.0)).cumprod()
    def mom(n,skip=0):return tri.shift(skip)/tri.shift(n)-1
    rv21=ret.rolling(21,min_periods=21).std()*np.sqrt(252)
    rv63=ret.rolling(63,min_periods=63).std()*np.sqrt(252)
    rv126=ret.rolling(126,min_periods=126).std()*np.sqrt(252)
    sp=ret['SPY'];iwm=ret['IWM']; m126=mom(126);m63=mom(63)
    ma=tri.rolling(200,min_periods=200).mean();available=ma.notna() & tri.notna()
    breadth=(tri.gt(ma)&available).sum(axis=1).div(available.sum(axis=1).replace(0,np.nan))
    def shared(series):return pd.DataFrame({c:series for c in ret.columns})
    cols={'mom_21':mom(21),'mom_63':m63,'mom_126':m126,'mom_252_skip21':mom(252,21),
          'mom_126_vol':m126/rv63.replace(0,np.nan),'rev_5':-mom(5),'dist_ma200':tri/ma-1,
          'rvol_21':rv21,'rvol_63':rv63,'rvol_ratio_21_63':rv21/rv63.replace(0,np.nan),
          'mdd_63':tri/tri.rolling(63,min_periods=63).max()-1,
          'beta_spy_126':ret.rolling(126,min_periods=126).cov(sp).div(sp.rolling(126,min_periods=126).var().replace(0,np.nan),axis=0),
          'corr_spy_iwm_63':shared(sp.rolling(63,min_periods=63).corr(iwm)),
          'spy_rvol_pct':shared(rv21['SPY'].expanding(min_periods=252).rank(pct=True)),
          'cs_rank_mom_126':m126.rank(axis=1,pct=True),'mom_252_full':mom(252),
          'downside_63':np.sqrt((ret.clip(upper=0)**2).rolling(63,min_periods=63).mean())*np.sqrt(252),
          'rvol_126':rv126,'rel_mom_spy_63':m63.sub(m63['SPY'],axis=0),
          'market_breadth_ma200_all20':shared(breadth)}
    res=pd.concat({name:df.stack(future_stack=True) for name,df in cols.items()},axis=1)
    res.index.names=['date','symbol'];res=res.reset_index()[['date','symbol',*FEATURES]]
    return res.sort_values(['date','symbol'],kind='stable').reset_index(drop=True).replace([np.inf,-np.inf],np.nan)

def main():
    if OUT.exists():raise SystemExit('Diagnostic output exists, do not overwrite')
    OUT.mkdir();(OUT/'NOT_FOR_BACKTEST.txt').write_text('UNAPPROVED data: split/corporate action and raw units under review. Breadth uses all available candidates, not the final liquidity-eligible universe. DO NOT use for trading/model/holdout.\n')
    panel=make_panel();features=compute(panel)
    checks=[]
    for cutoff in ['2013-12-31','2020-12-31']:
        p=panel[panel.date<=cutoff].copy();short=compute(p);full=features[features.date<=cutoff].reset_index(drop=True)
        pd.testing.assert_frame_equal(full,short,check_exact=True)
        checks.append({'cutoff':cutoff,'exact_prefix_match':True,'rows':len(short)})
    bymonth=features.groupby(features.date.dt.to_period('M'),sort=True)['date'].transform('max').eq(features.date)
    monthly=features.loc[bymonth].copy();numeric=monthly[FEATURES]
    summary={'classification':'DIAGNOSTIC_ONLY_NOT_FOR_BACKTEST','features_count':len(FEATURES),'feature_names':FEATURES,
      'rows_daily_panel':len(panel),'rows_features_daily':len(features),'rows_monthly':len(monthly),
      'all_finite_monthly_rows':int(np.isfinite(numeric.to_numpy()).all(axis=1).sum()),
      'nan_by_feature':{k:int(v) for k,v in numeric.isna().sum().items()},'prefix_invariance':checks,
      'scope':'20 U.S. equity ETFs; 2006–2023 only; no labels, model, strategy or holdout',
      'known_limitations':['Corporate-action split convention and volume units unverified for RSP IJR IJK XLF',
      'Breadth all20 available, not liquidity-eligible; final universe membership pending',
      'Yahoo adjusted/raw vintage and dividend completeness not certified PIT','Only two prefix cutoffs tested',
      'Feature selection and correlation to be done within training only; no final acceptance'],
      'outputs':{}}
    for name,df in [('panel_diagnostic.parquet',panel),('features_monthly_diagnostic.parquet',monthly)]:
        p=OUT/name;df.to_parquet(p,index=False);summary['outputs'][name]={'sha256':sha(p),'bytes':p.stat().st_size}
    (OUT/'diagnostic_receipt.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
