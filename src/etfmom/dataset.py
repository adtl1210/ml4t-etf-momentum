"""Adapt M2 panel and features to accepted monthly M1 contract."""
from pathlib import Path
import pandas as pd,numpy as np
from .features import FEATURES,compute_features
from .labels import compute_labels

def monthly_dataset(panel):
    if not panel.cash_rate.eq(0).all():raise ValueError('cash0 required')
    if panel.is_missing.any():raise ValueError('Missing sessions need quarantine, not fill')
    daily=panel.copy()
    daily['adv20_shares']=daily.groupby('symbol').volume.transform(lambda s:s.rolling(20).mean())
    daily['liquidity63']=daily.groupby('symbol').dollar_volume.transform(lambda s:s.rolling(63).median())
    feature=compute_features(daily)
    month=compute_labels(daily).merge(feature,on=['date','symbol'],validate='one_to_one')
    month=month.merge(daily[['date','symbol','liquidity63']],on=['date','symbol'],validate='one_to_one')
    month=month.loc[np.isfinite(month[FEATURES]).all(axis=1)].reset_index(drop=True)
    if not month.groupby('date').size().eq(5).all():raise ValueError('Incomplete monthly universe')
    daily['ticker']=daily.symbol;daily['distribution']=daily.dividend+daily.capital_gain
    return daily,month
