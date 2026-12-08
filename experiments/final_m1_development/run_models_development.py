"""Post-observation model/TSMOM + candidate A diagnostic, not holdout or final."""
import argparse, hashlib, json, platform, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
import exchange_calendars as xcals
from development_account import simulate


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
 p=argparse.ArgumentParser()
 for key in ('panel','decision-targets','decision-summary','decision-receipt','folds','output'):
  p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--strategy',choices=['TSMOM_full252','Ridge','LightGBM'],required=True)
 a=p.parse_args()
 if a.output.exists():raise FileExistsError('refusing to overwrite existing run')
 r=json.loads(a.decision_receipt.read_text())
 if sha(a.panel)!=r['input_hashes'][a.panel.name] or sha(a.decision_targets)!=r['decisions_sha256'] or sha(a.decision_summary)!=r['summary_sha256']:
  raise ValueError('input differs from decision receipt')
 # Commit the plan before reading inputs, evaluating accounts, or producing results.
 a.output.mkdir(parents=True)
 plan={'created_utc':datetime.now(timezone.utc).isoformat(),'classification':'POST_OBSERVATION_EXPLORATORY_NOT_FROZEN',
       'candidate':'A, fixed 5/10/15 thresholds plus recovery and hard 20% stop',
       'strategy':a.strategy,'start':'2013-01-31 close; first order next open',
       'end':'2023-11-30 close; no forced liquidation','fee_bps_per_side':5,'cash_rate':0,
       'vol_warmup_policy':'exclude initial months before first valid 21-session volatility; any later missing training vol fails',
       'dividends':'all gross claims restricted from buying power','initial_nav':100000,
       'holdout':'reject 2024+; no holdout input/evaluation',
       'inputs':{str(x.name):sha(x) for x in [a.panel,a.decision_targets,a.decision_summary,a.decision_receipt,a.folds]},
       'code_sha256':{Path(__file__).name:sha(Path(__file__)), 'development_account.py':sha(Path(__file__).with_name('development_account.py'))},
       'known_limitations':['Prior development results observed','User decisions and M3 review not a final freeze',
       '20-ETF Yahoo snapshot retrospective and not PIT certified','candidate A fixed, no A/B/C optimization',
       'prototype implementation not accepted or independently reproduced','gross distributions held outside buying power',
       'not directly comparable to other periods or accounting conventions']}
 (a.output/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 panel=pd.read_parquet(a.panel);targets=pd.read_csv(a.decision_targets,parse_dates=['date']);summary=pd.read_csv(a.decision_summary,parse_dates=['date'])
 folds=pd.read_csv(a.folds,parse_dates=['final_fit_start','final_fit_end','outer_start'])
 if panel.empty or panel.date.max()>=pd.Timestamp('2024-01-01') or not panel.cash_rate.eq(0).all():raise ValueError('invalid or holdout panel')
 if targets.date.max()>=pd.Timestamp('2024-01-01') or summary.date.max()>=pd.Timestamp('2024-01-01'):raise ValueError('holdout decision input')
 if panel.duplicated(['date','symbol']).any() or summary.duplicated(['date','strategy']).any():raise ValueError('duplicate inputs')
 names=sorted(panel.symbol.unique());rule=summary[summary.strategy.eq(a.strategy)].sort_values('date')
 if len(names)!=20 or len(rule)!=130 or rule.date.min()!=pd.Timestamp('2013-01-31'):raise ValueError('unexpected candidate or decision history')
 final=pd.Timestamp('2023-11-30');start=rule.date.min()
 cal=xcals.get_calendar('XNYS',start='2013-01-01',end='2023-12-31')
 sessions=pd.DatetimeIndex(cal.sessions_in_range(start,final)).tz_localize(None)
 available=pd.DatetimeIndex(sorted(panel.loc[panel.date.between(start,final),'date'].unique()))
 if not available.equals(sessions):raise ValueError('session coverage mismatch')
 spy=panel[panel.symbol.eq('SPY')].sort_values('date').set_index('date').copy()
 spy['vol21']=spy.ret_cc.rolling(21,min_periods=21).std(ddof=1)*np.sqrt(252)
 tri=(1+spy.ret_cc.fillna(0)).cumprod(); spy['ma200']=tri.rolling(200,min_periods=200).mean()
 spy['above']=tri>spy['ma200'];spy['mom63']=tri/tri.shift(63)-1
 if spy.loc[sessions,['vol21','ma200','mom63']].isna().any().any():raise ValueError('missing decision market inputs')
 month_end=spy.groupby(spy.index.to_period('M')).tail(1)
 first_valid_vol=month_end.vol21.first_valid_index()
 if first_valid_vol is None:raise ValueError('no valid volatility warm-up')
 thresholds={}; provenance=[]
 for f in folds.itertuples():
  if f.year not in range(2013,2024):continue
  training_start=max(f.final_fit_start,first_valid_vol)
  training=month_end.loc[month_end.index.to_series().between(training_start,f.final_fit_end),'vol21']
  if len(training)<24 or training.isna().any() or f.final_fit_end>=f.outer_start:raise ValueError('invalid training threshold inputs')
  thresholds[f.year]=float(training.quantile(.8,interpolation='linear'))
  provenance.append({'year':f.year,'train_start':str(training_start.date()),'train_end':str(f.final_fit_end.date()),
                     'observation_count':len(training),'q80':thresholds[f.year]})
 if set(thresholds)!=set(range(2013,2024)):raise ValueError('missing year threshold')
 market={d:{'vol':float(spy.loc[d,'vol21']),'q80':thresholds[d.year],
            'above_ma200':bool(spy.loc[d,'above']),'mom63_positive':bool(spy.loc[d,'mom63']>0)} for d in sessions}
 selected=targets[targets.strategy.eq(a.strategy)]
 decisions={}
 for row in rule.itertuples(index=False):
  subset=selected[selected.date.eq(row.date)]
  if len(subset)!=row.selected_count or subset.symbol.duplicated().any():raise ValueError('target summary mismatch')
  decisions[pd.Timestamp(row.date)]={x.symbol:float(x.target_weight) for x in subset.itertuples()}
 data=panel.sort_values(['symbol','date']).copy()
 data['adv20_shares']=data.groupby('symbol').volume.transform(lambda x:x.rolling(20,min_periods=20).mean())
 data=data[data.date.between(start,final)].rename(columns={'symbol':'ticker'}).copy()
 data['distribution']=data.dividend+data.capital_gain
 out=simulate(data,decisions,market,candidate='A',development=True)
 for kind in ('nav','trades'):out[kind].to_csv(a.output/(kind+'.csv'),index=False,float_format='%.17g')
 (a.output/'events.json').write_text(json.dumps(out['events'],default=str,indent=2)+'\n')
 (a.output/'thresholds.json').write_text(json.dumps(provenance,indent=2)+'\n')
 nav=out['nav'];returns=pd.concat([pd.Series([100000.]),nav.nav.reset_index(drop=True)],ignore_index=True).pct_change().dropna()
 metrics={'sessions':len(nav),'start_date':str(nav.date.iloc[0].date()),'end_date':str(nav.date.iloc[-1].date()),
          'end_nav':float(nav.nav.iloc[-1]),'cagr_252':float((nav.nav.iloc[-1]/100000.)**(252/len(nav))-1),
          'daily_sharpe_252_cash0':float(returns.mean()/returns.std(ddof=1)*np.sqrt(252)),
          'max_drawdown':float((1-nav.nav/nav.nav.cummax().clip(lower=100000.)).max()),
          'mean_gross':float(nav.gross.mean()),'total_cost':float(nav.cost.sum()),'trades':len(out['trades']),
          'final_dividend_claim':float(nav.dividend_claim.iloc[-1])}
 if not all(np.isfinite(v) for k,v in metrics.items() if isinstance(v,float)):raise ValueError('invalid metrics')
 receipt={'created_utc':datetime.now(timezone.utc).isoformat(),'classification':plan['classification'],
          'holdout_used':False,'selected_for_holdout':False,'metrics':metrics,'limitations':plan['known_limitations'],
          'outputs':{f:sha(a.output/f) for f in ['plan.json','nav.csv','trades.csv','events.json','thresholds.json']}}
 (a.output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
