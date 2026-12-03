"""Synthetic-only 24-month risk-candidate selection for integration review."""
import math
from pathlib import Path
import sys
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'final_risk_prototype'))
from risk_calibration import CandidateResult, select, validate_months, fit_vol_q80_dated
from adaptive_account import simulate


def calibrate(daily, decisions, market, *, training_observations, training_end,
              validation_months, synthetic=False):
    """Select A/B/C using net monthly Sharpe, cash0 and fixed training q80.

    Synthetic integration aid only: caller must independently prove calendar,
    PIT data and fold boundaries. Produces no outer evaluation or model selection.
    """
    if synthetic is not True:raise ValueError('synthetic inputs only')
    months=tuple(validation_months)
    if not validate_months(months):raise ValueError('24 consecutive validation months required')
    data=daily.copy(); data['date']=pd.to_datetime(data.date)
    actual=tuple(sorted(data.date.dt.strftime('%Y-%m').unique()))
    if actual!=months:raise ValueError('daily coverage must contain exactly 24 requested months')
    first=data.date.min(); end=pd.Timestamp(training_end)
    if end>=first:raise ValueError('training must finish before validation')
    q80=fit_vol_q80_dated(tuple(training_observations),end.date().isoformat(),first.date().isoformat())
    # No candidate or validation outcome may change this training-only threshold.
    fixed_market={d:{**x,'q80':q80} for d,x in market.items()}
    results={}; snapshots={}
    for candidate in ('A','B','C'):
        run=simulate(data,decisions,fixed_market,candidate=candidate,synthetic=True)
        nav=run['nav'].set_index('date').nav
        month_end=nav.groupby(nav.index.to_period('M')).last()
        if tuple(str(x) for x in month_end.index)!=months:raise ValueError('missing monthly NAV')
        prior=pd.concat([pd.Series([100000.]),month_end.reset_index(drop=True)],ignore_index=True)
        returns=tuple(prior.pct_change().dropna().tolist())
        traded=float(run['trades'].notional.sum()) if not run['trades'].empty else 0.
        turnover=traded/float(nav.mean())
        if not math.isfinite(turnover):raise ValueError('invalid turnover')
        results[candidate]=CandidateResult(months,returns,turnover)
        snapshots[candidate]={'return_count':len(returns),'turnover':turnover,
                              'total_cost':float(run['nav'].cost.sum()),'end_nav':float(nav.iloc[-1])}
    winner,reason=select(results,months)
    return {'classification':'SYNTHETIC_ONLY','q80':q80,'selected':winner,'reason':reason,'candidates':snapshots}
