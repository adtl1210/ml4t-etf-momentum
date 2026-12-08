"""Post-observation same-period benchmark diagnostic; not a holdout."""
import argparse,hashlib,json,sys
from datetime import datetime,timezone
from pathlib import Path
import numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'final_20261202'/'paydate_engine'))
from etfmom.backtest import MonthlyCashEngine

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def metrics(nav):
 v=nav.nav.astype(float);ret=pd.concat([pd.Series([100000.]),v.reset_index(drop=True)],ignore_index=True).pct_change().dropna()
 return {'sessions':len(v),'end_nav':float(v.iloc[-1]),'cagr_252':float((v.iloc[-1]/100000.)**(252/len(v))-1),
         'daily_sharpe_252_cash0':float(ret.mean()/ret.std(ddof=1)*np.sqrt(252)),
         'max_drawdown':float((1-v/v.cummax().clip(lower=100000.)).max()),
         'mean_gross':float(nav.gross.mean()),'total_cost':float(nav.cost.sum())}

def main():
 p=argparse.ArgumentParser();p.add_argument('--panel',type=Path,required=True);p.add_argument('--rule-run',type=Path,required=True);p.add_argument('--decision-summary',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():raise FileExistsError('refusing to overwrite')
 rule_receipt=json.loads((a.rule_run/'receipt.json').read_text());rule_plan=json.loads((a.rule_run/'plan.json').read_text())
 if rule_receipt['holdout_used'] is not False or sha(a.panel)!=rule_plan['inputs'][a.panel.name] or sha(a.rule_run/'nav.csv')!=rule_receipt['outputs']['nav.csv'] or sha(a.decision_summary)!=rule_plan['inputs'][a.decision_summary.name]:raise ValueError('mismatched inputs')
 a.output.mkdir(parents=True)
 plan={'created_utc':datetime.now(timezone.utc).isoformat(),'classification':'POST_OBSERVATION_EXPLORATORY_NOT_FROZEN','holdout_used':False,
       'scope':'SPY buy-and-hold and monthly equal-weight 20, compared on Rule20 candidate A account dates; no benchmark overlays',
       'cost':'5 bps per filled side','cash_rate':0,'dividends':'all restricted from buying power',
       'inputs':{a.panel.name:sha(a.panel),'rule_receipt':sha(a.rule_run/'receipt.json'),a.decision_summary.name:sha(a.decision_summary)},
       'code_sha256':sha(Path(__file__)),'limits':['Previously observed development results; not an untouched test',
        'Different account engines; implementation parity must be independently checked','No risk matching',
        'Restricted dividends are not a conventional reinvested total-return benchmark','Candidate universe and data not PIT certified']}
 (a.output/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 panel=pd.read_parquet(a.panel);summary=pd.read_csv(a.decision_summary,parse_dates=['date']);rule=pd.read_csv(a.rule_run/'nav.csv',parse_dates=['date'])
 if panel.date.max()>=pd.Timestamp('2024-01-01') or summary.date.max()>=pd.Timestamp('2024-01-01') or rule.date.max()>=pd.Timestamp('2024-01-01'):raise ValueError('holdout refused')
 names=sorted(panel.symbol.unique());decision_dates=summary.loc[summary.strategy.eq('Rule_skip21'),'date'].sort_values().tolist()
 dates=pd.DatetimeIndex(sorted(panel.date.unique())); next_day=pd.Series(dates[1:].to_numpy(),index=dates[:-1]);
 if len(names)!=20 or len(decision_dates)!=130 or pd.Timestamp(rule.date.iloc[0])!=pd.Timestamp('2013-01-31'):raise ValueError('unexpected inputs')
 entries=[pd.Timestamp(next_day.loc[d]) for d in decision_dates]
 data=panel.sort_values(['symbol','date']).copy();data['adv20_shares']=data.groupby('symbol').volume.transform(lambda s:s.rolling(20,min_periods=20).mean());data=data.rename(columns={'symbol':'ticker'});data['distribution']=data.dividend+data.capital_gain
 start=entries[0];end=rule.date.iloc[-1];prior=rule.date.iloc[0]
 accounts={'SPY_buyhold':({start:{'SPY':1.}},1.),'EqualWeight20_monthly':({d:{s:.05 for s in names} for d in entries},.05)}
 rows={'Rule20_candidate_A':metrics(rule)}
 for name,(signals,cap) in accounts.items():
  engine=MonthlyCashEngine(data,start,end,{})
  result=engine.run(signals,per_leg_bps=5.,kill_switch=False,max_name_target=cap,seed_previous_close=True,liquidate_at_end=False,expected_prior_session=prior)
  daily=result['nav'];daily=daily.rename(columns={'gross_exposure':'gross'})
  first=pd.DataFrame([{'date':prior,'nav':100000.,'gross':0.,'cost':0.}]);comparable=pd.concat([first,daily],ignore_index=True)
  if not pd.DatetimeIndex(comparable.date).equals(pd.DatetimeIndex(rule.date)):raise ValueError('benchmark calendar mismatch')
  rows[name]=metrics(comparable)
  daily.to_csv(a.output/(name+'_nav.csv'),index=False,float_format='%.17g');result['trades'].to_csv(a.output/(name+'_trades.csv'),index=False,float_format='%.17g');result['events'].to_csv(a.output/(name+'_events.csv'),index=False)
 result={'created_utc':datetime.now(timezone.utc).isoformat(),'classification':plan['classification'],'holdout_used':False,'metrics':rows,'limits':plan['limits']}
 (a.output/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
