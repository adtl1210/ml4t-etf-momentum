"""Financial metrics for evaluation account, no data access or file writes."""
import numpy as np
import pandas as pd


def summarize(nav, trades):
    x=nav.copy()
    if not {'date','nav','gross','cost'}.issubset(x.columns) or len(x)<3:
        raise ValueError('incomplete NAV frame')
    x['date']=pd.to_datetime(x.date,errors='raise')
    if x.date.isna().any() or x.date.duplicated().any() or not x.date.is_monotonic_increasing:
        raise ValueError('invalid NAV dates')
    values=x.nav.to_numpy(dtype=float)
    gross=x.gross.to_numpy(dtype=float);cost=x.cost.to_numpy(dtype=float)
    if not np.isfinite(values).all() or (values<=0).any() or not np.isfinite(gross).all() or not np.isfinite(cost).all():
        raise ValueError('invalid NAV values')
    days=(x.date.iloc[-1]-x.date.iloc[0]).days
    if days<=0:raise ValueError('invalid duration')
    returns=values[1:]/values[:-1]-1
    sigma=returns.std(ddof=1)
    sharpe=float(returns.mean()/sigma*np.sqrt(252)) if sigma>0 else None
    peak=np.maximum.accumulate(values)
    if not trades.empty:
        if 'notional' not in trades or not np.isfinite(trades.notional.to_numpy(dtype=float)).all() or (trades.notional<0).any():
            raise ValueError('invalid trades')
        notional=float(trades.notional.sum())
    else:notional=0.
    return {'initial_nav':float(values[0]),'end_nav':float(values[-1]),
            'total_return':float(values[-1]/values[0]-1),
            'cagr_calendar_365_25':float((values[-1]/values[0])**(365.25/days)-1),
            'sharpe_daily_annualized_cash0':sharpe,
            'max_drawdown':float((1-values/peak).max()),'mean_gross':float(gross.mean()),
            'total_cost':float(cost.sum()),'traded_notional':notional,
            'turnover_notional_over_mean_daily_nav':float(notional/values.mean()),
            'trades':len(trades),'return_sessions':len(returns)}
