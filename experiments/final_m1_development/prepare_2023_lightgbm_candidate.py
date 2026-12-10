"""Prepare a review-only 2023-12-29 signal; explicitly rejects 2024+ prices.

This is not a holdout runner, not a freeze, and not investment advice. All inputs
must match the development review lock. No network or market-data download.
"""
import argparse
import importlib.metadata
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import exchange_calendars as xcals
from sklearn.metrics import mean_squared_error

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src'))
sys.path.insert(0, str(ROOT/'experiments'/'final_risk_prototype'))
from cv_time_v2 import before, contiguous
from locked_development_run import INPUTS, digest, validate
from nested_account import simulate
from risk_calibration import CandidateResult, select, score
from time_metrics_v2 import risk_returns

DECISION = pd.Timestamp('2023-12-29')


def split_asof(data, decision):
    if decision != DECISION or (data.label_end >= pd.Timestamp('2024-01-01')).any():
        raise ValueError('development-only 2023 cutoff required')
    available = before(data, decision)
    risk_dates = sorted(available.date.unique())[-25:]
    contiguous(risk_dates, 25)
    risk = available[available.date.isin(risk_dates)].copy()
    risk_fit = before(available, risk.date.min())
    tune_dates = sorted(risk_fit.date.unique())[-24:]
    contiguous(tune_dates, 24)
    tune = risk_fit[risk_fit.date.isin(tune_dates)].copy()
    train = before(risk_fit, tune.date.min())
    if train.date.nunique() < 24:
        raise ValueError('insufficient training months')
    if train.label_end.max() >= tune.date.min() or risk_fit.label_end.max() >= risk.date.min():
        raise ValueError('training label overlaps later decision period')
    return {'train':train, 'tune':tune, 'risk_fit':risk_fit, 'risk':risk, 'final_fit':available}


def opening_multiplier(observed_vol, q80):
    """Vol gate for a fresh account (zero drawdown); no fill is implied."""
    if not np.isfinite(observed_vol) or not np.isfinite(q80) or min(observed_vol,q80)<0:
        raise ValueError('invalid volatility inputs')
    return 0.5 if observed_vol > q80 else 1.0


