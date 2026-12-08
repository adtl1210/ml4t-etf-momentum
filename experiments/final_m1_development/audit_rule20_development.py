"""Structural audit of a local development-only candidate-A account."""
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd


def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--panel',type=Path,required=True)
 a=p.parse_args();out=a.run/'structural_audit.json'
 if out.exists():raise FileExistsError('refusing to overwrite audit')
 receipt=json.loads((a.run/'receipt.json').read_text());plan=json.loads((a.run/'plan.json').read_text())
 if receipt.get('holdout_used') is not False:raise ValueError('invalid scope')
 nav=pd.read_csv(a.run/'nav.csv',parse_dates=['date']);trades=pd.read_csv(a.run/'trades.csv',parse_dates=['date'])
 events=json.loads((a.run/'events.json').read_text());panel=pd.read_parquet(a.panel)
 if any(x.date.max()>=pd.Timestamp('2024-01-01') for x in (nav,trades,panel)):raise ValueError('holdout date')
 if len(nav)!=len(events) or nav.date.duplicated().any() or not nav.date.is_monotonic_increasing:raise ValueError('bad time index')
 err=(nav.nav-nav.cash-nav.receivables-nav.dividend_claim-nav.position_value).abs().max()
 if err>1e-6 or nav.cash.min() < -1e-7 or (nav.nav<=0).any():raise ValueError('accounting mismatch')
 if len(trades) and not np.allclose(trades.cost,trades.notional*.0005,rtol=0,atol=1e-8):raise ValueError('fees wrong')
 days=pd.DatetimeIndex(nav.date);blocked=[]
 for i,event in enumerate(events[:-1]):
  if event['no_buy'] or event['hard_stop'] or event['phase'] in ('WAITING','PAUSED','STOPPED'):
   nextday=days[i+1];n=int(((trades.date==nextday)&(trades.side=='BUY')).sum())
   if n:blocked.append({'date':str(nextday.date()),'buys':n,'reason':event['reason']})
 if blocked:raise ValueError('buys after restriction: '+str(blocked[:3]))
 ts=pd.read_json(a.run/'thresholds.json')
 if len(ts)!=11 or (ts.observation_count<24).any() or not (pd.to_datetime(ts.train_end)<pd.to_datetime(ts.year.astype(str)+'-01-31')).all():
  raise ValueError('training threshold dates invalid')
 result={'classification':'SAME_OPERATOR_STRUCTURAL_CHECK_NOT_INDEPENDENT','holdout_used':False,
         'nav_rows':len(nav),'trades':len(trades),'max_nav_identity_error':float(err),'min_cash':float(nav.cash.min()),
         'risk_block_next_open_violations':len(blocked),'fee_bps_per_side':5,'q80_years':len(ts),
         'no_buy_trigger_count':sum(bool(e['triggered']) for e in events),
         'hard_stop_day_count':sum(bool(e['hard_stop']) for e in events),
         'recovery_start_count':sum(e['reason']=='start_recovery' for e in events),
         'limitations':['Does not validate real-world point-in-time data or dividend units',
                        'Does not establish model edge or independent reproducibility',
                        'Does not validate all partial-fill, settlement and regime cases',
                        'No A/B/C selection or ML/benchmark comparison']}
 out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
