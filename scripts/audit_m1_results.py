"""Post-run timing/fee/label checks on saved v3 evidence; no model refits."""
from pathlib import Path
import sys,json
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from etfmom.dataset import monthly_dataset
from etfmom.features import FEATURES,compute_features
from etfmom.cv import split_fold
from etfmom.ledger import log_run
from run_m1 import account_metrics
from etfmom.backtest import MonthlyCashEngine,allocate
from etfmom.volatility_gate import exposure_multiplier
out=ROOT/'results/m1_v3';tables=out/'tables'
panel=pd.read_parquet(ROOT/'data/processed/panel.parquet');daily,month=monthly_dataset(panel)
checks=[]
for y in range(2013,2024):
    p=split_fold(month,y)
    for a,b in [('inner_train','inner_validation'),('final_fit','calibration'),('calibration','outer')]:
        assert p[a].label_end.max()<p[b].date.min()
checks.append('PASS33 nested label-end boundaries')
# Validate every monthly endpoint, rather than treating21 rows as21 sessions.
dates=pd.DatetimeIndex(sorted(panel.date.unique()))
for row in month.itertuples():
    assert row.entry_date==dates[dates.get_loc(row.date)+1]
    next_month_end=dates[dates.to_period('M')==row.entry_date.to_period('M')].max()
    assert row.label_end==dates[dates.get_loc(next_month_end)+1]
checks.append('PASS all monthly entry/exit endpoints, no2024 endpoint')
full=compute_features(panel)
for cutoff in ['2010-12-31','2015-12-31','2020-12-31']:
    prefix=compute_features(panel[panel.date<=cutoff])
    np.testing.assert_allclose(prefix[FEATURES],full.loc[full.date<=cutoff,FEATURES],equal_nan=True,atol=1e-12,rtol=1e-10)
checks.append('PASS3 real-data feature truncation tests')
# All base filled prices equal source opens and costs equal5bps.
manual=[]
for name in ['Rule','Ridge','LightGBM']:
    nav=pd.read_csv(out/f'{name}_kill_nav.csv',parse_dates=['date']);trades=pd.read_csv(out/f'{name}_kill_trades.csv',parse_dates=['date'])
    ref=panel.set_index(['date','symbol']).open
    expected=[ref.loc[(r.date,r.ticker)] for r in trades.itertuples()]
    np.testing.assert_allclose(trades.price,expected);np.testing.assert_allclose(trades.cost,trades.notional*.0005)
    np.testing.assert_allclose(nav.nav,nav.cash+nav.sale_receivables+nav.distribution_receivables+nav.position_value)
    assert nav.cash.min()>=-1e-7 and nav.risk_stage.diff().dropna().ge(0).all()
    assert not (trades.side.eq('BUY') & trades.date.isin(nav.loc[nav.risk_stage.ge(3),'date'])).any()
    for day,g in trades.groupby('date'):
        manual.append(dict(model=name,date=str(day.date()),orders=len(g),source_open_price_match=True,fee5bps_match=True))
        if len([x for x in manual if x['model']==name])==3:break
pd.DataFrame(manual).to_csv(tables/'manual_fill_checks.csv',index=False)
checks.append('PASS all base executed open prices/5bps/NAV identities and no buys in stage>=15%')
lag=pd.read_csv(tables/'monthly_ic.csv');lag.groupby('model')[['ic','lag1_ic']].mean().to_csv(tables/'lag1_signal_diagnostic.csv')
checks.append('Lag1 diagnostic recorded; it shifts prediction features without re-fitting models and is not a pass/fail leakage proof')
# Refine only the already-observed positive-to-negative Ridge absolute-cost bracket.
pred=pd.read_csv(tables/'predictions.csv',parse_dates=['date','entry_date','label_end']);g=pred[pred.model.eq('Ridge')];signals={}
for d,c in g.groupby('date'):
    scores={r.symbol:r.prediction for r in c.itertuples()};scale=exposure_multiplier(c.spy_rvol_21.iloc[0],c.threshold.iloc[0]);elig={r.symbol:r.prediction>0 and r.liquidity63>=5e6 for r in c.itertuples()}
    signals[pd.Timestamp(c.entry_date.iloc[0])]=allocate(scores,{r.symbol:r.rvol_63 for r in c.itertuples()},elig,scale=scale)
engine=MonthlyCashEngine(daily,pred.date.min(),pred.label_end.max());lo,hi=30.,50.;evaluations=[]
for _ in range(8):
    mid=(lo+hi)/2;value=account_metrics(engine.run(signals,per_leg_bps=mid))['cagr'];evaluations.append(dict(bps=mid,cagr=value))
    if value>0:lo=mid
    else:hi=mid
pd.DataFrame(evaluations).to_csv(tables/'ridge_break_even_replays.csv',index=False)
(out/'audit.json').write_text(json.dumps({'checks':checks,'ridge_absolute_break_even_bracket_bps':[lo,hi],'note':'A sign-change bracket, not a differentiable/unique root guarantee; costs can change cash and risk paths','holdout_accessed':False},indent=2)+'\n')
(ROOT/'results/leakage_checks_M1.md').write_text('# M1 timing audit —30 October2026\n\n'+'\n'.join('- '+s for s in checks)+'\n\nRaw/payable vintage unresolved. Lag1 differences alone do not prove or disprove leakage. Training-frozen gate is applied at next-open; stops use previous-close NAV. Universe selected in2026 remains an explicit PIT failure. Holdout remains sealed.\n')
log_run('audit','timing_and_cost_root','All monthly endpoints,33purges,3prefix tests,all fills and8Ridge cost replays',notes='No new model search; root is measurement, not strategy selection')
print('\n'.join(checks));print('Ridge absolute-cost bracket',lo,hi)
