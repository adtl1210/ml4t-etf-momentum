"""NAV-to-NAV return conventions, independent of any account implementation."""
import numpy as np
import pandas as pd


def metrics(nav):
    values = pd.Series(nav, dtype=float).reset_index(drop=True)
    if len(values) < 2 or not np.isfinite(values).all() or (values <= 0).any():
        raise ValueError('need at least two finite positive NAV observations')
    ret = values.pct_change().dropna()
    sd = ret.std(ddof=1)
    return {'return_count':len(ret), 'cagr_252':float((values.iloc[-1]/values.iloc[0])**(252/len(ret))-1),
            'daily_sharpe_252_cash0':float(ret.mean()/sd*np.sqrt(252)) if sd > 0 else None}


def risk_returns(month_end_nav):
    v = pd.Series(month_end_nav, dtype=float)
    if len(v) != 25 or not np.isfinite(v).all() or (v <= 0).any():
        raise ValueError('risk validation requires 25 positive month-end NAVs')
    return tuple(v.pct_change().dropna())