def main():
    from etfmom.labels import compute_labels
    from fit_development_models_v2 import make_model
    parser = argparse.ArgumentParser()
    parser.add_argument('--setup', required=True, type=Path)
    parser.add_argument('--lock', required=True, type=Path)
    for role in INPUTS:
        parser.add_argument('--'+role.replace('_','-'), required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    a = parser.parse_args()
    if a.output.exists(): raise FileExistsError('preserve prior preparation')
    lock = json.loads(a.lock.read_text())
    inputs = {role:getattr(a, role) for role in INPUTS}
    validate(a.setup, lock, inputs)
    a.output.mkdir(parents=True)
    plan = {'created_utc':datetime.now(timezone.utc).isoformat(),
            'classification':'POST_OBSERVATION_CANDIDATE_NOT_FROZEN',
            'holdout_used':False,'decision_date':str(DECISION.date()),
            'objective':'review-only LightGBM preparation; no 2024+ data or trades',
            'setup_sha256':digest(a.setup),'lock_sha256':digest(a.lock),
            'script_sha256':digest(Path(__file__)),
            'environment':{'python':sys.version,'platform':platform.platform(),
                           'numpy':np.__version__,'pandas':pd.__version__,
                           'lightgbm':importlib.metadata.version('lightgbm'),
                           'scikit_learn':importlib.metadata.version('scikit-learn'),
                           'exchange_calendars':importlib.metadata.version('exchange-calendars')},
            'known_limits':['Retrospective Yahoo snapshot not PIT certified',
                            'Selection after prior development outcomes',
                            'Cross-platform LightGBM discrepancy unresolved',
                            'No approved holdout engine or freeze']}
    (a.output/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    panel = pd.read_parquet(a.panel)
    features = pd.read_parquet(a.features)
    for x in (panel,features):
        if x.empty or x.date.isna().any() or x.date.max() > DECISION or x.duplicated(['date','symbol']).any():
            raise ValueError('invalid data or post-2023 observation')
    names = sorted(panel.symbol.unique())
    if len(names)!=20 or set(features.symbol)!=set(names) or panel.date.max()!=DECISION:
        raise ValueError('unexpected universe or cutoff')
    if not panel.cash_rate.eq(0).all(): raise ValueError('cash0 contract violated')
    cal=xcals.get_calendar('XNYS',start='2006-01-01',end='2023-12-31')
    sessions=pd.DatetimeIndex(cal.sessions_in_range('2006-01-03',DECISION)).tz_localize(None)
    for symbol,group in panel.groupby('symbol'):
        if not pd.DatetimeIndex(group.sort_values('date').date).equals(sessions):
            raise ValueError('incomplete historical sessions for '+symbol)
    columns = [c for c in features if c not in ('date','symbol')]
    if len(columns)!=20: raise ValueError('expected 20 feature columns')
    panel = panel.sort_values(['symbol','date'],kind='stable').copy()
    panel['adv20_shares'] = panel.groupby('symbol').volume.transform(lambda s:s.rolling(20,min_periods=20).mean())
    panel['liq63'] = panel.groupby('symbol').dollar_volume.transform(lambda s:s.rolling(63,min_periods=63).median())
    data = compute_labels(panel).merge(features,on=['date','symbol'],how='left',validate='one_to_one',indicator=True)
    if not data['_merge'].eq('both').all(): raise ValueError('missing historical feature rows')
    data = data.drop(columns='_merge').merge(panel[['date','symbol','liq63']],on=['date','symbol'],validate='one_to_one')
    data = data.replace([np.inf,-np.inf],np.nan).sort_values(['date','symbol'],kind='stable')
    blocks = split_asof(data,DECISION)
    train,tune,risk_fit,risk,final_fit = (blocks[x] for x in ('train','tune','risk_fit','risk','final_fit'))
    trials=[]
    for parameter in (20,60):
        model=make_model('LightGBM',parameter)
        model.fit(train[columns],train.target)
        trials.append({'parameter':parameter,'rmse':float(np.sqrt(mean_squared_error(tune.target,model.predict(tune[columns]))))})
    chosen=min(trials,key=lambda x:(x['rmse'],x['parameter']))['parameter']
    risk_model=make_model('LightGBM',chosen)
    risk_model.fit(risk_fit[columns],risk_fit.target)
    risk=risk.copy();risk['prediction']=risk_model.predict(risk[columns])
    spy=panel[panel.symbol.eq('SPY')].set_index('date').sort_index()
    spy['vol21']=spy.ret_cc.rolling(21,min_periods=21).std(ddof=1)*np.sqrt(252)
    tri=(1+spy.ret_cc.fillna(0)).cumprod()
    spy['ma200']=tri.rolling(200,min_periods=200).mean()
    spy['mom63']=tri/tri.shift(63)-1
    spy['above']=tri>spy.ma200
    monthvol=spy.groupby(spy.index.to_period('M')).tail(1).vol21
    first_valid=monthvol.first_valid_index()
    def q80(block):
        obs=monthvol[monthvol.index.to_series().between(max(block.date.min(),first_valid),block.date.max())]
        if len(obs)<24 or obs.isna().any(): raise ValueError('invalid volatility training window')
        return float(obs.quantile(.8,interpolation='linear'))
    qrisk=q80(risk_fit); qfinal=q80(final_fit)
    decisions={}
    for day,group in risk.groupby('date',sort=True):
        if not np.isfinite(group[['prediction','liq63']]).all().all(): raise ValueError('risk signals missing')
        eligible=group[(group.prediction>0)&(group.liq63>=5_000_000)].sort_values(['prediction','symbol'],ascending=[False,True],kind='stable').head(5)
        decisions[pd.Timestamp(day)]={str(s):.2 for s in eligible.symbol}
    start,end=min(decisions),max(decisions)
    dates=pd.DatetimeIndex(sorted(panel.loc[panel.date.between(start,end),'date'].unique()))
    daily=panel[panel.date.between(start,end)].rename(columns={'symbol':'ticker'}).copy()
    daily['distribution']=daily.dividend+daily.capital_gain
    market={day:{'vol':float(spy.loc[day,'vol21']),'q80':qrisk,'above_ma200':bool(spy.loc[day,'above']),
                 'mom63_positive':bool(spy.loc[day,'mom63']>0)} for day in dates}
    month_names=tuple(str(x) for x in pd.period_range(start.to_period('M')+1,end.to_period('M'),freq='M'))
    if len(month_names)!=24:raise ValueError('need 24 real monthly returns')
    candidates={};summary={}
    for candidate in ('A','B','C'):
        sim=simulate(daily,decisions,market,candidate=candidate,development=True)
        nav=sim['nav'].set_index('date').nav
        monthly=nav.groupby(nav.index.to_period('M')).last()
        if len(monthly)!=25 or tuple(str(x) for x in monthly.index[1:])!=month_names:
            raise ValueError('risk NAV calendar mismatch')
        turnover=(float(sim['trades'].notional.sum()) if not sim['trades'].empty else 0.)/float(nav.mean())
        candidates[candidate]=CandidateResult(month_names,risk_returns(monthly),turnover)
        summary[candidate]={'sharpe':score(candidates[candidate],month_names),'turnover':turnover}
    selected,reason=select(candidates,month_names)
    final_model=make_model('LightGBM',chosen)
    final_model.fit(final_fit[columns],final_fit.target)
    last=features[features.date.eq(DECISION)].merge(panel[['date','symbol','liq63']],on=['date','symbol'],validate='one_to_one')
    if set(last.symbol)!=set(names) or not np.isfinite(last.liq63).all():raise ValueError('incomplete final feature cross section')
    last=last.sort_values('symbol',kind='stable').copy()
    if not np.isfinite(last[columns]).all().all():raise ValueError('final decision features must be complete')
    last['prediction']=final_model.predict(last[columns])
    if not np.isfinite(last.prediction).all():raise ValueError('invalid final prediction')
    last['eligible']=(last.prediction>0)&(last.liq63>=5_000_000)
    ranked=last[last.eligible].sort_values(['prediction','symbol'],ascending=[False,True],kind='stable').head(5)
    multiplier=opening_multiplier(float(spy.loc[DECISION,'vol21']),qfinal)
    last['unscaled_target_weight']=last.symbol.isin(ranked.symbol).astype(float)*.2
    last['initial_target_after_vol_gate']=last.unscaled_target_weight*multiplier
    last[['date','symbol','prediction','liq63','eligible','unscaled_target_weight','initial_target_after_vol_gate']].to_csv(a.output/'candidate_signal_20231229.csv',index=False,float_format='%.17g')
    final_model.booster_.save_model(str(a.output/'lightgbm_candidate.txt'))
    report={'classification':plan['classification'],'holdout_used':False,'decision_date':str(DECISION.date()),
            'training_last_decision':str(final_fit.date.max().date()),'training_last_label_end':str(final_fit.label_end.max().date()),
            'model_tune_first':str(tune.date.min().date()),'model_tune_last':str(tune.date.max().date()),
            'model_train_last_label_end':str(train.label_end.max().date()),'model_trials':trials,'selected_parameter':chosen,
            'risk_fit_last_label_end':str(risk_fit.label_end.max().date()),'risk_first_mark':str(start.date()),'risk_last_mark':str(end.date()),
            'risk_return_months':len(month_names),'risk_results':summary,'risk_candidate':selected,'risk_selection_reason':reason,
            'final_training_q80':qfinal,'risk_training_q80':qrisk,'selected_etfs':ranked.symbol.tolist(),
            'decision_spy_vol21':float(spy.loc[DECISION,'vol21']),'opening_vol_multiplier':multiplier,
            'unscaled_target_cash_weight':1-.2*len(ranked),
            'initial_target_cash_weight_after_vol_gate':1-.2*len(ranked)*multiplier,
            'target_note':'target at decision only; actual execution, fills and fees unknown', 'features':columns,
            'outputs':{n:digest(a.output/n) for n in ['plan.json','candidate_signal_20231229.csv','lightgbm_candidate.txt']},
            'limitations':plan['known_limits']}
    (a.output/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Prepared 2023 candidate; 2024+ data not read; holdout not opened.')


if __name__=='__main__': main()
