"""Post-observation nested development experiment; never accepts holdout inputs."""
import argparse,hashlib,json,sys
from datetime import datetime,timezone
from pathlib import Path
import numpy as np,pandas as pd
import exchange_calendars as xcals
from sklearn.metrics import mean_squared_error
from nested_account import simulate
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT/'experiments'/'final_risk_prototype'))
from etfmom.labels import compute_labels
from etfmom.cv import split_fold
from risk_calibration import CandidateResult,select,score
from fit_development_models import make_model


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser()
 for name in ('panel','features','targets','summary','decision-receipt','model-receipt','output'):
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--strategy',choices=['Rule_skip21','TSMOM_full252','Ridge','LightGBM'],required=True)
 a=p.parse_args()
 if a.output.exists():raise FileExistsError('existing run; preserve prior evidence')
 dr=json.loads(a.decision_receipt.read_text());mr=json.loads(a.model_receipt.read_text())
 if sha(a.panel)!=dr['input_hashes'][a.panel.name] or sha(a.features)!=dr['input_hashes'][a.features.name] or sha(a.targets)!=dr['decisions_sha256'] or sha(a.summary)!=dr['summary_sha256'] or sha(a.model_receipt)!=dr['prediction_receipt_hash']:
  raise ValueError('input receipt/hash mismatch')
 if mr.get('holdout_used') is not False:raise ValueError('model receipt invalid')
 a.output.mkdir(parents=True)
 plan={'created_utc':datetime.now(timezone.utc).isoformat(),'classification':'POST_OBSERVATION_EXPLORATORY_NOT_FROZEN',
       'strategy':a.strategy,'holdout_used':False,'selection':'A/B/C on 24 prior validation months by net monthly Sharpe, tie turnover then A/B/C; fallback A',
       'inner_account':'separate fresh 100k account per candidate; first validation month cash until first month-end signal',
       'outer_account':'one continuous account 2013-01-31 to 2023-11-30; annual candidate and training q80 switch; no reset',
       'cash_rate':0,'fee_bps_per_side':5,'dividends':'all claims restricted from buying power',
       'model_validation':'Ridge/LightGBM selected parameter from same inner validation; refit on inner_train to produce risk-calibration signals; outer predictions from recorded prior run',
       'inputs':{x.name:sha(x) for x in [a.panel,a.features,a.targets,a.summary,a.decision_receipt,a.model_receipt]},
       'code_sha256':{x.name:sha(x) for x in [Path(__file__),Path(__file__).with_name('nested_account.py'),Path(__file__).with_name('fit_development_models.py')]},
       'limitations':['All choices follow previously observed development results','Not a frozen or untouched evaluation',
       'Yahoo vendor units and PIT not certified; retrospective 20-ETF universe','Model and risk selection share inner validation',
       'M3 must review recovery semantics, state transitions, broker settlement and accounting',
       'Prior LightGBM cross-platform reproducibility unresolved','No independent rerun or holdout']}
 (a.output/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 panel=pd.read_parquet(a.panel); features=pd.read_parquet(a.features)
 targets=pd.read_csv(a.targets,parse_dates=['date']);summary=pd.read_csv(a.summary,parse_dates=['date'])
 for frame in (panel,features,targets,summary):
  if frame.empty or frame.date.isna().any() or frame.date.max()>=pd.Timestamp('2024-01-01'):raise ValueError('empty/holdout input')
 if not panel.cash_rate.eq(0).all() or panel.duplicated(['date','symbol']).any() or features.duplicated(['date','symbol']).any():raise ValueError('panel contract')
 names=set(panel.symbol);cols=[c for c in features if c not in ('date','symbol')]
 if len(names)!=20 or set(features.symbol)!=names or len(cols)!=20:raise ValueError('expected 20 ETF/feature candidates')
 panel=panel.sort_values(['symbol','date'],kind='stable').copy()
 panel['adv20_shares']=panel.groupby('symbol').volume.transform(lambda s:s.rolling(20,min_periods=20).mean())
 panel['liq63']=panel.groupby('symbol').dollar_volume.transform(lambda s:s.rolling(63,min_periods=63).median())
 data=compute_labels(panel).merge(features,on=['date','symbol'],how='left',validate='one_to_one',indicator=True)
 if not data['_merge'].eq('both').all():raise ValueError('missing feature rows')
 data=data.drop(columns='_merge').merge(panel[['date','symbol','liq63']],on=['date','symbol'],validate='one_to_one')
 data=data.replace([np.inf,-np.inf],np.nan).sort_values(['date','symbol'],kind='stable')
 spy=panel[panel.symbol.eq('SPY')].set_index('date').sort_index()
 spy['vol21']=spy.ret_cc.rolling(21,min_periods=21).std(ddof=1)*np.sqrt(252)
 tri=(1+spy.ret_cc.fillna(0)).cumprod();spy['ma200']=tri.rolling(200,min_periods=200).mean();spy['mom63']=tri/tri.shift(63)-1
 spy['above']=tri>spy.ma200
 monthvol=spy.groupby(spy.index.to_period('M')).tail(1).vol21
 if not monthvol.index.is_unique:raise ValueError('duplicate month-end volatility')
 firstvalid=monthvol.first_valid_index()
 if firstvalid is None:raise ValueError('no valid training volatility')
 def fitted_threshold(block):
  start=max(block.date.min(),firstvalid);end=block.date.max()
  obs=monthvol[monthvol.index.to_series().between(start,end)]
  if len(obs)<24 or obs.isna().any():raise ValueError('insufficient or missing training volatility')
  return float(obs.quantile(.8,interpolation='linear')),len(obs),str(start.date()),str(end.date())
 def daily_inputs(start,end,q):
  dates=pd.DatetimeIndex(sorted(panel.loc[panel.date.between(start,end),'date'].unique()))
  cal=xcals.get_calendar('XNYS',start='2006-01-01',end='2023-12-31')
  wanted=pd.DatetimeIndex(cal.sessions_in_range(start,end)).tz_localize(None)
  if not dates.equals(wanted):raise ValueError('XNYS session coverage incomplete')
  sub=panel[panel.date.between(start,end)].rename(columns={'symbol':'ticker'}).copy();sub['distribution']=sub.dividend+sub.capital_gain
  market={d:{'vol':float(spy.loc[d,'vol21']),'q80':q,'above_ma200':bool(spy.loc[d,'above']),
             'mom63_positive':bool(spy.loc[d,'mom63']>0)} for d in dates}
  return dates,sub,market
 def build_inner_decisions(val,year):
  v=val.copy()
  if a.strategy in ('Ridge','LightGBM'):
   trials=[x for x in mr['trials'] if x['year']==year and x['model']==a.strategy]
   if len(trials)!=1:raise ValueError('model trial selection missing')
   return trials[0]['selected']
  return None
 selected_by_year={};outer_q={};history=[]
 for year in range(2013,2024):
  b=split_fold(data,year); val=b['inner_validation'].copy();train=b['inner_train'];fit=b['final_fit']; outer=b['outer']
  if val.date.nunique()!=24 or train.label_end.max()>=val.date.min() or fit.label_end.max()>=outer.date.min():raise ValueError('fold chronology')
  q,n,qstart,qend=fitted_threshold(train); qout,nout,qostart,qoend=fitted_threshold(fit);outer_q[year]=qout
  param=build_inner_decisions(val,year)
  if param is not None:
   model=make_model(a.strategy,param);model.fit(train[cols],train.target);val['calibration_score']=model.predict(val[cols]);score_col='calibration_score'
  else:score_col={'Rule_skip21':'mom_252_skip21','TSMOM_full252':'mom_252_full'}[a.strategy]
  if val[score_col].isna().any() or val.liq63.isna().any():raise ValueError('inner scoring input missing')
  dec={}
  for date,g in val.groupby('date',sort=True):
   eligible=g[(g[score_col]>0)&(g.liq63>=5_000_000)].sort_values([score_col,'symbol'],ascending=[False,True],kind='stable').head(5)
   dec[pd.Timestamp(date)]={str(s):.2 for s in eligible.symbol}
  if len(dec)!=24:raise ValueError('need 24 inner decisions')
  firstmonth=min(dec).to_period('M');lastmonth=max(dec).to_period('M')
  alldates=pd.DatetimeIndex(sorted(panel.date.unique()));daily_dates=alldates[(alldates.to_period('M')>=firstmonth)&(alldates.to_period('M')<=lastmonth)]
  start,end=daily_dates[0],daily_dates[-1];dates,daily,market=daily_inputs(start,end,q)
  if train.label_end.max()>=min(dec) or pd.Timestamp(qend)>=min(dec):raise ValueError('training overlaps inner decision')
  months=tuple(str(x) for x in pd.period_range(firstmonth,lastmonth,freq='M'))
  if len(months)!=24:raise ValueError('inner months not consecutive')
  results={};details={}
  for c in ('A','B','C'):
   account=simulate(daily,dec,market,candidate=c,development=True); nav=account['nav'].set_index('date').nav
   monthly=nav.groupby(nav.index.to_period('M')).last()
   if tuple(str(x) for x in monthly.index)!=months:raise ValueError('missing monthly valuations')
   prev=pd.concat([pd.Series([100000.]),monthly.reset_index(drop=True)],ignore_index=True);rets=tuple(prev.pct_change().dropna().tolist())
   traded=float(account['trades'].notional.sum()) if not account['trades'].empty else 0.;turnover=traded/float(nav.mean())
   candidate=CandidateResult(months,rets,turnover);results[c]=candidate
   details[c]={'sharpe':score(candidate,months),'turnover':turnover,'end_nav':float(nav.iloc[-1]),
               'max_drawdown':float((1-nav/nav.cummax().clip(lower=100000.)).max()),'cost':float(account['nav'].cost.sum()),
               'mean_cash':float((1-account['nav'].gross).mean())}
  winner,reason=select(results,months);selected_by_year[year]=winner
  history.append({'outer_year':year,'inner_start':str(start.date()),'inner_end':str(end.date()),
                  'inner_train_max_label_end':str(train.label_end.max().date()),'validation_first_decision':str(min(dec).date()),
                  'inner_q80':q,'inner_q80_count':n,'inner_q80_start':qstart,'inner_q80_end':qend,
                  'outer_q80':qout,'outer_q80_count':nout,'outer_q80_start':qostart,'outer_q80_end':qoend,
                  'model_parameter':param,'candidate_results':details,'chosen':winner,'selection_reason':reason})
  print(f'{a.strategy} {year} calibrated',flush=True)
 (a.output/'calibration.json').write_text(json.dumps(history,indent=2)+'\n')
 sf=summary[summary.strategy.eq(a.strategy)].sort_values('date');tf=targets[targets.strategy.eq(a.strategy)]
 if len(sf)!=130 or sf.date.min()!=pd.Timestamp('2013-01-31'):raise ValueError('outer decisions not complete')
 decisions={}
 for row in sf.itertuples(index=False):
  group=tf[tf.date.eq(row.date)]
  if len(group)!=row.selected_count or group.symbol.duplicated().any():raise ValueError('outer selection mismatch')
  decisions[pd.Timestamp(row.date)]={r.symbol:float(r.target_weight) for r in group.itertuples()}
 start=pd.Timestamp('2013-01-31');end=pd.Timestamp('2023-11-30')
 dates,daily,market=daily_inputs(start,end,0.)
 for d in dates:market[d]['q80']=outer_q[d.year]
 result=simulate(daily,decisions,market,candidate=selected_by_year,development=True)
 for kind in ('nav','trades'):result[kind].to_csv(a.output/(kind+'.csv'),index=False,float_format='%.17g')
 (a.output/'events.json').write_text(json.dumps(result['events'],indent=2,default=str)+'\n')
 nav=result['nav']; ret=pd.concat([pd.Series([100000.]),nav.nav.reset_index(drop=True)],ignore_index=True).pct_change().dropna()
 metrics={'sessions':len(nav),'start_date':str(nav.date.iloc[0].date()),'end_date':str(nav.date.iloc[-1].date()),
          'end_nav':float(nav.nav.iloc[-1]),'cagr_252':float((nav.nav.iloc[-1]/100000.)**(252/len(nav))-1),
          'daily_sharpe_252_cash0':float(ret.mean()/ret.std(ddof=1)*np.sqrt(252)),
          'max_drawdown':float((1-nav.nav/nav.nav.cummax().clip(lower=100000.)).max()),
          'mean_gross':float(nav.gross.mean()),'total_cost':float(nav.cost.sum()),'trades':len(result['trades'])}
 if any(not np.isfinite(v) for v in metrics.values() if isinstance(v,float)):raise ValueError('nonfinite metric')
 receipt={'created_utc':datetime.now(timezone.utc).isoformat(),'classification':plan['classification'],
          'strategy':a.strategy,'holdout_used':False,'selected_for_holdout':False,'calibration_trials':33,
          'annual_candidates':selected_by_year,'metrics':metrics,'limitations':plan['limitations'],
          'outputs':{name:sha(a.output/name) for name in ('plan.json','calibration.json','nav.csv','trades.csv','events.json')}}
 (a.output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
