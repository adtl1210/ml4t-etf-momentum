"""Chronology helpers for a proposed annual refit; no file or market-data I/O.

This is a review prototype, not an authorized holdout runner. The caller must
verify actual exchange sessions, data provenance, source vintages and strategy
state. All model/risk choices are fixed; no performance-based retuning here.
"""
import numpy as np
import pandas as pd


def training_rows(frame, decision_date, expected_symbols, min_months=24):
    cutoff=pd.Timestamp(decision_date)
    if cutoff not in (pd.Timestamp('2023-12-29'),pd.Timestamp('2024-12-31')):
        raise ValueError('unsupported annual decision cutoff')
    if len(expected_symbols)!=20 or len(set(expected_symbols))!=20:
        raise ValueError('expected fixed 20-symbol universe')
    required={'date','entry_date','label_end','symbol','target'}
    if not required.issubset(frame.columns):raise ValueError('missing label columns')
    x=frame.copy()
    for col in ('date','entry_date','label_end'):
        x[col]=pd.to_datetime(x[col],errors='raise')
        if x[col].dt.tz is not None:raise ValueError('date-only fields must be timezone naive')
    if x.date.isna().any() or x.symbol.isna().any() or x.duplicated(['date','symbol']).any():
        raise ValueError('invalid or duplicate decision rows')
    if set(x.symbol)!=set(expected_symbols):raise ValueError('unexpected universe')
    eligible=x[(x.date<cutoff)&(x.label_end<cutoff)].copy()
    if eligible.empty or eligible.entry_date.isna().any() or eligible.target.isna().any():
        raise ValueError('missing completed label values')
    if not ((eligible.date<eligible.entry_date)&(eligible.entry_date<eligible.label_end)).all():
        raise ValueError('invalid decision/entry/exit ordering')
    if not np.isfinite(eligible.target.to_numpy(dtype=float)).all():raise ValueError('invalid target')
    counts=eligible.groupby('symbol').date.nunique().reindex(expected_symbols,fill_value=0)
    if (counts<min_months).any():raise ValueError('insufficient completed labels')
    return eligible.sort_values(['date','symbol'],kind='stable').reset_index(drop=True)


def training_q80(monthly_vol, eligible, decision_date, min_months=24):
    cutoff=pd.Timestamp(decision_date)
    if not {'date','volatility'}.issubset(monthly_vol.columns):raise ValueError('missing volatility fields')
    x=monthly_vol.copy();x['date']=pd.to_datetime(x.date,errors='raise')
    if x.date.isna().any() or x.date.duplicated().any() or x.date.dt.tz is not None:
        raise ValueError('duplicate or invalid month-end dates')
    training_dates=pd.DatetimeIndex(sorted(eligible.date.unique()))
    if training_dates.empty or training_dates.max()>=cutoff:
        raise ValueError('invalid eligible training dates')
    x=x[x.date.isin(training_dates)].sort_values('date')
    values=pd.to_numeric(x.volatility,errors='coerce')
    first=values.first_valid_index()
    if first is None:raise ValueError('no valid volatility training data')
    first_pos=values.index.get_loc(first)
    valid=x.iloc[first_pos:]
    vals=pd.to_numeric(valid.volatility,errors='coerce')
    expected=training_dates[training_dates>=valid.date.iloc[0]]
    if not pd.DatetimeIndex(valid.date).equals(expected) or len(vals)<min_months or not np.isfinite(vals).all() or (vals<0).any():
        raise ValueError('missing or invalid training volatility')
    return float(vals.quantile(.8,interpolation='linear'))
