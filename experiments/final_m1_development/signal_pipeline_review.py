"""Review-stage annual signal pipeline; caller supplies all data in memory.

This module neither downloads data nor authorizes a holdout. Data vintage,
NYSE corporate-action units and source timestamps remain independent gates.
"""
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
import exchange_calendars as xcals
from annual_labels_kernel import completed_monthly_labels
from annual_refit_kernel import fit_fixed_candidate
from prospective_signal_kernel import targets_at_decision

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('_review_features', ROOT/'experiments/final_20261202/build_diagnostic.py')
diag=importlib.util.module_from_spec(spec)
spec.loader.exec_module(diag)


def prepare(panel, *, symbols):
    """Build fixed 2023/2024-12 annual fits and causal monthly signals.

    Returns only inputs for an account; does not simulate trades or compute
    performance. Features use the selected development algorithm. Actual data
    and vendor availability must be checked separately by the caller.
    """
    if len(symbols)!=20 or len(set(symbols))!=20 or not {'SPY','IWM'}.issubset(symbols):
        raise ValueError('invalid universe')
    data=panel.copy()
    data['date']=pd.to_datetime(data.date,errors='raise')
    if data.date.isna().any() or data.duplicated(['date','symbol']).any(): raise ValueError('invalid panel keys')
    data=data.sort_values(['symbol','date'],kind='stable').reset_index(drop=True)
    if data.date.max()!=pd.Timestamp('2025-12-31') or data.date.min()>pd.Timestamp('2006-01-03'):
        raise ValueError('unexpected evaluation bounds')
    if set(data.symbol)!=set(symbols) or not data.cash_rate.eq(0).all():raise ValueError('universe or cash contract')
    if not data['split'].eq(0).all(): raise ValueError('split basis requires separate review')
    if not np.isfinite(data[['open','close','volume','dividend','capital_gain']]).all().all():raise ValueError('nonfinite input')
    if not (data[['open','close','volume']]>0).all().all() or not (data[['dividend','capital_gain']]>=0).all().all():
        raise ValueError('invalid prices or distributions')
    all_days=pd.DatetimeIndex(sorted(data.date.unique()))
    cal=xcals.get_calendar('XNYS',start=str(all_days[0].date()),end='2025-12-31')
    expected=pd.DatetimeIndex(cal.sessions_in_range(all_days[0],all_days[-1])).tz_localize(None)
    if not expected.equals(all_days):raise ValueError('missing exchange session')
    if not data.groupby('date').symbol.nunique().eq(20).all():raise ValueError('incomplete daily cross section')
    data['ret_cc']=data.groupby('symbol',sort=False).apply(
        lambda g: (g.close+g.dividend+g.capital_gain)/g.close.shift(1)-1,
        include_groups=False).reset_index(level=0,drop=True).sort_index()
    data['dollar_volume']=data.close*data.volume
    data['adv20_shares']=data.groupby('symbol',sort=False).volume.transform(lambda s:s.rolling(20,min_periods=20).mean())
    data['liq63']=data.groupby('symbol',sort=False).dollar_volume.transform(lambda s:s.rolling(63,min_periods=63).median())
    features=diag.compute(data)
    dates=pd.DatetimeIndex(sorted(data.date.unique()))
    ends=pd.Series(dates,index=dates).groupby(dates.to_period('M')).max()
    month_set=set(ends)
    monthly=features[features.date.isin(month_set)]
    spy=data[data.symbol.eq('SPY')].set_index('date').sort_index()
    vol=spy.ret_cc.rolling(21,min_periods=21).std(ddof=1)*np.sqrt(252)
    tri=(1+spy.ret_cc.fillna(0)).cumprod()
    ma=tri.rolling(200,min_periods=200).mean()
    mom=tri/tri.shift(63)-1
    vol_month=vol[vol.index.isin(month_set)].rename('volatility').reset_index()
    models={};receipts={}
    for year,cut in ((2024,'2023-12-29'),(2025,'2024-12-31')):
        labels=completed_monthly_labels(data,decision_date=cut,symbols=symbols)
        merged=labels.merge(monthly,on=['date','symbol'],how='left',validate='one_to_one',indicator=True)
        if not merged['_merge'].eq('both').all():raise ValueError('missing historical features')
        models[year],receipts[year]=fit_fixed_candidate(merged.drop(columns='_merge'),vol_month,decision_date=cut,symbols=symbols,features=diag.FEATURES)
    decisions={}
    start=pd.Timestamp('2023-12-29');end=pd.Timestamp('2025-12-31')
    for day in ends[(ends>=start)&(ends<end)]:
        year=2024 if day<pd.Timestamp('2024-12-31') else 2025
        closing=cal.session_close(day)
        cross=monthly[monthly.date.eq(day)].merge(data.loc[data.date.eq(day),['date','symbol','liq63']],on=['date','symbol'],validate='one_to_one')
        cross=cross.rename(columns={'liq63':'liquidity63'}).copy()
        cross['available_at']=closing
        decisions[day]=targets_at_decision(cross,symbols=symbols,feature_columns=diag.FEATURES,decision_time=closing,predictor=models[year])
    selected_days=pd.DatetimeIndex(dates[(dates>=start)&(dates<=end)])
    market={day:{'vol':float(vol.loc[day]),
                 'q80':float(receipts[2024 if day<pd.Timestamp('2024-12-31') else 2025]['training_q80']),
                 'above_ma200':bool(tri.loc[day]>ma.loc[day]),'mom63_positive':bool(mom.loc[day]>0)} for day in selected_days}
    bars=data[data.date.between(start,end)].rename(columns={'symbol':'ticker'}).copy()
    bars['distribution']=bars.dividend+bars.capital_gain
    return {'daily':bars,'decisions':decisions,'market':market,'fits':receipts}
