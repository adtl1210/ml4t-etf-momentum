"""Monthly scheduled-open label; rejects cash interest and holdout endpoints."""
import numpy as np
import pandas as pd

def compute_labels(panel):
    if panel.date.max()>=pd.Timestamp('2024-01-01'):
        raise ValueError('Holdout input refused by development labels')
    if 'cash_rate' in panel and not panel.cash_rate.eq(0).all():
        raise ValueError('Contract cash0; nonzero or missing cash rate refused')
    if panel.duplicated(['date','symbol']).any():raise ValueError('Duplicate daily row')
    dates=pd.DatetimeIndex(sorted(panel.date.unique()))
    ends=pd.Series(dates,index=dates).groupby(dates.to_period('M')).max().tolist()
    result=[]
    for decision,next_decision in zip(ends[:-1],ends[1:]):
        i=dates.get_indexer([decision])[0]+1;j=dates.get_indexer([next_decision])[0]+1
        if j>=len(dates):continue
        entry,exit=dates[i],dates[j]
        for symbol,g in panel.groupby('symbol'):
            g=g.set_index('date');dist=g.dividend+g.get('capital_gain',0)
            value=(g.loc[exit,'open']+dist.loc[(g.index>entry)&(g.index<=exit)].sum())/g.loc[entry,'open']-1
            if not np.isfinite(value):raise ValueError('Incomplete label window')
            result.append(dict(date=decision,symbol=symbol,entry_date=entry,label_end=exit,target=float(value),cash_return=0.))
    return pd.DataFrame(result).sort_values(['date','symbol']).reset_index(drop=True)
