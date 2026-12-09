"""Same-operator development nested-risk structural check, not independent."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np,pandas as pd

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);a=p.parse_args(); out=a.run/'structural_audit.json'
 if out.exists():raise FileExistsError('prior audit exists')
 receipt=json.loads((a.run/'receipt.json').read_text());cal=json.loads((a.run/'calibration.json').read_text());events=json.loads((a.run/'events.json').read_text())
 if receipt.get('holdout_used') is not False:raise ValueError('holdout scope error')
 for name,expected in receipt['outputs'].items():
  if sha(a.run/name)!=expected:raise ValueError('hash mismatch '+name)
 nav=pd.read_csv(a.run/'nav.csv',parse_dates=['date']);trades=pd.read_csv(a.run/'trades.csv',parse_dates=['date'])
 if nav.date.max()>=pd.Timestamp('2024-01-01') or (len(trades) and trades.date.max()>=pd.Timestamp('2024-01-01')):raise ValueError('holdout date')
 if len(nav)!=2728 or len(events)!=len(nav) or nav.date.duplicated().any():raise ValueError('bad NAV coverage')
 error=(nav.nav-nav.cash-nav.receivables-nav.dividend_claim-nav.position_value).abs().max()
 if error>1e-6 or nav.cash.min()<-1e-7 or (nav.nav<=0).any():raise ValueError('NAV/cash identity')
 if len(trades) and not np.allclose(trades.cost,trades.notional*.0005,atol=1e-8,rtol=0):raise ValueError('incorrect fee')
 if len(cal)!=11 or sorted(c['outer_year'] for c in cal)!=list(range(2013,2024)):raise ValueError('wrong fold count')
 for c in cal:
  y=c['outer_year']
  if pd.Timestamp(c['inner_train_max_label_end'])>=pd.Timestamp(c['validation_first_decision']) or pd.Timestamp(c['inner_q80_end'])>=pd.Timestamp(c['validation_first_decision']):raise ValueError('inner time overlap')
  if pd.Timestamp(c['outer_q80_end'])>=pd.Timestamp(f'{y}-01-01') or c['inner_q80_count']<24 or c['outer_q80_count']<24:raise ValueError('q80 training timing')
  if c['chosen']!=receipt['annual_candidates'][str(y)] or set(c['candidate_results'])!={'A','B','C'}:raise ValueError('candidate mismatch')
 days=pd.DatetimeIndex(nav.date);violations=[]
 for i,e in enumerate(events):
  if e['candidate']!=receipt['annual_candidates'][str(days[i].year)]:raise ValueError('annual candidate state')
  if i<len(events)-1 and (e['no_buy'] or e['hard_stop'] or e['phase'] in ('WAITING','PAUSED','STOPPED')):
   if ((trades.date==days[i+1])&(trades.side=='BUY')).any():violations.append(str(days[i+1].date()))
 if violations:raise ValueError('buy after no-buy state')
 result={'classification':'SAME_OPERATOR_STRUCTURAL_CHECK_NOT_INDEPENDENT','strategy':receipt['strategy'],'holdout_used':False,
         'nav_rows':len(nav),'trade_rows':len(trades),'nav_identity_max_error':float(error),'min_cash':float(nav.cash.min()),
         'fee_bps_per_side':5,'folds':len(cal),'risk_candidate_trials':33,'no_buy_violations':len(violations),
         'no_buy_triggers':sum(bool(x['triggered']) for x in events),'hard_stop_days':sum(bool(x['hard_stop']) for x in events),
         'limitations':['Training/feature PIT and corporate actions unverified','Model tuning and risk calibration use sequential windows; no prospective preregistration',
           'Only candidate A/B/C configurations; no proof of model edge','No independent cross-platform replay or 2024+ run']}
 out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
