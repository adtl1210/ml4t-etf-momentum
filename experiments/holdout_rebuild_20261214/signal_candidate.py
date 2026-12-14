"""2026 test-period signal preparation; no data downloads and no approval.

Caller provides data and a frozen candidate. This function is not a full runner.
Use only synthetic future observations until review and a real freeze are recorded.
"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import exchange_calendars as xcals
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/final_20261202'))
sys.path.insert(0,str(ROOT/'experiments/final_m1_development'))
from build_diagnostic import compute, FEATURES
from prospective_signal_kernel import targets_at_decision

START=pd.Timestamp('2025-12-31')
END=pd.Timestamp('2026-11-30')

def prepare(panel,*,symbols,model,q80):
    data=panel.copy();data['date']=pd.to_datetime(data.date,errors='raise')
    required={'date','symbol','open','close','volume','dividend','capital_gain','split','cash_rate'}
    if not required.issubset(data):raise ValueError('missing required fields')
    if data.date.isna().any() or data.date.max()!=END or data.date.min()>pd.Timestamp('2023-01-03'):
        raise ValueError('unexpected date bounds; future data forbidden')
    if len(symbols)!=20 or len(set(symbols))!=20 or not {'SPY','IWM'}.issubset(symbols):raise ValueError('invalid universe')
    if set(data.symbol)!=set(symbols) or data.duplicated(['date','symbol']).any() or not data.groupby('date').symbol.nunique().eq(20).all():raise ValueError('invalid cross-section')
    if not data.cash_rate.eq(0).all() or not data['split'].eq(0).all():raise ValueError('unreviewed cash or split')
    for k in ['open','close','volume','dividend','capital_gain']:
        if not np.isfinite(data[k].to_numpy(dtype=float)).all():raise ValueError('nonfinite '+k)
    if (data[['open','close','volume']]<=0).any().any() or (data[['dividend','capital_gain']]<0).any().any():raise ValueError('invalid values')
    days=pd.DatetimeIndex(sorted(data.date.unique()))
    cal=xcals.get_calendar('XNYS',start=str(days[0].date()),end=str(END.date()))
    expected=pd.DatetimeIndex(cal.sessions_in_range(days[0],END)).tz_localize(None)
    if not days.equals(expected):raise ValueError('missing exchange session')
    data=data.sort_values(['symbol','date'],kind='stable').reset_index(drop=True)
    data['ret_cc']=data.groupby('symbol',sort=False).apply(lambda g:(g.close+g.dividend+g.capital_gain)/g.close.shift(1)-1,include_groups=False).reset_index(level=0,drop=True).sort_index()
    data['dollar_volume']=data.close*data.volume
    data['adv20_shares']=data.groupby('symbol',sort=False).volume.transform(lambda s:s.rolling(20,min_periods=20).mean())
    data['liq63']=data.groupby('symbol',sort=False).dollar_volume.transform(lambda s:s.rolling(63,min_periods=63).median())
    feat=compute(data)
    ends=pd.Series(days,index=days).groupby(days.to_period('M')).max()
    feat=feat[feat.date.isin(set(ends))]
    spy=data[data.symbol.eq('SPY')].set_index('date').sort_index()
    vol=spy.ret_cc.rolling(21,min_periods=21).std(ddof=1)*np.sqrt(252)
    tri=(1+spy.ret_cc.fillna(0)).cumprod();ma=tri.rolling(200,min_periods=200).mean();mom=tri/tri.shift(63)-1
    if not np.isfinite(q80) or q80<0:raise ValueError('invalid frozen volatility threshold')
    model_decisions={};rule_decisions={};score_rows=[]
    for day in ends[(ends>=START)&(ends<END)]:
        cross=feat[feat.date.eq(day)].merge(data.loc[data.date.eq(day),['date','symbol','liq63']],on=['date','symbol'],validate='one_to_one')
        cross=cross.rename(columns={'liq63':'liquidity63'}).copy()
        close=cal.session_close(day);cross['available_at']=close
        model_decisions[day]=targets_at_decision(cross,symbols=symbols,feature_columns=FEATURES,decision_time=close,predictor=model)
        cross=cross.sort_values('symbol',kind='stable').copy()
        scores=np.asarray(model.predict(cross[FEATURES]),dtype=float)
        if scores.shape!=(20,) or not np.isfinite(scores).all():raise ValueError('invalid scores')
        for symbol,model_score,rule_score in zip(cross.symbol,scores,cross.mom_252_skip21):
            score_rows.append({'date':day,'symbol':symbol,'model_score':float(model_score),'rule_score':float(rule_score)})
        ranked=cross[(cross.mom_252_skip21>0)&(cross.liquidity63>=5_000_000)].sort_values(['mom_252_skip21','symbol'],ascending=[False,True],kind='stable').head(5)
        rule_decisions[day]={symbol:.2 for symbol in ranked.symbol}
    eval_days=days[(days>=START)&(days<=END)]
    market={d:{'vol':float(vol.loc[d]),'q80':float(q80),'above_ma200':bool(tri.loc[d]>ma.loc[d]),'mom63_positive':bool(mom.loc[d]>0)} for d in eval_days}
    bars=data[data.date.between(START,END)].rename(columns={'symbol':'ticker'}).copy();bars['distribution']=bars.dividend+bars.capital_gain
    return {'daily':bars,'model_decisions':model_decisions,'rule_decisions':rule_decisions,'market':market,'scores':pd.DataFrame(score_rows)}
